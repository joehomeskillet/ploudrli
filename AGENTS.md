# AGENTS.md

## Purpose

Ploudrli: standalone web-only clinic dictation app for Klinik Südhang. Historically derived from Speakr v0.11.1 (commit `48d3018fb7d80b77f897bedd86bcc89b5034d1f5`, AGPL-3.0); there is no upstream sync. Only the clinic behaviour exists (owner decision Q-STANDALONE, 2026-11-28).

- Published release branch: `main`. Development and integration branch: `dev`.
- `fork` (joehomeskillet/ploudrli) is the project repository. `origin` (murtaza-nasir/speakr) is the historical source, read-only: never merge, rebase or cherry-pick from it.
- Work packages branch locally from `dev`. The orchestrator promotes tested changes from `dev` to `main` by pull request.

## Source of truth

`clinic-spec/CLAUDE.md` is the binding work order. It takes precedence over this file and over every other spec or planning document; if they disagree, follow `clinic-spec/CLAUDE.md`.

When Ploudrli needs a new feature or UI pattern, check the sibling project `../flask-tabler-starter` (relative to the main checkout). Reuse suitable components, templates and tests within Ploudrli’s existing stack and clinic rules.

## Hard boundaries

- No native dictation client. No Windows, Electron, Tauri or WPF dictation app, no browser extension, no native messaging, no localhost tunnel.
- `apps/windows-import` holds the only local agents: the import agent and the device service. The import agent only imports dictation files from approved devices and folders, plus the narrow post-processing the spec allows. The device service only maintains approved Philips dictation devices (author list, recording encryption, power saving, firmware; no PIN function) through typed, signed device jobs that it pulls from the server, and only through manufacturer-documented interfaces (owner decisions O-WG-06 and O-WG-09, 2026-12-04). The device settings profile is transferred automatically when an approved device is connected to a Südhang workstation, with an audit entry, a backup before, a comparison after and abort on error. Neither agent records, plays, edits text, automates other applications, listens on a local port or runs generic commands. No reverse-engineered device protocols, no decompiled vendor code, no unknown HID reports. A firmware update needs an approved package, a lab-released model and the separate authorization of `clinic-spec/CLAUDE.md` §8.
- New domain code goes under `src/clinic/`. Clinic tests go under `tests/clinic/`.
- No framework rewrite. Keep the existing Flask, SQLAlchemy, Vue and Tailwind stack.
- No new general-purpose queue. Reuse `ProcessingJob` and `JobQueue`.
- No cloud ASR. Speech recognition runs locally only.
- Never weaken tests of behaviour that stays: do not edit, relax, skip or delete their assertions to make a test pass. Tests of removed Speakr features are deleted together with the feature, and tests of Speakr behaviour that the clinic replaced are rewritten to the clinic behaviour — only in packages the orchestrator marks `allow_upstream_tests`, each test listed with its reason in the report.
- No new CLINIC_MODE branches; clinic behaviour is unconditional (the switch is removed by the SA packages).
- Keep LICENSE (AGPL-3.0) and the Speakr copyright and attribution notice; users of the web app must be able to obtain the source (AGPL §13).
- Database tables and columns used only by removed Speakr features are dropped by a dedicated migration package after a verified backup of the staging database; never drop anything the clinic uses.
- Open web gaps listed in `clinic-spec/planning/web-parity-gaps.json` stay open. Do not mark them closed and do not drop their scope silently.
- A test is marked passed only with real execution evidence (verbatim command output). Mocks are not evidence for Philips devices, Entra, KIS or foot pedals.
- No production deploy. No push or merge without explicit authorization. No data deletion.

## UI rules (owner)

- Every operational action (for example start recording, save, assign, filter, delete) is visibly a button (border or fill, at least 44 px, 48 px on touch, visible focus). Never style an operational action as plain text or as a link (owner Q-BUTTONS, 2026-11-30: «alle Knöpfe als Knöpfe, kein Text als Link»).
- Navigation, brand and account stay flat (owner design correction 2026-12-04, design manifest 1.1, DM-01, DM-06, DM-10, DM-17): the original logo without frame or tile, main tabs as flat text tabs with a bordeaux underline on the active tab, the account as an unboxed avatar, recording titles as unboxed row navigation. Each of them still has a target of at least 44 px (48 px on touch), an accessible name and visible focus. A native `<button>` tag does not make a navigation element a boxed button. Real page navigation may stay a link.
- One clear primary action per screen; plain Swiss High German with «ss», never «ß».

## Binding design manifest

For every UI, UX, copy, styling or component work package, read `docs/design/DESIGN_MANIFEST.md` (version 1.2, rules DM-01 to DM-22 plus the admin extension), `docs/design/DESIGN_GOVERNANCE.md` and `docs/design/AGENT_DESIGN_CHECKLIST.md` before implementation. `static/css/tokens.css` is the single implementation source for shared design tokens. Reuse existing clinic components and the original brand assets in `static/img/brand/`; do not create a parallel design system. The entry files `CLAUDE.md`, `GEMINI.md`, `DESIGN.md` and `clinic-spec/START_CLAUDE.md` only point to this file and to `docs/design/`; they carry no design rules of their own.

The manifest refines the owner UI rules above. It does not override `clinic-spec/CLAUDE.md`, permissions, clinical behaviour, source provenance, release gates or the worker contract. Keep all existing features and status mappings unless the owner explicitly changes their scope. Mobile remains the recording companion; desktop remains the writing workplace.

