"""P16 through the real app: native clipboard flavors and released file downloads."""

import os
import re
from datetime import datetime, timezone
from email import message_from_bytes
from html import unescape
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from flask import Flask
from playwright.sync_api import Locator, Page, expect, sync_playwright

import test_wp_mount_correction as mount
from src.clinic import presets
from src.clinic.models import ClinicAudioRevision, ClinicContextRevision, ClinicDictation, ClinicRelease
from src.clinic.output import ClinicOutputReceipt
from src.clinic.release import create_release
from src.clinic.revisions import current_revision
from src.database import db
from test_wp_template_export_api import MARK, PLAIN, _office_runs, _office_template
from test_wp_v8_130_release_browser import _capture, _open_output, _output_dom

AUTHOR = 'author213@local.test'
BOLD = 'Befund'
BODY = f'Korrigierter {BOLD}.'
FORMATS = ('txt', 'docx', 'rtf', 'odt', 'mht')
SUCCESS = 'In die Zwischenablage kopiert.'


@pytest.fixture
def output_scene(tmp_path, monkeypatch):
    grant_at = '    rec = Recording('
    seed_at = '    dictation_id = dic.id'
    assert grant_at in mount.SERVER and seed_at in mount.SERVER
    server = mount.SERVER.replace(
        grant_at, "    pools.allow(author.id, 'own', actor_id=admin.id, actions=('export',))\n" + grant_at,
    ).replace(seed_at, f'''
    from src.clinic.models import ClinicContextRevision
    from src.clinic.revisions import add_human_revision, current_revision
    from src.clinic.richtext import CanonicalDocument, ClinicRichTextSnapshot, Node, Segment

    text = add_human_revision(dic, current_revision(dic), {BODY!r}, typist.id)
    doc = CanonicalDocument((Node('p1', 'paragraph', (
        Segment(id='s1', text='Korrigierter '), Segment(id='s2', text={BOLD!r}, bold=True),
        Segment(id='s3', text='.'),
    )),))
    db.session.add_all([
        ClinicRichTextSnapshot(revision_id=text.id, version=1, payload=doc.to_payload()),
        ClinicContextRevision(dictation_id=dic.id, source_system='synthetic', tenant_scope='test',
                              case_ref='SYN-P205', patient_ref='opaque'),
    ])
    db.session.commit()
{seed_at}''')
    original_env = mount._env
    inspector = Flask(__name__)

    def local_profile(path, clinic):
        env = original_env(path, clinic)
        inspector.config['SQLALCHEMY_DATABASE_URI'] = env['SQLALCHEMY_DATABASE_URI']
        return {**env, 'CLINIC_PROFILE': 'staging', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true',
                'CLINIC_KIS_DELIVERY_ENABLED': 'false', 'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1'}

    monkeypatch.setattr(mount, '_env', local_profile)
    with mount._live_correction_server(tmp_path, server) as (base, did):
        db.init_app(inspector)
        yield base, did, inspector
        with inspector.app_context():
            db.engine.dispose()


def _capture_output(page: Page, output: Locator, state: str) -> None:
    if dest := os.environ.get('P205_ARTIFACTS_DIR'):
        path = Path(dest)
        path.mkdir(parents=True, exist_ok=True)
        viewport = page.viewport_size
        focus = (output.locator('[data-target=txt]') if state == 'rows'
                 else output.get_by_role('heading', name='Ausgabe', exact=True))
        _capture(page, focus, path, f'p16-{state}')
        (path / f'p16-{state}.html').write_text(_output_dom(page), encoding='utf-8')
        if viewport is not None:
            page.set_viewport_size(viewport)


def _copy(page: Page, buttons: Locator, label: str) -> dict:
    with page.expect_response(lambda r: r.url.endswith('/outcome') and '/clipboard/' in r.url) as reported:
        buttons.get_by_role('button', name=label, exact=True).click()
    assert reported.value.ok, reported.value.text()
    expect(buttons.get_by_role('status')).to_have_text(SUCCESS)
    return page.evaluate('''async () => {
        const items = await navigator.clipboard.read();
        if (items.length !== 1) throw new Error(`Expected one clipboard item, got ${items.length}`);
        const [item] = items;
        return Object.fromEntries(await Promise.all(item.types.map(async type =>
            [type, await (await item.getType(type)).text()])));
    }''')


