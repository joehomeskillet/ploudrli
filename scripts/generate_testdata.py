#!/usr/bin/env python3
"""Generate and verify the multiformat synthetic OpenCloud corpus offline."""

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import zipfile
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'testdata/cases.yaml'
AD_MATRIX = Path('/var/lib/ploudrli-oc-test/ad-matrix.json')
VOICE = Path('/nvmetank1/AI/models/piper/de_DE-thorsten-medium.onnx')
ASR = Path.home() / '.cache/huggingface/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120'
FILES = ('bericht.docx', 'tabelle.xlsx', 'bericht.pdf', 'scan.pdf', 'notiz.md',
         'diktat.wav', 'transkript.txt', 'film.mp4', 'bild.png', 'schlussbild.png')
KEYS = {'fall_id', 'autor', 'zugriff', 'typ', 'person', 'datum', 'thema', 'notiz'}
LEGACY_FIELDS = {'path', 'fall_id', 'autor', 'zugriff', 'typ', 'size', 'sha256'}


def select_cases(templates, count, seed):
    """Extend the supplied examples with distinct deterministic IDs.

    >>> template = [{'fall_id': '00142'}, {'fall_id': '142'}, {'fall_id': '00004204'}]
    >>> [c['fall_id'] for c in select_cases(template, 5, 42)]
    ['00142', '142', '00004204', '00004205', '00004206']
    """
    if count < 1:
        raise ValueError('--cases muss mindestens 1 sein')
    ordered = list(templates)
    if seed != 42:
        random.Random(seed).shuffle(ordered)
    selected = ordered[:count]
    seen = {c['fall_id'] for c in templates}
    number = seed % 10000 * 100 + len(templates) + 1
    while len(selected) < count:
        fid = f'{number:08d}'
        number += 1
        if fid not in seen:
            selected.append({**ordered[len(selected) % len(ordered)], 'fall_id': fid})
            seen.add(fid)
    return selected