The orchestrator includes the manifest version and the relevant `DM-xx` rule IDs in each delegated UI task and tells running workers about rule changes. Every UI worker adds the report block from `docs/design/AGENT_DESIGN_CHECKLIST.md` (rules applied, affected personas, real verification evidence, remaining design deviations) to its report, before the `WP-REPORT` line. A screenshot or mockup alone is not execution evidence; keep `passed`, `not_run` and `blocked` distinct.

## Mandatory admin page blueprints

For every new or changed administration page, also read `docs/design/admin/ADMIN_BLUEPRINTS.md` (version 1.0, rules ADM-01 to ADM-12), `ADMIN_REGISTRY.json`, `ADMIN_PAGE_CONTENT.json` and the applicable cases in `ABNAHME_ADMIN.md` before implementation. Use the common ABP-00 shell and exactly one main ABP-01 through ABP-06. The confirmed flat design and existing DM rules remain unchanged.

Every reachable admin target, including direct-only targets and existing aliases, must be inventoried independently from the registry and assigned its group, blueprint, existing component/capability references, primary action or explicit none, real save boundaries, preserved subfunctions and state evidence. Preserve server-side authorisation and each existing transaction/version contract. A navigation registry does not grant permissions. Do not introduce a second shell, palette, button system or global save transaction.

Before integration, run the admin contract check against the actual checkout and the existing rendered design/function gates. The full implementation phase must reject planned pages and every declared state without real passing evidence, including additional domain-specific write/conflict states. Evidence must be bound to the tested commit; existence of a file alone is insufficient. New routing locations require an independent inventory adapter. Do not weaken tests, blueprint states or baselines to obtain a pass.

The orchestrator assigns the relevant ADM/ABP identifiers and `docs/design/admin/AGENT_ADMIN_AUFTRAG_VORLAGE.md` to each worker. Workers report preserved functionality, actual save boundaries, rights, static/rendered/interactive checks and remaining blockers before the existing WP-REPORT line. An HTML mockup is a design example, not product acceptance. The contract check is `npm run design:admin` (`scripts/design/admin/verify_admin_blueprints.py`, phase `contract` against this checkout); its counterexamples in `tests/design/admin/` run in the full pytest gate. `npm run design:admin -- --phase implementation` fails until every admin page is implemented with passing state evidence; binding that evidence to the tested commit is not automated yet and stays a review duty.

## Persona panel

Klinik Südhang is an addiction clinic. Most users have limited technical experience. Run the panel once per new or changed author, typist or team lead flow before the owner makes UX decisions. One run covers the flow change across its commits. Budget about 120,000 tokens per run on the subscription.
The outpatient centres are far from the main clinic and have no on-site IT. Their dictations are typed centrally in Bern.

```
python3 scripts/persona_panel/persona_panel.py walkthrough "Flow name" /path/to/staging.png
python3 scripts/persona_panel/persona_panel.py brainstorm "Question about the flow"
```

Use `walkthrough --own-view <flow> <hash-route>...` only on staging and only with synthetic accounts.
Use synthetic personas and staging screenshots with synthetic data only. Never include patient data or private fixtures. Findings are suggestions for the owner. Fix blocker findings or explain them in the work-package report.

## Gate

Run from the worktree root. Each line is a separate command. Record the output verbatim.
For a single checkout, run the commands in the listed order.

```
uv pip install --python venv/bin/python --require-hashes --no-deps -r requirements.lock -r requirements-dev.lock
scripts/build_css.sh
venv/bin/python -m pytest tests/ -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120
venv/bin/python -m pytest tests/clinic -q -p no:cacheprovider
venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
npm test
```

Run these design gates in addition to the six release-runner commands.

```
npm run test:design
npm run design:tokens
npm run design:lint -- --base=fork/dev
npm run design:admin
```

For every UI change, additionally run `npm run design:audit -- --views=<affected views>` (views from `scripts/design/audit.config.json`) and put its result in the report.

For a committed release candidate, run `rtk python3 scripts/run_release_gates.py --expected <full-commit-sha> --inputs <prepared-checkout> <new-run-directory>`.
Use an output directory outside both checkouts. The prepared checkout supplies the Python interpreter, project Node dependencies and downloaded browser assets.
The runner installs the locked Python dependencies in its own environment and builds CSS before testing. It runs the full pytest suite and the serial clinic suite in parallel in separate checkouts and temporary directories. With an external test database or `--serial`, it runs them in sequence.
Promote only when the runner exits zero and all six entries in `receipt.json` show `passed`, exit zero and the requested commit. Each numbered log contains its gate output. CI and browser acceptance remain separate release requirements.

## Worker contract

- Each work package gets its own git worktree under `.claude/worktrees/`, branched from `dev`.
- Commit only on that work package's local branch. The orchestrator owns pushes and merges to `dev` and `main`.
- Report the commit hash and the verbatim gate output.
- The last line of the report is `WP-REPORT: DONE — <summary>` or `WP-REPORT: BLOCKED — <reason>`.
- Shell calls: every call is `rtk <cmd>`, one command per call. No `rtk proxy`, no `&&`, `;` or `||` chains, no pipes.

## Resolved baseline issue (NS-15)

`tests/test_audit_log_coverage.py::test_no_marker_reaches_a_row_or_a_fallback_line` used to fail order-dependently in the parallel gate run (`-n 4 --dist loadfile`). Root cause: the audit writer backoff used `time.sleep`, which ignored `flush()` setting `_wake`, so a later test saw an empty queue, a non-idle writer, and `flush(timeout=20)` timed out before fallback lines appeared. Fixed by using `_wake.wait` for backoff (`8eaba5911`); regression: `tests/test_audit_log_core.py::test_flush_wakes_the_writer_out_of_the_backoff`.
