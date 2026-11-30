"""Document versions of a dictation, filled from its recording-type template.

PLAN-templates section 2.2. One row per version, append-only, like transcript
revisions. The current version is the row without a successor in the
``parent_document_id`` chain. ``append`` is an optimistic lock: it accepts a new
version only when ``parent_document_id`` names the current version (``None``
before the first one), otherwise ``stale_parent``. Unique indexes keep the chain
linear under concurrent writers. The document is its own artefact next to the
transcript; release, outputs and exports stay bound to the transcript revision.

Rows of private recordings may only be deleted by the private purge after the
deadline (database trigger exception in ``append_only_guards``).
Helpers flush only; the caller owns the transaction and authorization.
"""
from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Index, event, exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from src.clinic.append_only_guards import install_append_only_guards
from src.clinic.models import ClinicDictation, ClinicTranscriptRevision, _created_at, _in_check, _uuid
from src.clinic.recording_templates import ClinicRecordingTemplate, body_hash, normalise
from src.database import db

DOCUMENT_KINDS = ("AI", "HUMAN")


class DictationDocumentError(ValueError):
    """Invalid document input, a stale parent or an attempt to change a version."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class ClinicDictationDocument(db.Model):
    """One immutable version of the document of one dictation."""

    __tablename__ = "clinic_dictation_document"

    id = _uuid()
    dictation_id = db.Column(db.String(36), nullable=False)
    parent_document_id = db.Column(db.String(36), nullable=True)
    kind = db.Column(db.String(16), nullable=False)
    body_markdown = db.Column(db.Text, nullable=False)
    body_hash = db.Column(db.String(64), nullable=False)
    transcript_revision_id = db.Column(db.String(36), nullable=False)
    template_id = db.Column(db.String(36), nullable=False)
    template_version = db.Column(db.Integer, nullable=False)
    model_ref = db.Column(db.String(255), nullable=True)
    author_user_id = db.Column(db.Integer, nullable=True)
    created_at = _created_at()

    __table_args__ = (
        ForeignKeyConstraint(["dictation_id"], ["clinic_dictation.id"],
                             name="fk_clinic_dictation_document_dictation"),
        ForeignKeyConstraint(["parent_document_id"], ["clinic_dictation_document.id"],
                             name="fk_clinic_dictation_document_parent"),
        ForeignKeyConstraint(
            ["dictation_id", "transcript_revision_id"],
            ["clinic_transcript_revision.dictation_id", "clinic_transcript_revision.id"],
            name="fk_clinic_dictation_document_revision",
        ),
        ForeignKeyConstraint(["template_id"], ["clinic_recording_template.id"],
                             name="fk_clinic_dictation_document_template"),
        _in_check("kind", DOCUMENT_KINDS, "ck_clinic_dictation_document_kind"),
        CheckConstraint(
            "(kind = 'AI' AND model_ref IS NOT NULL AND length(trim(model_ref)) > 0)"
            " OR (kind = 'HUMAN' AND model_ref IS NULL)",
            name="ck_clinic_dictation_document_model_ref",
        ),
        # A linear chain: one successor per version, one first version per dictation.
        Index("uq_clinic_dictation_document_successor", "parent_document_id", unique=True,
              sqlite_where=db.text("parent_document_id IS NOT NULL"),
              postgresql_where=db.text("parent_document_id IS NOT NULL")),
        Index("uq_clinic_dictation_document_first", "dictation_id", unique=True,
              sqlite_where=db.text("parent_document_id IS NULL"),
              postgresql_where=db.text("parent_document_id IS NULL")),
    )


def _immutable(_mapper, _connection, _target):
    raise DictationDocumentError("immutable_document")


event.listen(ClinicDictationDocument, "before_update", _immutable)
event.listen(ClinicDictationDocument, "before_delete", _immutable)


def current(dictation_id: str) -> ClinicDictationDocument | None:
    """The version without a successor, or None before the first one."""
    child = aliased(ClinicDictationDocument)
    return (ClinicDictationDocument.query
            .filter(ClinicDictationDocument.dictation_id == dictation_id,
                    ~exists(select(child.id).where(
                        child.parent_document_id == ClinicDictationDocument.id)))
            .order_by(ClinicDictationDocument.created_at.desc(), ClinicDictationDocument.id)
            .first())


def history(dictation_id: str) -> list[ClinicDictationDocument]:
    """All versions of the dictation, oldest first along the chain."""
    rows = ClinicDictationDocument.query.filter_by(dictation_id=dictation_id).all()
    by_parent = {row.parent_document_id: row for row in rows}
    chain = []
    row = by_parent.get(None)
    while row is not None and len(chain) < len(rows):
        chain.append(row)
        row = by_parent.get(row.id)
    return chain


def get_for_dictation(dictation_id: str, document_id: str) -> ClinicDictationDocument | None:
    """A version only when it belongs to this dictation."""
    return ClinicDictationDocument.query.filter_by(
        id=document_id, dictation_id=dictation_id).one_or_none()


def append(dictation_id: str, parent_document_id: str | None, *, kind: str, body_markdown: str,
           transcript_revision_id: str, template_id: str, author_user_id: int | None,
           model_ref: str | None = None) -> ClinicDictationDocument:
    """Append a version after ``parent_document_id``; any other current version is ``stale_parent``.

    Content rules for the Markdown (PLAN section 6) belong to the caller.
    """
    if kind not in DOCUMENT_KINDS:
        raise DictationDocumentError("invalid_kind")
    if kind == "AI" and (not isinstance(model_ref, str) or not model_ref.strip()):
        raise DictationDocumentError("model_ref_required")
    if kind == "HUMAN" and model_ref is not None:
        raise DictationDocumentError("model_ref_not_allowed")
    if not isinstance(body_markdown, str):
        raise DictationDocumentError("invalid_markdown")
    if db.session.get(ClinicDictation, dictation_id) is None:
        raise DictationDocumentError("unknown_dictation")
    revision = db.session.get(ClinicTranscriptRevision, transcript_revision_id)
    if revision is None or revision.dictation_id != dictation_id:
        raise DictationDocumentError("unknown_transcript_revision")
    template = db.session.get(ClinicRecordingTemplate, template_id)
    if template is None:
        raise DictationDocumentError("unknown_template")

    head = current(dictation_id)
    if (head.id if head is not None else None) != parent_document_id:
        raise DictationDocumentError("stale_parent")
    row = ClinicDictationDocument(
        dictation_id=dictation_id, parent_document_id=parent_document_id, kind=kind,
        body_markdown=normalise(body_markdown), body_hash=body_hash(body_markdown),
        transcript_revision_id=transcript_revision_id, template_id=template.id,
        template_version=template.version, model_ref=model_ref, author_user_id=author_user_id,
    )
    try:
        with db.session.begin_nested():
            db.session.add(row)
            db.session.flush()
    except IntegrityError:
        # A concurrent writer appended after the same parent first.
        raise DictationDocumentError("stale_parent") from None
    return row


def create_tables(bind=None) -> None:
    """Registry hook: table and indexes with checkfirst, then the database guards."""
    engine = bind if bind is not None else db.engine
    ClinicDictationDocument.__table__.create(engine, checkfirst=True)
    for index in ClinicDictationDocument.__table__.indexes:
        index.create(engine, checkfirst=True)
    install_append_only_guards(engine)