def _confirm_receipts_and_release(inspector: Flask, did: str) -> tuple[str, str]:
    with inspector.app_context():
        dic = db.session.get(ClinicDictation, did)
        assert dic is not None
        text = current_revision(dic)
        assert text is not None
        receipts = db.session.query(ClinicOutputReceipt).filter_by(dictation_id=did).all()
        observed = [(r.text_format, r.transcript_revision_id, r.text_hash, r.actor_user_id, r.target)
                    for r in receipts]
        assert sorted(observed) == [
            (fmt, text.id, text.normalised_text_hash, dic.author_user_id, 'browser')
            for fmt in ('FORMATTED', 'PLAIN')
        ]
        assert {r.channel for r in receipts} == {'CLIPBOARD'}
        assert db.session.query(ClinicRelease).filter_by(dictation_id=did).count() == 0

        return _release_dictation(dic, text)


def _release_dictation(dic, text) -> tuple[str, str]:
    audio = db.session.query(ClinicAudioRevision).filter_by(dictation_id=dic.id).one()
    context = db.session.query(ClinicContextRevision).filter_by(dictation_id=dic.id).one()
    release = create_release(dic, audio, text, context, text.normalised_text_hash, dic.author_user_id,
                             {'allowed': True}, datetime.now(timezone.utc),
                             document_type='report', release_type='clinical')
    db.session.commit()
    return text.id, release.id


def _download_text(path: Path, fmt: str) -> str:
    if fmt in ('txt', 'rtf'):
        return path.read_text(encoding='utf-8')
    if fmt == 'mht':
        # OneNote web archive: the text sits in the base64 HTML part of the multipart/related message.
        html = next(part for part in message_from_bytes(path.read_bytes()).walk()
                    if part.get_content_type() == 'text/html')
        return unescape(re.sub(r'<[^>]+>', '', html.get_payload(decode=True).decode('utf-8')))
    with ZipFile(path) as archive:
        member = 'word/document.xml' if fmt == 'docx' else 'content.xml'
        return ''.join(ElementTree.fromstring(archive.read(member)).itertext())


def _check_downloads(page: Page, output: Locator, revision_id: str, release_id: str) -> None:
    expect(output.locator('[data-target]')).to_have_count(len(FORMATS))
    for i, fmt in enumerate(FORMATS):
        row = output.locator(f'[data-target={fmt}]')
        with page.expect_response(lambda r: r.url.endswith('/exports') and r.request.method == 'POST') as exported:
            row.get_by_role('button', name='Ausgabe starten').click()
        assert exported.value.status == 201, exported.value.text()
        job = exported.value.json()
        assert (job['format'], job['status'], job['revision_id'], job['release_id']) == (
            fmt, 'ready', revision_id, release_id,
        )
        expect(row.get_by_role('status')).to_have_text('Datei erzeugt')
        with page.expect_download() as downloaded:
            row.get_by_role('link', name='Herunterladen').click()
        download = downloaded.value
        assert download.suggested_filename.endswith(f'.{fmt}')
        assert BODY in _download_text(download.path(), fmt)
        for prior in FORMATS[:i + 1]:
            expect(output.locator(f'[data-target={prior}]').get_by_role('status')).to_have_text(
                'Download gestartet — der Browser bestätigt das Speichern nicht')
        for untouched in FORMATS[i + 1:]:
            untouched_row = output.locator(f'[data-target={untouched}]')
            expect(untouched_row.get_by_role('button', name='Ausgabe starten')).to_be_enabled()
            expect(untouched_row.get_by_role('status')).to_have_count(0)


