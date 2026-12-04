"""Pure helpers for clinic population loading, skill tree display, and meeting briefs."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

KLINIK_POPULATION = Path("/nvmetank1/projects/personas/populations/klinik-suedhang")
BRANCH_ORDER = ("Fach", "Werkzeug", "Sitzung")


@dataclass(frozen=True)
class PersonaSpec:
    id: str
    group: str
    path: Path
    name: str
    title: str
    skills: tuple[str, ...]


def run_ids(ids: Sequence[str], worker, *, parallel: bool, workers: int = 8) -> None:
    """Call worker(pid) once per id. Sequential when parallel is false."""
    if not parallel or len(ids) < 2:
        for pid in ids:
            worker(pid)
        return

    executor = ThreadPoolExecutor(max_workers=min(len(ids), workers))
    try:
        futures = [executor.submit(worker, pid) for pid in ids]
        for future in as_completed(futures):
            future.result()
    finally:
        executor.shutdown(wait=True, cancel_futures=True)


def load_population(
    panel_dir: Path,
    population_dir: Path = KLINIK_POPULATION,
) -> dict[str, PersonaSpec]:
    """Load persona specs from the clinic population if present, else the flat panel."""
    use_population = population_dir.is_dir()
    paths = sorted(
        population_dir.rglob("*.agent.json")
        if use_population
        else panel_dir.glob("*.agent.json")
    )
    entries: dict[str, PersonaSpec] = {}
    for path in paths:
        pid = path.name.removesuffix(".agent.json")
        if pid in entries:
            raise ValueError(f"duplicate persona id: {pid}")
        group = path.parent.name if use_population else "Panel"
        raw = json.loads(path.read_text(encoding="utf-8"))
        profile = raw.get("persona") if isinstance(raw, dict) else {}
        if not isinstance(profile, dict):
            profile = {}
        raw_name = profile.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else pid
        occupation = profile.get("occupation")
        raw_title = occupation.get("title") if isinstance(occupation, dict) else None
        title = raw_title.strip() if isinstance(raw_title, str) and raw_title.strip() else pid
        raw_skills = profile.get("skills")
        skills = (
            tuple(item.strip() for item in raw_skills if isinstance(item, str) and item.strip())
            if isinstance(raw_skills, list)
            else ()
        )
        entries[pid] = PersonaSpec(
            id=pid,
            group=group,
            path=path,
            name=name,
            title=title,
            skills=skills,
        )
    return {pid: entries[pid] for pid in sorted(entries)}


def group_skills(skills: Sequence[str]) -> dict[str, list[str]]:
    """Group skill lines by prefix before the first ': ', defaulting to 'Fach'."""
    buckets: dict[str, list[str]] = {}
    for raw in skills:
        if not isinstance(raw, str):
            continue
        entry = raw.strip()
        if not entry:
            continue
        if ": " in entry:
            prefix, line = entry.split(": ", 1)
            branch = prefix.strip() or "Fach"
            text = line.strip()
        else:
            branch = "Fach"
            text = entry
        if text:
            buckets.setdefault(branch, []).append(text)
    ordered: dict[str, list[str]] = {}
    for branch in BRANCH_ORDER:
        if branch in buckets:
            ordered[branch] = buckets[branch]
    for branch, lines in buckets.items():
        if branch not in ordered:
            ordered[branch] = lines
    return ordered


def format_skill_tree(personas: Iterable[PersonaSpec]) -> str:
    """Format personas grouped by department with their grouped skill branches."""
    by_group: dict[str, list[PersonaSpec]] = {}
    for persona in personas:
        by_group.setdefault(persona.group, []).append(persona)
    lines: list[str] = []
    for group in sorted(by_group):
        lines.append(group)
        for persona in sorted(by_group[group], key=lambda item: item.id):
            lines.append(f"  {persona.id} — {persona.name} ({persona.title})")
            for branch, items in group_skills(persona.skills).items():
                lines.append(f"    {branch}")
                for item in items:
                    lines.append(f"      - {item}")
    return "\n".join(lines)


def load_clinic_context(path: Path) -> str:
    """Return the clinic working context, or empty when the file is missing or unreadable."""
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return ""


def meeting_brief(
    subject: str,
    skills: Sequence[str],
    prior: Sequence[tuple[str, str]] = (),
    context: str = "",
) -> str:
    """Build the sequential German meeting prompt for one persona."""
    skill_lines = "\n".join(f"- {skill}" for skill in skills) if skills else "- (keine angegeben)"
    prior_lines = (
        "\n".join(f"{name}: {text}" for name, text in prior)
        if prior
        else "(Noch keine Wortmeldungen.)"
    )
    extra = f"\nKontext:\n{context.strip()}\n" if context and context.strip() else ""
    return (
        f"Sitzungsthema: {subject}\n"
        f"{extra}\n"
        f"Deine Fähigkeiten:\n{skill_lines}\n\n"
        f"Bisherige Wortmeldungen:\n{prior_lines}\n\n"
        "Auftrag: Gib genau eine kurze Wortmeldung auf Deutsch aus Sicht deiner eigenen Fähigkeiten ab "
        "und gehe auf das schon Gesagte ein. "
        "Keine Patientendaten, keine echten Namen. "
        "TALK einmal, dann DONE."
    )
