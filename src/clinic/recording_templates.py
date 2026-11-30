"""Versioned Markdown templates per recording type (PLAN-templates section 2.1).

One row per version, append-only. The current template of a recording type is
the row with the highest version. ``save`` appends ``expected_version + 1`` and
refuses a stale ``expected_version``. ``create_tables`` seeds version 1 of each
recording type from the built-in defaults once; a later run adds nothing.
Helpers flush only; the caller owns the transaction and authorization.
"""
from __future__ import annotations

import hashlib

from sqlalchemy import ForeignKeyConstraint, UniqueConstraint, event, func, insert, select
from sqlalchemy.exc import IntegrityError

from src.clinic.models import _created_at, _in_check, _uuid, new_id
from src.clinic.recording_type import SPEAKER_RANGES
from src.database import db

RECORDING_TYPES = tuple(SPEAKER_RANGES)
SUMMARY_MAX_CHARS = 8_000

# Version 1 per recording type, Swiss spelling (PLAN-templates section 8).
DEFAULT_TEMPLATES: dict[str, str] = {
    "bericht": (
        "## Anlass\n"
        "## Verlauf\n"
        "## Befund\n"
        "## Beurteilung\n"
        "## Weiteres Vorgehen\n"
    ),
    "sitzung": (
        "## Teilnehmende\n"
        "## Themen\n"
        "## Besprochenes\n"
        "## Beschlüsse\n"
        "## Aufgaben (wer, was, bis wann)\n"
        "## Nächster Termin\n"
    ),
    "patientengespraech": (
        "## Anlass des Gesprächs\n"
        "## Anliegen der Patientin oder des Patienten\n"
        "## Gesprächsinhalt\n"
        "## Vereinbarungen\n"
        "## Nächste Schritte\n"
    ),
    "notiz": (
        "> Nur für Sie sichtbar. Bitte keine Patientendaten.\n"
        "\n"
        "## Gedanken\n"
        "## Ideen\n"
        "## Zu erledigen\n"
    ),
}


class RecordingTemplateError(ValueError):
    """Invalid template input, a stale version or an attempt to change a version."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class ClinicRecordingTemplate(db.Model):
    """One immutable version of the Markdown template of one recording type."""

    __tablename__ = "clinic_recording_template"

    id = _uuid()
    recording_type = db.Column(db.String(32), nullable=False)
    version = db.Column(db.Integer, nullable=False)
    body_markdown = db.Column(db.Text, nullable=False)
    # NULL uses the built-in summary template for this recording type.
    summary_markdown = db.Column(db.Text, nullable=True)
    body_hash = db.Column(db.String(64), nullable=False)
    letterhead_template_id = db.Column(db.String(36), nullable=True)
    # NULL only for the version 1 seeded from DEFAULT_TEMPLATES.
    created_by_user_id = db.Column(db.Integer, nullable=True)
    created_at = _created_at()

    __table_args__ = (
        UniqueConstraint("recording_type", "version", name="uq_clinic_recording_template_version"),
        ForeignKeyConstraint(["letterhead_template_id"], ["clinic_template.id"],
                             name="fk_clinic_recording_template_letterhead"),
        _in_check("recording_type", RECORDING_TYPES, "ck_clinic_recording_template_type"),
        db.CheckConstraint("version >= 1", name="ck_clinic_recording_template_version"),
    )


def _immutable(_mapper, _connection, _target):
    raise RecordingTemplateError("immutable_template")


event.listen(ClinicRecordingTemplate, "before_update", _immutable)
event.listen(ClinicRecordingTemplate, "before_delete", _immutable)


def normalise(text: str) -> str:
    """CRLF to LF and no trailing spaces per line; the hash input."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip(" \t") for line in lines)


def body_hash(text: str) -> str:
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()


def normalise_summary(markdown: str) -> str:
    if not isinstance(markdown, str) or not markdown.strip() or "\x00" in markdown:
        raise RecordingTemplateError("invalid_summary_markdown")
    if len(markdown) > SUMMARY_MAX_CHARS:
        raise RecordingTemplateError("summary_markdown_too_large")
    return normalise(markdown)