def test_p16_working_copy_and_released_downloads(output_scene):
    base, did, inspector = output_scene
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            typist = mount._login(browser, base, mount.TYPIST)
            typist.evaluate('window.showSaveFilePicker = undefined')
            empty = _open_output(typist, did)
            expect(typist).to_have_url(re.compile(r'#/diktat/ausgabe$'))
            # Owner F2: typist without export sees who exports, not a locked table.
            expect(empty.get_by_test_id('who-exports')).to_have_text('Die Ausgabe macht das Sekretariat.')
            expect(empty.locator('.subline')).to_have_text('Dieses Diktat können Sie hier nicht ausgeben.')
            expect(empty.get_by_test_id('not-released')).to_have_count(0)
            expect(empty.locator('[data-target]')).to_have_count(0)
            expect(empty.get_by_role('table')).to_have_count(0)
            expect(empty.get_by_role('button', name=re.compile('kopieren'))).to_have_count(0)
            expect(empty.get_by_role('link', name='Herunterladen')).to_have_count(0)
            expect(empty.get_by_role('button', name='Ausgabe starten')).to_have_count(0)
            _capture_output(typist, empty, 'empty')
            assert not typist.js_errors, typist.js_errors
            typist.context.close()

            page = mount._login(browser, base, AUTHOR)
            page.evaluate('window.showSaveFilePicker = undefined')
            page.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base)
            output = _open_output(page, did)
            expect(page).to_have_url(re.compile(r'#/diktat/ausgabe$'))
            expect(output.get_by_text('Arbeitskopie', exact=True)).to_be_visible()
            expect(output.get_by_test_id('not-released')).to_be_visible()
            buttons = output.get_by_role('group', name='Zwischenablage')
            assert _copy(page, buttons, 'Als Text kopieren') == {'text/plain': BODY}
            formatted = _copy(page, buttons, 'Mit Formatierung kopieren')
            assert set(formatted) == {'text/plain', 'text/html'}
            assert formatted['text/plain'] == BODY
            assert page.evaluate('''html => {
                const doc = new DOMParser().parseFromString(html, 'text/html');
                return [...doc.querySelectorAll('strong, b')].map(run => run.textContent);
            }''', formatted['text/html']) == [BOLD]
            _capture_output(page, output, 'working')

            revision_id, release_id = _confirm_receipts_and_release(inspector, did)
            page.get_by_test_id('clinic-dictation-back').click()
            output = _open_output(page, did)
            expect(page).to_have_url(re.compile(r'#/diktat/ausgabe$'))
            expect(output.get_by_test_id('revision')).to_contain_text(revision_id)
            _check_downloads(page, output, revision_id, release_id)
            _capture_output(page, output, 'rows')
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def _capture_template_step(page: Page, row: Locator, dest: Path | None, state: str) -> None:
    if dest is None:
        return
    dest.mkdir(parents=True, exist_ok=True)
    viewport = page.viewport_size

    def capture(target, focus, width, height, percent):
        target.set_viewport_size({'width': width, 'height': height})
        anchor = target.locator('#out-alert-' + focus.get_attribute('data-target')) if state == 'fehlende-marke' else focus
        anchor.evaluate("node => node.scrollIntoView({block: 'center', behavior: 'instant'})")
        assert target.evaluate('document.documentElement.scrollWidth === innerWidth')
        assert focus.evaluate('row => row.scrollWidth <= row.clientWidth + 2')
        target.screenshot(path=dest / f'{state}-{width}x{height}-{percent}.png', animations='disabled')

    capture(page, row, 1440, 900, 100)
    page.set_viewport_size(viewport)
    # The app reserves phones for recording. Reflow the rendered output DOM for component-only evidence.
    preview = page.context.new_page()
    try:
        base = page.url.split('#', 1)[0]
        html = _output_dom(page).replace('<head>', f'<head><base href="{base}">', 1)
        preview.set_content(html, wait_until='domcontentloaded')
        focus = preview.locator(f'tr[data-target={row.get_attribute("data-target")}]')
        values = row.locator('select').evaluate_all('nodes => nodes.map(node => node.value)')
        focus.evaluate('''(row, values) => row.querySelectorAll('select').forEach((node, i) => node.value = values[i])''',
                       values, timeout=5000)
        if state == 'auswahl':
            focus.get_by_label('Vorlage', exact=True).press('Tab')
        capture(preview, focus, 390, 844, 100)
        capture(preview, focus, 320, 640, 100)
        # The V8 sheet also uses fixed px sizes. Double computed row fonts so the actual controls grow.
        preview.set_viewport_size({'width': 390, 'height': 844})
        focus.evaluate('''row => {
            const alert = document.getElementById('out-alert-' + row.dataset.target);
            const nodes = [row, ...row.querySelectorAll('*')];
            if (alert) nodes.push(alert);
            const sizes = nodes.map(node => parseFloat(getComputedStyle(node).fontSize));
            nodes.forEach((node, i) => node.style.setProperty('font-size', sizes[i] * 2 + 'px', 'important'));
        }''')
        capture(preview, focus, 390, 844, 200)
    finally:
        preview.close()


