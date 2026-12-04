#!/usr/bin/env python3
"""Prüft den Admin-Blueprint-Vertrag, nicht die reale Produktoberfläche.

Python 3, nur Standardbibliothek, keine Ausführung gelesenen JavaScripts/Jinja.

Im Repository (aus dem Checkout-Root, je ein Befehl über rtk):
  rtk npm run design:admin
  rtk npm run design:admin -- --phase implementation
Das npm-Skript ruft auf:
  venv/bin/python scripts/design/admin/verify_admin_blueprints.py \
      --registry docs/design/admin/ADMIN_REGISTRY.json --source-root . --phase contract
Bei doppelter --phase gilt die letzte Angabe. Gegenbeispiele: tests/design/admin/.
Herkunft: Ploudrli_Admin_Blueprints 1.0, TOOLS/verify_admin_blueprints.py; im
Repository nur Aufrufbeispiele angepasst (AWP-02).

contract: Schema, unabhängiges Quellinventar, Routen-/Aliaszuordnung und Existenz
von Komponenten-/Capability-Referenzen. planned/not_run ist hier ehrlich erlaubt.
implementation: zusätzlich implemented und passed mit vorhandener, nichtleerer
Evidenzdatei für jeden deklarierten Zustand. Das umfasst zusätzliche fachliche
Zustände der Seite. Fehlende Evidenz verhindert einen Pass.

WICHTIGE GRENZEN: Auch implementation prüft nur den deklarierten Nachweisvertrag.
Es führt keine Browser-, Interaktions-, Backend-, Autorisierungs- oder visuellen
Tests aus und bewertet nicht die inhaltliche Qualität einer Evidenzdatei. Ein
gefundener capabilityRef-Text ist kein Beweis wirksamer Autorisierung. Der SHA des
Templates wird protokolliert; sourceRevision wird deklariert, nicht durch Git
verifiziert. Reale Projekt-/Releasegates bleiben zusätzlich erforderlich.

Die bewusst engen Source-Adapter kennen templates/admin.html mit defs, v8defs,
policyDefs, SLUG_BY_ID und clinic_system_sections, die Klinik-Hash-Ziele und den
Flask-Einstieg mit den Zieldefinitionen der Team-Seite. Unbekannte oder fehlende
Deklarationsstruktur ist ein Fehler; keine leere Fallback-Liste. Bei Routerumbau
muss dieser Adapter mit negativen Tests ausdrücklich angepasst werden. Er ist
kein allgemeiner JavaScript-AST-Parser und erfasst keine beliebigen neuen Router
ausserhalb des dokumentierten Admin-Einstiegs. Neue Einstiegspunkte müssen als
eigene Inventarquellen in den Adapter und in den Repository-Gate-Vertrag.

Exit 0: Vertragsprüfungen dieser Phase bestanden. Exit 1: Vertrag unvollständig
oder verletzt. Exit 2: ungültige CLI. Kein Ergebnis bedeutet Produktfreigabe.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


BLUEPRINT_IDS = {f"ABP-{i:02d}" for i in range(1, 7)}
ROUTE = re.compile(r"/admin#/[a-z0-9-]+(?:/[a-z0-9-]+)*\Z")
IDENT = re.compile(r"[A-Za-z_$][\w$-]*\Z")


class ContractError(ValueError):
    """Bekannte Vertrags-/Adapterverletzung; kein stiller Fallback."""


def _segments(text: str, delimiter: str = ",") -> list[str]:
    """Trennt nur ausserhalb von Quotes und balancierten Klammern."""
    result, start, stack, quote, i = [], 0, [], None, 0
    closes = {"}": "{", "]": "[", ")": "("}
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c == "`" or text[i:i + 2] in {"//", "/*"}:
            raise ContractError("Unbekannte Parserstruktur: Template-Literal/Kommentar im Deklarationskörper.")
        elif c in "{[(":
            stack.append(c)
        elif c in "}])":
            if not stack or stack.pop() != closes[c]:
                raise ContractError("Unbekannte Parserstruktur: unausgeglichene Klammern.")
        elif c == delimiter and not stack:
            result.append(text[start:i].strip())
            start = i + 1
        i += 1
    if quote or stack:
        raise ContractError("Unbekannte Parserstruktur: nicht abgeschlossene Zeichenfolge/Klammer.")
    result.append(text[start:].strip())
    if result[-1] == "":
        result.pop()  # trailing comma is allowed; other empty entries are not
    if any(not item for item in result):
        raise ContractError("Unbekannte Parserstruktur: leeres Deklarationselement.")
    return result


def _literal(value: str) -> str:
    value = value.strip()
    if len(value) < 2 or value[0] not in "'\"" or value[-1] != value[0]:
        raise ContractError(f"Statischer String erwartet: {value[:70]!r}")
    quote, out, i = value[0], [], 1
    escapes = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "\\": "\\", "'": "'", '"': '"'}
    while i < len(value) - 1:
        c = value[i]
        if c == quote or c in "\r\n":
            raise ContractError("Unbekannte Stringstruktur.")
        if c == "\\":
            i += 1
            if i >= len(value) - 1 or value[i] not in escapes:
                raise ContractError("Nicht unterstützte Escape-Sequenz; Adapter ausdrücklich erweitern.")
            c = escapes[value[i]]
        out.append(c)
        i += 1
    return "".join(out)


def _object(body: str) -> dict[str, str]:
    if not body.startswith("{") or not body.endswith("}"):
        raise ContractError("Statisches Objekt erwartet; Spread-/dynamische Deklaration wird nicht geraten.")
    result = {}
    for prop in _segments(body[1:-1]):
        pair = _segments(prop, ":")
        # A JS conditional in a value can contain top-level ':'; keep its RHS.
        if len(pair) < 2:
            raise ContractError("Unbekannte Parserstruktur: Objektfeld ohne Schlüssel/Wert.")
        key = _literal(pair[0]) if pair[0].startswith(("'", '"')) else pair[0]
        if not IDENT.fullmatch(key) and not key.startswith("#/"):
            raise ContractError(f"Nicht unterstützter Objektschlüssel: {key!r}")
        if key in result:
            raise ContractError(f"Doppelter Quellschlüssel: {key}")
        result[key] = ":".join(pair[1:]).strip()
    return result


def _initializer(source: str, name: str, opener: str) -> tuple[str, str]:
    matches = list(re.finditer(r"\bconst\s+" + re.escape(name) + r"\s*=\s*", source))
    if len(matches) != 1:
        raise ContractError(f"Quellstruktur {name}: genau eine const-Deklaration erwartet, gefunden {len(matches)}.")
    start = matches[0].end()
    if source[start:start + 1] != opener:
        raise ContractError(f"Unbekannte Parserstruktur bei {name}: statische {opener}-Deklaration fehlt.")
    quote, stack, i = None, [], start
    closes = {"}": "{", "]": "[", ")": "("}
    while i < len(source):
        c = source[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c == "`" or source[i:i + 2] in {"//", "/*"}:
            raise ContractError(f"Unbekannte Parserstruktur in {name}: Kommentar/Template-Literal.")
        elif c in "{[(":
            stack.append(c)
        elif c in "}])":
            if not stack or stack.pop() != closes[c]:
                raise ContractError(f"Unbekannte Parserstruktur in {name}: Klammer.")
            if not stack:
                semicolon = source.find(";", i + 1)
                if semicolon < 0:
                    raise ContractError(f"Deklarationsende für {name} fehlt.")
                return source[start:i + 1], source[i + 1:semicolon].strip()
        i += 1
    raise ContractError(f"Nicht abgeschlossene Deklaration {name}.")


def _compact(value: str) -> str:
    # Only used for known structural glue, not for extracting route strings.
    return re.sub(r"\s+", "", value)


def parse_source(source: str) -> dict[str, Any]:
    """Inventar aus den tatsächlichen Deklarationen, unabhängig vom Register."""
    definitions = {}
    expected_suffix = {
        "defs": ".map((d) => Object.assign(d, { comp: typeof d.comp === 'string' ? d.comp : markRaw(d.comp) }))",
        "v8defs": ".map((d) => Object.assign(d, { v8: true }))",
        "policyDefs": ".map((d) => Object.assign(d, { policy: true, comp: markRaw(d.comp) }))",
    }
    for name in ("defs", "v8defs", "policyDefs"):
        literal, suffix = _initializer(source, name, "[")
        if _compact(suffix) != _compact(expected_suffix[name]):
            raise ContractError(f"Unbekannte Parserstruktur nach {name}; Adapter muss geprüft angepasst werden.")
        entries = _segments(literal[1:-1])
        if not entries:
            raise ContractError(f"Leere {name}-Deklaration; kein impliziter Inventar-Fallback erlaubt.")
        for entry in entries:
            props = _object(entry)
            required = {"id", "label", "probe", "comp", "props"}
            if not required <= props.keys() or set(props) - required - {"probeVia"}:
                raise ContractError(f"Unbekannte Parserstruktur in {name}: Felder {sorted(props)}.")
            page_id, label = _literal(props["id"]), _literal(props["label"])
            if not page_id or page_id in definitions:
                raise ContractError(f"Leere oder doppelte Quell-ID: {page_id!r}")
            definitions[page_id] = {"label": label, "declaration": name}
    all_defs = list(re.finditer(r"\bconst\s+allDefs\s*=\s*([^;]+);", source))
    if len(all_defs) != 1 or _compact(all_defs[0].group(1)) != "defs.concat(v8defs,policyDefs)":
        raise ContractError("Unbekannte Parserstruktur: allDefs-Zusammenführung geändert.")
    slug_literal, suffix = _initializer(source, "SLUG_BY_ID", "{")
    if suffix:
        raise ContractError("Unbekannte Parserstruktur nach SLUG_BY_ID.")
    slugs = {key: _literal(value) for key, value in _object(slug_literal).items()}
    if set(slugs) != set(definitions):
        raise ContractError(f"Quell-IDs und SLUG_BY_ID unterscheiden sich: {sorted(set(slugs) ^ set(definitions))}")
    pages = []
    for page_id, definition in definitions.items():
        route = "/admin#/" + slugs[page_id]
        if not ROUTE.fullmatch(route) or "/" in slugs[page_id]:
            raise ContractError(f"Ungültiger Klinik-Slug: {route}")
        pages.append({"id": page_id, "route": route, **definition})

    jinja = list(re.finditer(r"{%\s*set\s+clinic_system_sections\s*=\s*([\s\S]*?)%}", source))
    if len(jinja) != 1:
        raise ContractError("Jinja clinic_system_sections fehlt oder ist mehrdeutig.")
    sections = _object(jinja[0].group(1).strip())
    if not sections:
        raise ContractError("Leeres Jinja-Systeminventar wird nicht akzeptiert.")
    for route_hash, body in sections.items():
        props = _object(body)
        if set(props) != {"tab", "label"}:
            raise ContractError("Unbekannte Parserstruktur in clinic_system_sections.")
        page_id, label = _literal(props["tab"]), _literal(props["label"])
        route = "/admin" + route_hash
        if not route.startswith("/admin#/system/") or not ROUTE.fullmatch(route):
            raise ContractError(f"Ungültiger Systempfad: {route}")
        pages.append({"id": page_id, "route": route, "label": label, "declaration": "clinic_system_sections"})
    if len({p["id"] for p in pages}) != len(pages) or len({p["route"] for p in pages}) != len(pages):
        raise ContractError("Doppelte Quell-ID oder Quellroute zwischen den Deklarationen.")
    bridge = re.findall(r"\bconst\s+clinicSystemSections\s*=\s*{{\s*clinic_system_sections\s*\|\s*tojson\s*}}\s*;", source)
    system_defs = re.findall(r"\bconst\s+systemDefs\s*=\s*([^;]+);", source)
    expected_system = "team ? [] : Object.values(clinicSystemSections).map(({ tab, label }) => ({ id: tab, label, system: true }))"
    if len(bridge) != 1 or len(system_defs) != 1 or _compact(system_defs[0]) != _compact(expected_system):
        raise ContractError("Unbekannte Parserstruktur: Systemseiten-Bridge geändert.")
    legacy = re.findall(r"\bconst\s+canonical\s*=\s*(hash\.replace\([\s\S]*?\));", source)
    expected_legacy = r"hash.replace(/^#\/aktivitaet(?=\?|$)/, '#/' + SLUG_BY_ID.activity)"
    if len(legacy) != 1 or _compact(legacy[0]) != _compact(expected_legacy) or "activity" not in slugs:
        raise ContractError("Unbekannte Parserstruktur: Legacy-Alias muss ausdrücklich verifiziert werden.")
    return {"pages": pages, "aliases": [{"route": "/admin#/aktivitaet", "target": "/admin#/" + slugs["activity"]}]}


def parse_additional_mounts(root: Path) -> list[dict[str, Any]]:
    clinic = _safe_file(root, "static/js/app.modular.js").read_text(encoding="utf-8")
    team = _safe_file(root, "templates/group-admin.html").read_text(encoding="utf-8")
    routes = _safe_file(root, "src/api/admin.py").read_text(encoding="utf-8")
    clinic_defs, suffix = _initializer(clinic, "CLINIC_ADMIN_VIEWS", "[")
    if suffix or "CLINIC_VIEW_HASH[entry.view] = entry.hash" not in clinic or (
        ".hash.replace('#/verwaltung/', '/admin#/')" not in clinic
    ):
        raise ContractError("Unbekannte Hash-Anbindung für CLINIC_ADMIN_VIEWS.")
    views = []
    for item in _segments(clinic_defs[1:-1]):
        props = _object(item)
        if not {"id", "view", "hash", "label", "probe", "tag"} <= props.keys():
            raise ContractError("Klinikziel ohne ID, Ansicht, Hash, Beschriftung, Probe oder Komponente.")
        route = _literal(props["hash"])
        if not re.fullmatch(r"#/verwaltung/[a-z-]+", route):
            raise ContractError(f"Ungültiger Verwaltungspfad: {route}")
        views.append({"id": _literal(props["id"]), "hash": route, "label": _literal(props["label"]),
                      "target": route.replace("#/verwaltung/", "/admin#/", 1)})
    if not views or any(len({v[key] for v in views}) != len(views) for key in ("id", "hash")):
        raise ContractError("Leere oder doppelte Verwaltungspfade im Klinik-Mount.")

    team_route = re.findall(r"@admin_bp\.route\('([^']+)', methods=\['GET'\]\)\s+@login_required\s+def group_management\(\):", routes)
    if len(team_route) != 1 or 'data-mode="team"' not in team or "render_template('group-admin.html'," not in routes:
        raise ContractError("Team-Einstieg oder Anbindung an group-admin.html fehlt.")
    team_defs, suffix = _initializer(team, "defs", "[")
    if _compact(suffix) != _compact(".map((d) => Object.assign(d, { comp: typeof d.comp === 'string' ? d.comp : markRaw(d.comp) }))"):
        raise ContractError("Unbekannte Parserstruktur nach defs im Team-Mount.")
    targets = []
    for item in _segments(team_defs[1:-1]):
        props = _object(item)
        if not {"id", "label", "groupId", "probe", "comp", "props"} <= props.keys():
            raise ContractError("Teamziel ohne ID, Beschriftung, Gruppe, Probe, Komponente oder Props.")
        targets.append({key: _literal(props[key]) for key in ("id", "label", "groupId")})
    if not targets or len({t["id"] for t in targets}) != len(targets):
        raise ContractError("Leere oder doppelte Ziele im Team-Mount.")
    return [{"id": "clinic-shell", "entry": "/#/verwaltung/<slug>", "views": views},
            {"id": "team", "entry": team_route[0], "targets": targets}]


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _safe_file(root: Path, relative: Any) -> Path:
    if not _nonempty(relative) or "\\" in relative:
        raise ContractError("Nichtleerer relativer POSIX-Dateipfad erwartet.")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ContractError("Absolute Pfade und Traversal sind nicht erlaubt.")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise ContractError(f"Referenzdatei fehlt oder verlässt die erlaubte Wurzel: {relative}")
    if resolved.stat().st_size == 0:
        raise ContractError(f"Referenzdatei ist leer: {relative}")
    return resolved


def _unique_json(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"Doppelter JSON-Schlüssel: {key}")
        result[key] = value
    return result


def validate(registry_path: Path, source_root: Path, phase: str) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    inventory: dict[str, Any] = {"pages": [], "aliases": []}
    report: dict[str, Any] = {
        "gate": "admin-blueprint-contract", "gateVersion": "1.0", "phase": phase,
        "scope": "Vertrag und deklarierte Nachweisreferenzen; keine Produkt-/Design-/Security-Abnahme",
        "limitations": [
            "Keine Ausführung von Browser-, Backend-, Autorisierungs- oder visuellen Tests.",
            "Komponenten-/Capability-Referenzen werden nur auf Datei und Literal geprüft.",
            "Evidenzdateien werden nur auf vorhandene nichtleere Datei geprüft, nicht auf inhaltliche Beweiskraft.",
            "Quelladapter lesen die dokumentierten Deklarationen für Admin, Klinik und Team.",
            "sourceRevision ist deklarierter Kontext; kein Git-HEAD-Abgleich in diesem Werkzeug.",
        ],
    }
    def fail(code: str, location: str, message: str) -> None:
        errors.append({"code": code, "location": location, "message": message})

    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"), object_pairs_hook=_unique_json)
        if not isinstance(registry, dict):
            raise ContractError("Registry-Wurzel muss ein Objekt sein.")
    except (OSError, UnicodeError, ValueError) as exc:
        fail("registry-unreadable", "registry", str(exc))
        registry = {}
    try:
        source_file = _safe_file(source_root, "templates/admin.html")
        source = source_file.read_text(encoding="utf-8")
        report["sourceSha256"] = hashlib.sha256(source_file.read_bytes()).hexdigest()
        inventory = parse_source(source)
    except (OSError, UnicodeError, ValueError) as exc:
        fail("source-inventory", "templates/admin.html", str(exc))
    try:
        inventory["additionalMounts"] = parse_additional_mounts(source_root)
    except (OSError, UnicodeError, ValueError) as exc:
        fail("source-inventory", "additionalMounts", str(exc))
    if phase not in {"contract", "implementation"}:
        fail("phase", "phase", "Nur contract oder implementation sind erlaubt.")
    if registry.get("schemaVersion") != "1.0":
        fail("schema", "schemaVersion", "Schema-Version 1.0 erforderlich.")
    revision = registry.get("sourceRevision")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        fail("schema", "sourceRevision", "Vollständiger deklarierter 40-stelliger Commit erforderlich.")
    report["sourceRevisionDeclared"] = revision
    collections = {}
    for field in ("groups", "blueprints", "pages", "aliases"):
        value = registry.get(field)
        if not isinstance(value, list) or (field != "aliases" and not value):
            fail("schema", field, "Nichtleere Liste erforderlich." if field != "aliases" else "Liste erforderlich.")
            value = []
        collections[field] = value
    groups, blueprint_map, ids, routes, positions = {}, {}, set(), set(), set()
    group_orders = set()
    for n, group in enumerate(collections["groups"]):
        loc = f"groups[{n}]"
        if not isinstance(group, dict) or not _nonempty(group.get("id")) or not _nonempty(group.get("label")) or type(group.get("order")) is not int:
            fail("schema", loc, "id, label und integer order sind erforderlich.")
            continue
        if group["id"] in groups or group["order"] in group_orders:
            fail("duplicate", loc, "Gruppen-ID oder Gruppenreihenfolge doppelt.")
        groups[group["id"]] = group
        group_orders.add(group["order"])
    for n, bp in enumerate(collections["blueprints"]):
        loc = f"blueprints[{n}]"
        if not isinstance(bp, dict) or not isinstance(bp.get("id"), str) or bp.get("id") not in BLUEPRINT_IDS or not _nonempty(bp.get("label")):
            fail("blueprint", loc, "Unbekannter oder unvollständiger Blueprint.")
            continue
        states = bp.get("requiredStates")
        if not isinstance(states, list) or not states or any(not _nonempty(s) for s in states) or len(set(states)) != len(states):
            fail("blueprint-states", loc, "Pflichtzustände müssen eine nichtleere eindeutige Stringliste sein.")
            continue
        if bp["id"] in blueprint_map:
            fail("duplicate", loc, "Blueprint doppelt.")
        if bp.get("version", "1.0") != "1.0":
            fail("blueprint-version", loc, "Blueprint-Version 1.0 erforderlich.")
        blueprint_map[bp["id"]] = bp
    if set(blueprint_map) != BLUEPRINT_IDS:
        fail("blueprint-set", "blueprints", "Alle sechs freigegebenen Blueprint-IDs sind erforderlich.")
    source_by_id = {item["id"]: item for item in inventory["pages"]}
    implemented = 0
    state_counts = {"passed": 0, "not_run": 0, "blocked": 0}
    for n, page in enumerate(collections["pages"]):
        loc = f"pages[{n}]"
        if not isinstance(page, dict):
            fail("schema", loc, "Seitenobjekt erwartet.")
            continue
        for field in ("id", "route", "label", "title", "groupId", "blueprintId", "blueprintVersion", "primaryAction", "saveBoundary"):
            if not _nonempty(page.get(field)):
                fail("schema", loc + "." + field, "Nichtleerer String erforderlich.")
        pid, route = page.get("id"), page.get("route")
        if not isinstance(pid, str) or not isinstance(route, str):
            continue
        if pid in ids:
            fail("duplicate-id", loc, f"Seiten-ID doppelt: {pid}")
        if route in routes:
            fail("duplicate-route", loc, f"Route doppelt: {route}")
        ids.add(pid)
        routes.add(route)
        if not ROUTE.fullmatch(route):
            fail("route", loc, "Kanonische /admin#/route erwartet.")
        if pid not in source_by_id:
            fail("orphan-page", loc, f"Registerseite ohne unabhängige Quelldeklaration: {pid}")
        elif source_by_id[pid]["route"] != route:
            fail("route-mismatch", loc, f"Quelle nennt {source_by_id[pid]['route']}.")
        gid = page.get("groupId") if isinstance(page.get("groupId"), str) else ""
        if gid not in groups:
            fail("group", loc, "Unbekannte Gruppe.")
        order = page.get("order")
        if type(order) is not int:
            fail("schema", loc + ".order", "Integer erforderlich.")
        elif (gid, order) in positions:
            fail("duplicate-order", loc, "Seitenreihenfolge innerhalb Gruppe doppelt.")
        else:
            positions.add((gid, order))
        bp = blueprint_map.get(page.get("blueprintId")) if isinstance(page.get("blueprintId"), str) else None
        if bp is None:
            fail("blueprint", loc, "Seite hat keinen freigegebenen Blueprint.")
        if page.get("blueprintVersion") != "1.0":
            fail("blueprint-version", loc, "Seite muss Blueprint-Version 1.0 nennen.")
        for ref_name, anchor_name in (("componentRef", "symbol"), ("capabilityRef", "anchor")):
            ref = page.get(ref_name)
            if not isinstance(ref, dict) or not _nonempty(ref.get(anchor_name)) or (ref_name == "capabilityRef" and not _nonempty(ref.get("note"))):
                fail("source-ref", loc + "." + ref_name, "Pfad, Literal und gegebenenfalls Capability-Notiz erforderlich.")
                continue
            try:
                ref_file = _safe_file(source_root, ref.get("path"))
                if ref[anchor_name] not in ref_file.read_text(encoding="utf-8"):
                    raise ContractError("Referenziertes Literal fehlt in der Quelldatei.")
            except (OSError, UnicodeError, ValueError) as exc:
                fail("source-ref", loc + "." + ref_name, str(exc))
        features = page.get("featureInventory")
        if not isinstance(features, list) or not features or any(not _nonempty(x) for x in features):
            fail("feature-inventory", loc, "Nichtleere Liste vorhandener Funktionen erforderlich.")
        status = page.get("implementationStatus")
        if not isinstance(status, str) or status not in {"planned", "implemented"}:
            fail("implementation-status", loc, "Nur planned oder implemented erlaubt.")
        implemented += status == "implemented"
        if phase == "implementation" and status != "implemented":
            fail("implementation-pending", loc, "Seite ist nicht als implemented belegt.")
        coverage = page.get("stateCoverage")
        if not isinstance(coverage, dict):
            fail("state-coverage", loc, "stateCoverage-Objekt fehlt.")
            coverage = {}
        required_states = bp["requiredStates"] if bp else []
        for state in required_states:
            if state not in coverage:
                fail("missing-state", loc, f"Pflichtzustand fehlt: {state}")
        for state, evidence in coverage.items():
            sloc = f"{loc}.stateCoverage.{state}"
            if not isinstance(evidence, dict) or not isinstance(evidence.get("status"), str) or evidence.get("status") not in state_counts or "evidence" not in evidence:
                fail("state-evidence", sloc, "status und evidence (Pfad oder null) erforderlich.")
                continue
            state_status = evidence["status"]
            state_counts[state_status] += 1
            evidence_path = evidence["evidence"]
            if state_status == "passed" and not _nonempty(evidence_path):
                fail("missing-evidence", sloc, "passed erfordert eine vorhandene nichtleere Evidenzdatei.")
            elif evidence_path is not None:
                try:
                    _safe_file(registry_path.parent, evidence_path)
                except (OSError, ValueError) as exc:
                    fail("missing-evidence", sloc, str(exc))
            if phase == "implementation" and state_status != "passed":
                fail("state-not-passed", sloc, f"Deklarierter Zustand bleibt {state_status}.")
    for missing in sorted(set(source_by_id) - ids):
        fail("unregistered-route", "sourceInventory", f"Quelldeklaration fehlt im Register: {missing} -> {source_by_id[missing]['route']}")
    aliases = {}
    for n, alias in enumerate(collections["aliases"]):
        loc = f"aliases[{n}]"
        if not isinstance(alias, dict) or not isinstance(alias.get("route"), str) or not isinstance(alias.get("target"), str):
            fail("alias", loc, "route und target erforderlich.")
            continue
        route, target = alias["route"], alias["target"]
        if not ROUTE.fullmatch(route) or route in routes or route in aliases:
            fail("alias", loc, "Aliasroute ungültig, doppelt oder zugleich kanonisch.")
        if target not in routes:
            fail("alias", loc, "Alias muss direkt auf eine kanonische registrierte Route zeigen.")
        aliases[route] = target
    for alias in inventory["aliases"]:
        if aliases.get(alias["route"]) != alias["target"]:
            fail("missing-source-alias", "aliases", f"Quellalias fehlt/falsch: {alias['route']} -> {alias['target']}")
    mounts = registry.get("additionalMounts")
    mounts = mounts if isinstance(mounts, list) else []
    mount_ids = [mount.get("id") for mount in mounts if isinstance(mount, dict)]
    if sorted(str(mid) for mid in mount_ids) != ["clinic-shell", "team"] or len(mounts) != 2:
        fail("additional-mount", "additionalMounts", "Klinik- und Team-Mount müssen je einmal registriert sein.")
    for source_mount in inventory.get("additionalMounts", []):
        mid = source_mount["id"]
        registered = next((m for m in mounts if isinstance(m, dict) and m.get("id") == mid), {})
        field = "views" if mid == "clinic-shell" else "targets"
        expected = source_mount[field]
        entries = registered.get(field)
        keys = expected[0].keys()
        actual = []
        if isinstance(entries, list) and all(isinstance(row, dict) for row in entries):
            actual = [{key: row.get(key) for key in keys} for row in entries]
        if (registered.get("entry") != source_mount["entry"] or registered.get("adapterCoverage") != "covered"
                or actual != expected):
            fail("additional-mount", mid, "Einstieg, Adapterabdeckung oder Ziele weichen vom Quellinventar ab.")
        for view in source_mount.get("views", []):
            target = aliases.get(view["target"], view["target"])
            page = source_by_id.get(view["id"], {})
            if page.get("route") != target or page.get("label") != view["label"]:
                fail("additional-mount", mid, f"Unpassendes Admin-Ziel für {view['hash']}.")
        if any(target["groupId"] not in groups for target in source_mount.get("targets", [])):
            fail("additional-mount", mid, "Teamziel mit unbekannter Gruppe.")
    report.update({
        "outcome": "failed" if errors else "passed",
        "productAcceptance": "not_assessed",
        "sourceInventory": inventory,
        "counts": {"sourcePages": len(inventory["pages"]), "registeredPages": len(collections["pages"]), "implementedPages": implemented, "groups": len(groups), "blueprints": len(blueprint_map), "states": state_counts},
        "errors": errors,
    })
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--phase", choices=("contract", "implementation"), required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = validate(args.registry.resolve(), args.source_root.resolve(), args.phase)
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report["outcome"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
