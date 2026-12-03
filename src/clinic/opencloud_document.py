"""Compare only the explicit test/export metadata and a confirmed clinical case reference."""
import json
import re

from src.clinic import release
from src.clinic.context_grants import ClinicContextGrantUse
from src.clinic.models import ClinicContextRevision
from src.database import db


class CaseMetadataError(ValueError):
    pass


def export_fid(markdown):
    lines = markdown.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return None
    fields = [line.partition(":")[2].strip() for line in lines[1:lines.index("---", 1)]
              if line.partition(":")[0].rstrip() == "fall_id" and ":" in line]
    if not fields:
        return None
    if len(fields) != 1:
        raise CaseMetadataError
    value = fields[0]
    if re.fullmatch(r"'(?:[^']|'')*'", value):
        return value[1:-1].replace("''", "'")
    if value.startswith('"'):
        try:
            return json.loads(value)
        except ValueError:
            raise CaseMetadataError from None
    if re.fullmatch(r"[\w.-]+", value):
        return value
    raise CaseMetadataError


def check_case_metadata(doc):
    fid = export_fid(doc.body_markdown)
    if fid is None:
        return
    # This provenance row is written only after a successful grant. Export never calls the KIS.
    for key in release._heads(ClinicContextRevision, doc.dictation_id):
        if db.session.get(ClinicContextGrantUse, key) is not None:
            context = db.session.get(ClinicContextRevision, key)
            if context.case_ref is not None and context.case_ref != fid:
                raise CaseMetadataError