@pytest.mark.parametrize('theme', ('light', 'dark'))
def test_released_batch_output_action_has_contrast(output_scene, theme):
    base, did, inspector = output_scene
    with inspector.app_context():
        dic = db.session.get(ClinicDictation, did)
        _release_dictation(dic, current_revision(dic))

    with sync_playwright() as playwright, mount._launch(playwright) as browser:
        page = mount._login(browser, base, AUTHOR)
        page.emulate_media(color_scheme=theme)
        page.evaluate("""theme => {
            document.documentElement.classList.toggle('dark', theme === 'dark');
            document.documentElement.dataset.theme = theme;
        }""", theme)
        output = _open_output(page, did)
        batch = output.get_by_role('button', name='Ausgewählte ausgeben')
        expect(batch).to_be_disabled()
        output.locator('[data-target=txt]').get_by_role('checkbox').check()
        expect(batch).to_be_enabled()
        styles = output.evaluate("""root => {
            const probe = root.appendChild(document.createElement('span'));
            probe.style.backgroundColor = 'var(--brand-accent)';
            const accent = getComputedStyle(probe).backgroundColor;
            probe.remove();
            const buttons = [...root.querySelectorAll('button, a.button')];
            return buttons.filter(button => button.getClientRects().length && !button.disabled)
                .map(button => {
                    const style = getComputedStyle(button);
                    return {text: button.textContent.trim(), fg: style.color, bg: style.backgroundColor, accent};
                });
        }""")
        batch_style = next(style for style in styles if style['text'] == 'Ausgewählte ausgeben')

        def luminance(rgb):
            channels = [int(value) / 255 for value in re.findall(r'\d+', rgb)[:3]]
            linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in channels]
            return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

        dark, light = sorted(luminance(batch_style[key]) for key in ('fg', 'bg'))
        ratio = (light + 0.05) / (dark + 0.05)
        print(f'{theme}: {batch_style["fg"]} on {batch_style["bg"]}, contrast {ratio:.2f}:1')
        assert ratio >= 4.5, batch_style
        assert [style['text'] for style in styles if style['bg'] == style['accent']] == ['Ausgewählte ausgeben']


