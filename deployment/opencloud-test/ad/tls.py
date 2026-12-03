"""Install the synthetic DC's SAN certificate, keeping its former TLS directory for rollback."""
import argparse
import datetime
import fcntl
import os
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import time

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

HOST = "dc01.int.suedhang.ch"
DC = "samba-ad-test"
ROOT = Path("/var/lib/ploudrli-oc-test")
BUNDLE = ROOT / "secrets" / "ad-tls"
PUBLIC = ROOT / "trust" / "ad-ca.crt"
PRIVATE = "/var/lib/samba/private"
STAGE = PRIVATE + "/tls.ploudrli-stage"
BACKUP = PRIVATE + "/tls.pre-ploudrli"
CURRENT = PRIVATE + "/tls"


def docker(*args, data=None, check=True):
    return subprocess.run(["docker", *args], check=check, input=data, capture_output=True,
                          timeout=90)


def checked_tls():
    ctx = ssl.create_default_context(cafile=str(PUBLIC))
    ctx.hostname_checks_common_name = False
    with socket.create_connection(("127.0.0.1", 1636), timeout=3) as raw:
        with ctx.wrap_socket(raw, server_hostname=HOST) as stream:
            leaf = x509.load_der_x509_certificate(stream.getpeercert(binary_form=True))
            return leaf.fingerprint(hashes.SHA256()).hex()


def prepare():
    if not BUNDLE.exists():
        if PUBLIC.exists():
            raise SystemExit("Existing public CA without matching managed bundle; review before replacing")
        now = datetime.datetime.now(datetime.timezone.utc)
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        server_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Ploudrli test AD issuing CA")])
        dc_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOST)])
        def builder(name, key, days):
            return (x509.CertificateBuilder().subject_name(name).issuer_name(ca_name)
                    .public_key(key.public_key()).serial_number(x509.random_serial_number())
                    .not_valid_before(now - datetime.timedelta(minutes=5))
                    .not_valid_after(now + datetime.timedelta(days=days)))
        ca = (builder(ca_name, ca_key, 730).add_extension(x509.BasicConstraints(True, 0), True)
              .add_extension(x509.KeyUsage(False, False, False, False, False, True, True,
                                           False, False), True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), False)
              .sign(ca_key, hashes.SHA256()))
        leaf = (builder(dc_name, server_key, 365).add_extension(x509.BasicConstraints(False, None), True)
                .add_extension(x509.SubjectAlternativeName([x509.DNSName(HOST)]), False)
                .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
                .add_extension(x509.KeyUsage(True, False, True, False, False, False, False,
                                             False, False), True)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), False)
                .sign(ca_key, hashes.SHA256()))
        files = {"ca.pem": ca.public_bytes(serialization.Encoding.PEM),
                 "cert.pem": leaf.public_bytes(serialization.Encoding.PEM),
                 "key.pem": server_key.private_bytes(serialization.Encoding.PEM,
                            serialization.PrivateFormat.PKCS8, serialization.NoEncryption())}
        path = Path(tempfile.mkdtemp(prefix=".ad-tls-", dir=BUNDLE.parent))
        for name, data in files.items():
            (path / name).write_bytes(data)
        path.rename(BUNDLE)
    public = (BUNDLE / "ca.pem").read_bytes()
    if PUBLIC.exists() and PUBLIC.read_bytes() != public:
        raise SystemExit("Different AD CA already installed; refusing to replace it")
    if not PUBLIC.exists():
        with tempfile.NamedTemporaryFile(dir=PUBLIC.parent, delete=False) as f:
            f.write(public)
        stage = Path(f.name)
        stage.chmod(0o644)
        stage.replace(PUBLIC)
    print("AD root ready:", PUBLIC, flush=True)


def verify_net():
    result = docker("inspect", "--format", "{{.Config.Hostname}} {{range $n,$v := .NetworkSettings.Networks}}{{$n}} {{range $v.Aliases}}{{.}} {{end}}{{end}}", DC)
    labels = result.stdout.decode().split()
    if labels[0] != "dc01" or any(s not in labels for s in ["samba-ad-test_default", "ploudrli-oc-test-ldap", HOST]):
        raise SystemExit("Unexpected DC or network alias")


def activate():
    verify_net()
    expected = x509.load_pem_x509_certificate((BUNDLE / "cert.pem").read_bytes()).fingerprint(hashes.SHA256()).hex()
    try:
        if checked_tls() == expected:
            print("SAN, trusted chain and Docker networks verified; no change")
            return
    except (ssl.SSLError, OSError):
        pass
    if docker("exec", DC, "test", "-e", BACKUP, check=False).returncode == 0:
        raise SystemExit("Prior cutover found; inspect the old and current directories first")
    # The old private key stays on its existing volume, never copied out of the DC.
    docker("exec", DC, "mkdir", "-m", "700", "-p", STAGE)
    for name in ["ca.pem", "cert.pem", "key.pem"]:
        docker("exec", "-i", DC, "sh", "-ec", 'umask 077; cat > "$1"', "write", STAGE + "/" + name,
               data=(BUNDLE / name).read_bytes())
    docker("exec", DC, "sh", "-ec",
           'mv "$1" "$2"; if ! mv "$3" "$1"; then mv "$2" "$1"; exit 1; fi',
           "activate", CURRENT, BACKUP, STAGE)
    try:
        docker("restart", DC)
        for _ in range(30):
            try:
                if checked_tls() == expected:
                    verify_net()
                    print("LDAPS TLS verified; SAN", HOST, "leaf SHA256", expected)
                    return
            except (OSError, ssl.SSLError):
                pass
            time.sleep(1)
        raise RuntimeError("DC did not serve the expected trusted certificate")
    except BaseException:
        docker("exec", DC, "sh", "-ec", 'mv "$1" "$3"; mv "$2" "$1"', "restore", CURRENT, BACKUP, STAGE)
        docker("restart", DC)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "activate", "verify"])
    mode = parser.parse_args().mode
    os.umask(0o077)
    if mode == "verify":
        verify_net()
        print("Verified LDAPS SAN and chain; leaf SHA256", checked_tls())
    else:
        with (BUNDLE.parent / ".tls.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            prepare()
            if mode == "activate":
                activate()
