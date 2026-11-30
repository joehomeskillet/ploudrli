# TPL-03 — DOCX-Rendering des Dokuments mit Klinik-Briefkopf

Branch `clinic/par-tpl-03-tpl-docx-rendering-des-dokuments-mit-klinik-briefkopf-`, base `stack/tpl-03` (`a8a5a8693`). Commit `d34c01c91`. Not pushed.

The previous `.wp/REPORT.md` belonged to another package (TAIL-FEAT / WAVE3-REPAIR) and was replaced. There were no uncommitted partial edits and no `.wp/FINDINGS.md`.

## Files

- new `src/clinic/document_docx.py` — `render_document_docx(markdown, *, recording_type, recording_time, author_name, letterhead=None, draft=False) -> bytes`.
- new `tests/clinic/test_tpl_docx.py` — 14 tests, synthetic letterheads built with python-docx.
- `src/clinic/docx_template.py` unchanged (`git diff --stat a8a5a8693 HEAD` lists only the two new files).

## Acceptance criteria

| Criterion | How it is met | Test |
|---|---|---|
| Headings, bullets, bold land at the mark (text and bookmark); header and footer byte-equal | The one mark paragraph (via `_mark_paragraphs`) is replaced by the blocks: `Heading1..3` / `ListBullet` if the style id exists in `word/styles.xml`, otherwise bold 12 pt / «• » text; numbered as «n. » text; quotes italic; `w:b` / `w:i` per run. Only changed XML parts are re-serialised; every other part (headers, footers, styles, media) is copied as raw bytes. | `test_blocks_land_at_the_mark_and_header_footer_stay_byte_equal[text-mark/bookmark]`, `test_missing_styles_fall_back_to_bold_heading_and_bullet_text` |
| Missing or multiple mark and macro package give `TemplateMarkError` | Same checks and codes as `insert_into_template`: `missing` (also no `insertion_mark` set), `ambiguous`, `macro`, `invalid`. | `test_bad_letterhead_raises_template_mark_error` (5 cases) |
| Without letterhead valid DOCX with Heading 2 and List Bullet | `new_document()` + `add_document_header(doc, <Aufnahmeart>, [Datum, Autor])`, blocks with `Heading 1..3`, `List Bullet`, `List Number`; reopened with python-docx. | `test_without_letterhead_is_a_valid_docx_with_word_styles` |
| `draft=True` sets `DRAFT_MARK`; `PATIENT_NAME` empty; optional marks filled when exactly once | Draft line is the first paragraph (plain) or the first paragraph at the mark (letterhead); private types (`PRIVATE_TYPES`) never get it. `DICTATION_TITLE` = type label, `DATE` = dd.mm.yyyy Europe/Zurich, `PROVIDER_NAME` = author; filled only when found exactly once (text or bookmark; bookmark and run props kept). `PATIENT_NAME` is cleared wherever it appears. | `test_draft_mark_is_the_first_line_and_private_types_never_get_it`, `test_optional_marks_are_filled_once_and_patient_name_stays_empty`, `test_optional_bookmark_is_filled_and_keeps_the_bookmark` |
| Deterministic output; `docx_template.py` unchanged, helpers imported | Letterhead: ZIP entries keep the template's timestamps. Plain: repacked with fixed ZIP time 1980-01-01, core dates pinned to 2000-01-01. `_xml_parts`, `_has_macro`, `_mark_paragraphs`, `TemplateMarkError` imported. | `test_output_is_deterministic`, `test_helpers_are_imported_from_docx_template_not_copied` |

## Decisions and notes

- Type labels (`Bericht`, `Sitzung`, `Patientengespräch`, `Persönliche Notizen`) are a small map in the module, the same as `RECORDING_TYPES` in `static/js/clinic/recordings-ui.js`; no server-side map existed.
- The private-type rule for the draft mark is enforced inside the renderer, not only by the caller.
- An optional mark that equals the letterhead's insertion mark is skipped.
- Not in scope: route, 422 text, filename and the letterhead lookup per recording type (later TPL packages). No UI change, so no browser check or persona panel is needed for this package.
- Tools: `venv/bin/python -m ruff` is not installed; the host `ruff` was used.

## Verbatim test output

`rtk venv/bin/python -m pytest tests/clinic/test_tpl_docx.py tests/clinic/test_tpl_markdown.py tests/clinic/test_wp_template_export_api.py -q -p no:cacheprovider --timeout=120`:
```
........................................................................ [ 96%]
...                                                                      [100%]
75 passed in 8.45s
```

`rtk ruff check src/clinic/document_docx.py tests/clinic/test_tpl_docx.py`:
```
Ruff: No issues found
```

Not run: full suite and the rest of the gate (host limit; the orchestrator gates).

WP-REPORT: DONE — document_docx.py renders restricted Markdown to DOCX with letterhead mark/bookmark or plain; 14 new tests pass (d34c01c91)