def _check_type(recording_type) -> str:
    if recording_type not in RECORDING_TYPES:
        raise RecordingTemplateError("unknown_recording_type")
    return recording_type


def current(recording_type: str) -> ClinicRecordingTemplate | None:
    """Highest version of ``recording_type`` or None before the seed ran."""
    _check_type(recording_type)
    return (ClinicRecordingTemplate.query
            .filter_by(recording_type=recording_type)
            .order_by(ClinicRecordingTemplate.version.desc())
            .first())


def get_version(recording_type: str, version: int) -> ClinicRecordingTemplate | None:
    _check_type(recording_type)
    return ClinicRecordingTemplate.query.filter_by(
        recording_type=recording_type, version=version).one_or_none()


def versions(recording_type: str) -> list[ClinicRecordingTemplate]:
    """All versions, newest first."""
    _check_type(recording_type)
    return (ClinicRecordingTemplate.query
            .filter_by(recording_type=recording_type)
            .order_by(ClinicRecordingTemplate.version.desc())
            .all())


def save(recording_type: str, expected_version: int, body_markdown: str,
         letterhead_template_id: str | None, actor: int | None, *,
         summary_markdown: str | None = None) -> ClinicRecordingTemplate:
    """Append ``expected_version + 1``; another current version means ``stale_version``.

    Content rules for the Markdown (PLAN section 6) belong to the caller.
    """
    _check_type(recording_type)
    if type(expected_version) is not int or expected_version < 0:
        raise RecordingTemplateError("stale_version")
    if not isinstance(body_markdown, str) or not body_markdown.strip():
        raise RecordingTemplateError("invalid_markdown")
    if summary_markdown is not None:
        summary_markdown = normalise_summary(summary_markdown)
    if letterhead_template_id is not None and not isinstance(letterhead_template_id, str):
        raise RecordingTemplateError("unknown_letterhead")
    latest = db.session.scalar(
        select(func.max(ClinicRecordingTemplate.version))
        .where(ClinicRecordingTemplate.recording_type == recording_type))
    if (latest or 0) != expected_version:
        raise RecordingTemplateError("stale_version")
    row = ClinicRecordingTemplate(
        recording_type=recording_type, version=expected_version + 1,
        body_markdown=normalise(body_markdown), body_hash=body_hash(body_markdown),
        summary_markdown=summary_markdown,
        letterhead_template_id=letterhead_template_id, created_by_user_id=actor,
    )
    try:
        with db.session.begin_nested():
            db.session.add(row)
            db.session.flush()
    except IntegrityError:
        # A concurrent save took the same version number.
        raise RecordingTemplateError("stale_version") from None
    return row


def seed_defaults(bind) -> int:
    """Insert version 1 for every recording type without any row; return the count."""
    table = ClinicRecordingTemplate.__table__
    created = 0
    for kind, body in DEFAULT_TEMPLATES.items():
        try:
            with bind.begin() as conn:
                exists = conn.execute(
                    select(table.c.id).where(table.c.recording_type == kind).limit(1)
                ).first()
                if exists is not None:
                    continue
                conn.execute(insert(table).values(
                    id=new_id(), recording_type=kind, version=1,
                    body_markdown=normalise(body), body_hash=body_hash(body),
                    letterhead_template_id=None, created_by_user_id=None,
                ))
                created += 1
        except IntegrityError:
            # Another process seeded the same type first.
            continue
    return created


def create_tables(bind=None) -> None:
    """Registry hook: ensure the table and additive column, then seed once."""
    from src.utils.database import add_column_if_not_exists

    engine = bind if bind is not None else db.engine
    ClinicRecordingTemplate.__table__.create(engine, checkfirst=True)
    add_column_if_not_exists(engine, ClinicRecordingTemplate.__tablename__, "summary_markdown", "TEXT")
    seed_defaults(engine)