def test_p16_template_mode_prepares_distinct_downloads_and_explains_missing_mark(output_scene):
    base, did, inspector = output_scene
    artifacts = Path(path) if (path := os.environ.get('WG_EXPORT_ARTIFACTS_DIR')) else None
    templates = {}
    with inspector.app_context():
        dic = db.session.get(ClinicDictation, did)
        revision_id, release_id = _release_dictation(dic, current_revision(dic))
        for fmt, name, mark_in_file in (('docx', 'Word-Brief', MARK), ('odt', 'Writer-Brief', MARK),
                                        ('odt', 'Ohne Textstelle', 'Keine Marke')):
            content, mime = _office_template(fmt, 'Einleitung', mark_in_file, 'Schluss')
            template = presets.save_template(name=name, content_bytes=content, mime_type=mime, scope='user',
                                             scope_id=dic.author_user_id, insertion_mark=MARK, session=db.session)
            templates[name] = template.id
        db.session.commit()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE') or None,
                                             args=['--no-sandbox'])
        try:
            page = mount._login(browser, base, AUTHOR)
            page.evaluate('window.showSaveFilePicker = undefined')
            output = _open_output(page, did)
            downloads = []
            page.on('download', lambda download: downloads.append(download))
            files = output.get_by_role('region', name='Ausgabeziele')
            for fmt, name in (('docx', 'Word-Brief'), ('odt', 'Writer-Brief')):
                row = output.locator(f'[data-target={fmt}]')
                template = row.get_by_label('Vorlage', exact=True)
                mode = row.get_by_label('Ausgabemodus')
                prepare = row.get_by_role('button', name='Datei vorbereiten')
                download_link = row.get_by_role('link', name='Herunterladen', exact=True)
                expect(mode).to_have_count(0)
                expect(template).to_be_enabled()
                template.select_option(templates[name])
                expect(row.get_by_test_id(f'template-mark-{fmt}')).to_contain_text(MARK)
                template.focus()
                page.keyboard.press('Tab')
                expect(mode).to_be_focused()
                assert mode.evaluate("node => getComputedStyle(node).outlineStyle !== 'none'")
                expect(mode.locator('option')).to_have_text(['Mit Formatierung', 'Nur Text'])

                for value in ('formatted', 'plain'):
                    mode.select_option(value)
                    expect(mode).to_have_accessible_description(re.compile('Übernimmt' if value == 'formatted' else 'ohne seine Formatierung'))
                    expect(files.locator('.primary')).to_have_count(1)
                    expect(prepare).to_have_class(re.compile(r'\bprimary\b'))
                    assert prepare.bounding_box()['height'] >= 48
                    expect(download_link).to_have_count(0)
                    if fmt == 'docx' and value == 'formatted':
                        _capture_template_step(page, row, artifacts, 'auswahl')
                    before = len(downloads)
                    with page.expect_response(lambda r: r.url.endswith('/exports') and r.request.method == 'POST') as exported:
                        prepare.click()
                    assert exported.value.status == 201, exported.value.text()
                    assert exported.value.request.post_data_json == {
                        'format': fmt, 'revision_id': revision_id, 'template_id': templates[name], 'text_mode': value,
                    }
                    assert exported.value.json()['release_id'] == release_id
                    expect(row.get_by_role('status')).to_have_text('Datei vorbereitet')
                    expect(prepare).to_have_count(0)
                    expect(download_link).to_have_class(re.compile(r'\bprimary\b'))
                    assert download_link.bounding_box()['height'] >= 48
                    if fmt == 'odt' and value == 'formatted':
                        _capture_template_step(page, row, artifacts, 'bereit')
                    assert len(downloads) == before
                    with page.expect_download() as downloaded:
                        download_link.click()
                    download = downloaded.value
                    assert download.suggested_filename.endswith(f'.{fmt}')
                    rendered = _office_runs(fmt, download.path().read_bytes())
                    inserted = (('Korrigierter ', *PLAIN), (BOLD, True, False, False), ('.', *PLAIN))
                    assert rendered == [(('Einleitung', *PLAIN),), inserted if value == 'formatted' else ((BODY, *PLAIN),),
                                        (('Schluss', *PLAIN),)]
                    if artifacts:
                        download.save_as(artifacts / 'documents' / f'{fmt}-{value}.{fmt}')
                template.select_option('')

            row = output.locator('tr[data-target=odt]')
            row.get_by_label('Vorlage', exact=True).select_option(templates['Ohne Textstelle'])
            row.get_by_label('Ausgabemodus').select_option('formatted')
            with page.expect_response(lambda r: r.url.endswith('/exports') and r.request.method == 'POST') as rejected:
                row.get_by_role('button', name='Datei vorbereiten').click()
            assert rejected.value.status == 422, rejected.value.text()
            assert rejected.value.json()['code'] == 'TEMPLATE_MARK_ERROR'
            alert = output.get_by_role('alert').and_(output.locator('#out-alert-odt'))
            expect(alert).to_contain_text('eine andere Vorlage oder «Ohne Vorlage» wählen')
            expect(row.get_by_role('button', name='Datei vorbereiten')).to_have_accessible_description(
                re.compile('eine andere Vorlage oder «Ohne Vorlage» wählen'))
            expect(row.get_by_role('link', name='Herunterladen', exact=True)).to_have_count(0)
            expect(row.get_by_test_id('template-mark-odt')).to_have_count(0)
            expect(row.get_by_role('button', name='Datei vorbereiten')).to_be_enabled()
            _capture_template_step(page, row, artifacts, 'fehlende-marke')
            page.set_viewport_size({'width': 390, 'height': 844})
            expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
            expect(output).to_have_count(0)
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()