def dependencies(voice, asr, *, render):
    modules = ('yaml', 'PIL', 'openpyxl', 'numpy', 'faster_whisper', 'ctranslate2')
    missing = [f'Python-Modul {m}' for m in modules if find_spec(m) is None]
    programs = ['pdftotext', 'pdftoppm', 'tesseract', 'ffmpeg', 'ffprobe']
    files = [asr / f for f in ('config.json', 'tokenizer.json', 'model.bin')]
    if render:
        programs.extend(('piper', 'libreoffice'))
        files.extend((voice, Path(str(voice) + '.json'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')))
    missing.extend(f'Programm {p}' for p in programs if shutil.which(p) is None)
    missing.extend(f'lokale Datei {p}' for p in files if not p.is_file())
    if shutil.which('tesseract'):
        langs = subprocess.run(['tesseract', '--list-langs'], capture_output=True, text=True)
        if langs.returncode or 'deu' not in langs.stdout.splitlines():
            missing.append('Tesseract-Sprachdaten deu')
    return missing


def load_cases(source):
    import yaml
    return validate_cases(yaml.safe_load(source.read_text(encoding='utf-8')))


def validate_cases(cases):
    authors = {p.name.removesuffix('.agent.json') for p in (HERE / 'persona_panel/personas').glob('*.agent.json')}
    seen = set()
    if not isinstance(cases, list) or not cases:
        raise ValueError('Eine nicht leere Fallliste ist erforderlich')
    for case in cases:
        if not isinstance(case, dict) or set(case) != KEYS:
            raise ValueError('Ungültige Felder im Fallkorpus')
        if not all(isinstance(v, str) and v and '\n' not in v for v in case.values()):
            raise ValueError('Alle Fallwerte müssen einzeilige Zeichenketten sein')
        fid = case['fall_id']
        if not re.fullmatch(r'[0-9]{1,32}', fid) or fid in seen:
            raise ValueError('Ungültige oder doppelte FID')
        if case['autor'] not in authors:
            raise ValueError('Unbekannte Persona')
        seen.add(fid)
    return cases


def file_record(case, file, matrix):
    """Describe a fixture from its source case and the synthetic identity matrix."""
    fid = case['fall_id']
    name = file.name
    persona = case['autor']
    account = matrix['personas'][persona]
    teams = sorted(g for g, members in matrix['groups'].items() if account in members)
    content = {k: case[k] for k in ('fall_id', 'person', 'notiz')}
    if name != 'diktat.wav':
        content['datum'] = case['datum']
    if name != 'schlussbild.png':
        content['thema'] = case['thema']
    record = {
        **{k: case[k] for k in ('fall_id', 'autor', 'zugriff', 'typ')},
        'path': f'{fid}/{name}', 'format': file.suffix[1:].upper(),
        'expected_content': content, 'persona_id': persona, 'ad_account': account,
        'direct_ad_groups': teams, 'expected_destination': f"{case['zugriff']}/Faelle/{fid}",
        'size': file.stat().st_size, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
    }
    if name == 'diktat.wav':
        record['transcript_path'] = f'{fid}/transkript.txt'
    elif name == 'film.mp4':
        record['png_frames'] = [f'{fid}/bild.png', f'{fid}/schlussbild.png']
        record['audio_path'] = f'{fid}/diktat.wav'
    if name in {'scan.pdf', 'bericht.pdf'}:
        record['pdf_kind'] = 'image_only' if name == 'scan.pdf' else 'text'
    return record


def verify_dataset(root, cases, asr, matrix, *, package=False, integrity_only=False):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f'Kein reguläres Dataset-Verzeichnis: {root}')
    metadata = {'manifest.json', 'checks.json', 'ploudrli-testdaten.zip'}
    for name in metadata:
        file = root / name
        optional_zip = name.endswith('.zip') and not integrity_only and not file.exists()
        if file.is_symlink() or not optional_zip and not file.is_file():
            raise ValueError(f'Dataset-Datei fehlt oder ist ungültig: {name}')
    manifest = json.loads((root / 'manifest.json').read_text())
    expected = {case['fall_id'] + '/' + name: case for case in cases for name in FILES}
    if integrity_only:
        allowed = set(expected) | metadata | {c['fall_id'] for c in cases}
        if {p.relative_to(root).as_posix() for p in root.rglob('*')} != allowed:
            raise ValueError(f'Vorhandenes Verzeichnis enthält andere Dateien: {root}')
    rows = manifest.get('files') if isinstance(manifest, dict) else None
    if not isinstance(rows, list) or manifest.get('synthetic') is not True or len(rows) != len(expected):
        raise ValueError('Manifest und erwartete Dateimenge unterscheiden sich')
    if {r.get('path') for r in rows if isinstance(r, dict)} != expected.keys():
        raise ValueError('Manifest und erwartete Dateimenge unterscheiden sich')
    legacy = all(set(row) == LEGACY_FIELDS for row in rows)
    for row in rows:
        file = root / row['path']
        case = expected[row['path']]
        if file.is_symlink() or file.parent.is_symlink() or not file.is_file():
            raise ValueError('Unerwarteter Dateityp')
        record = file_record(case, file, matrix)
        if legacy:
            record = {k: record[k] for k in LEGACY_FIELDS}
            if file.name == 'notiz.md':
                lines = file.read_text().splitlines()
                content = {f"Person: {case['person']}", f"Datum: {case['datum']}", f"Thema: {case['thema']}", case['notiz']}
                if not content.issubset(lines):
                    raise ValueError(f'Fallquelle und gespeicherte Notiz unterscheiden sich: {file.parent.name}')
        if row != record:
            raise ValueError(f'Manifestdaten oder Prüfsumme falsch: {file.name}')
    checks = json.loads((root / 'checks.json').read_text())
    if not isinstance(checks, list) or len(checks) != len(cases) or {
        c.get('fall_id') for c in checks if isinstance(c, dict) and c.get('verified') is True
    } != {c['fall_id'] for c in cases}:
        raise ValueError('Prüfbericht für die erwarteten Fälle fehlt')
    if not integrity_only:
        from faster_whisper import WhisperModel
        from testdata.media import verify_case
        model = WhisperModel(str(asr), device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
        with tempfile.TemporaryDirectory() as scratch:
            for case in cases:
                verify_case(case, root / case['fall_id'], Path(scratch), model)
    path = root / 'ploudrli-testdaten.zip'
    names = ['manifest.json', 'checks.json', *expected]
    if package and not path.exists():
        with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as archive:
            for name in names:
                archive.write(root / name, name)
    if path.exists():
        with zipfile.ZipFile(path) as archive:
            if sorted(archive.namelist()) != sorted(names) or any(archive.read(n) != (root / n).read_bytes() for n in names):
                raise ValueError('Archiv und Dataset unterscheiden sich')


def generate(cases, out, voice, asr, matrix):
    from faster_whisper import WhisperModel
    from testdata.media import render_case, verify_case

    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    if not voice.is_file() or not Path(str(voice) + '.json').is_file() or not (asr / 'model.bin').is_file():
        raise ValueError('Lokale Sprachmodelle fehlen')
    model = WhisperModel(str(asr), device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='.ploudrli-corpus-') as tmp:
        root = Path(tmp) / 'dataset'
        root.mkdir()
        entries, checks = [], []
        for case in cases:
            case_dir = root / case['fall_id']
            case_dir.mkdir()
            render_case(case, case_dir, Path(tmp), voice)
            checks.append(verify_case(case, case_dir, Path(tmp), model))
            for name in FILES:
                entries.append(file_record(case, case_dir / name, matrix))
        (root / 'manifest.json').write_text(json.dumps({'synthetic': True, 'files': entries}, ensure_ascii=False, indent=2) + '\n')
        (root / 'checks.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
        with zipfile.ZipFile(root / 'ploudrli-testdaten.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
            for relative in ['manifest.json', 'checks.json', *[e['path'] for e in entries]]:
                archive.write(root / relative, relative)
        with zipfile.ZipFile(root / 'ploudrli-testdaten.zip') as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP-Prüfung fehlgeschlagen')
        # Claim the destination exclusively. A concurrent run cannot replace its contents.
        out.mkdir()
        try:
            for file in root.iterdir():
                os.rename(file, out / file.name)
        except OSError:
            raise RuntimeError(f'Unvollständige Ausgabe in {out}; vor erneutem Start prüfen') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--cases', type=int, default=3)
    parser.add_argument('--seed', type=int, default=42)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--verify', type=Path)
    actions.add_argument('--package', type=Path)
    parser.add_argument('--voice', type=Path, default=VOICE)
    parser.add_argument('--asr-model', type=Path, default=ASR)
    parser.add_argument('--ad-matrix', type=Path, default=AD_MATRIX)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if find_spec('yaml') is None:
        parser.error('Lokale Voraussetzung fehlt: Python-Modul yaml (PyYAML). Bitte das System-Python des Testhosts verwenden.')
    cases = select_cases(load_cases(args.source), args.cases, args.seed)
    matrix = json.loads(args.ad_matrix.read_text())
    if not all(c['autor'] in matrix['personas'] for c in cases):
        parser.error('Die synthetische AD-Matrix enthält nicht alle gewählten Personas')
    target = args.verify or args.package
    if target:
        if args.out or args.dry_run:
            parser.error('--verify/--package erfordern nur das Dataset-Verzeichnis')
    elif not args.out:
        parser.error('--out fehlt')
    if args.dry_run:
        print(f'Vorschau: {len(cases)} Fälle, {len(cases) * len(FILES)} Dateien. Ziel {args.out}')
        for case in cases:
            for name in FILES:
                print(f"{case['fall_id']}/{name}")
        print('manifest.json\nchecks.json\nploudrli-testdaten.zip')
    elif args.out and (args.out.exists() or args.out.is_symlink()):
        verify_dataset(args.out, cases, args.asr_model, matrix, integrity_only=True)
        print(f'Vorhandenes Dataset anhand von Manifest, Prüfsummen und ZIP bestätigt: {args.out}')
        return
    missing = dependencies(args.voice, args.asr_model, render=not target)
    if missing:
        parser.error('Fehlende lokale Voraussetzungen:\n  ' + '\n  '.join(missing))
    if target:
        verify_dataset(target, cases, args.asr_model, matrix, package=bool(args.package))
        print(f'Geprüft: {target}')
    elif not args.dry_run:
        generate(cases, args.out, args.voice, args.asr_model, matrix)
        print(f'Geprüft: {len(cases)} Fälle, {len(cases) * len(FILES)} Dateien. Ziel {args.out}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ImportError, KeyError, zipfile.BadZipFile) as error:
        raise SystemExit(f'Testdaten-Prüfung fehlgeschlagen: {error}') from None
