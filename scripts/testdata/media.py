"""Offline writers and independent readers for the synthetic test corpus."""

import html
import json
import re
import subprocess
import tempfile
import textwrap
import wave
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import yaml
import numpy as np
from openpyxl import Workbook, load_workbook
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WARNING = 'TESTDATEN – KEINE ECHTEN PATIENTENDATEN'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
WORDS = ('null', 'eins', 'zwei', 'drei', 'vier', 'fünf', 'sechs', 'sieben', 'acht', 'neun')
FIELDS = ('fall_id', 'autor', 'zugriff', 'typ')


def run(*args, text=None):
    return subprocess.run(args, input=text, text=True, check=True, capture_output=True, timeout=180).stdout


def body(case):
    return [WARNING, f"Fall-ID: {case['fall_id']}", f"Person: {case['person']}",
            f"Datum: {case['datum']}", f"Autor: {case['autor']}", f"Bereich: {case['zugriff']}",
            f"Dokument: {case['typ']}", f"Thema: {case['thema']}", case['notiz']]


def card(lines, path):
    image = Image.new('RGB', (1280, 720), 'white')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, 31)
    y = 36
    for line in lines:
        for part in textwrap.wrap(line, 64):
            draw.text((40, y), part, fill='black', font=font)
            y += 48
    image.save(path)


def raster_pages(pdf, prefix):
    run('pdftoppm', '-r', '150', '-png', str(pdf), str(prefix))
    return sorted(prefix.parent.glob(prefix.name + '-*.png'),
                  key=lambda path: int(path.stem.rsplit('-', 1)[1]))


def render_case(case, folder, tmp, voice):
    lines = body(case)
    fid = case['fall_id']
    with tempfile.TemporaryDirectory(dir=tmp) as scratch:
        work = Path(scratch)
        source = work / 'bericht.html'
        rows = []
        for line in lines[1:6]:
            field, value = line.split(': ', 1)
            rows.append(f'<tr><td>{html.escape(field)}:</td><td>{html.escape(value)}</td></tr>')
        source.write_text('<html><head><meta charset="UTF-8"></head><body>' +
                          f'<h1>{html.escape(lines[6])}</h1><p>{WARNING}</p>' +
                          '<table border="1" cellpadding="5">' + ''.join(rows) + '</table>' +
                          f'<h2>{html.escape(lines[7])}</h2><p>{html.escape(lines[-1])}</p>' +
                          '</body></html>', encoding='utf-8')
        lo = ['libreoffice', '-env:UserInstallation=' + (work / 'profile').as_uri(), '--headless', '--convert-to']
        run(*lo, 'docx:Office Open XML Text', '--outdir', str(folder), str(source))
        run(*lo, 'pdf:writer_pdf_Export', '--outdir', str(folder), str(folder / 'bericht.docx'))
        pages = []
        try:
            for page in raster_pages(folder / 'bericht.pdf', work / 'source'):
                with Image.open(page) as image:
                    pages.append(image.convert('RGB'))
            pages[0].save(folder / 'scan.pdf', 'PDF', save_all=True, append_images=pages[1:],
                          resolution=150.0, quality=95)
        finally:
            for page in pages:
                page.close()

    book = Workbook()
    sheet = book.active
    sheet.title = 'Testfall'
    sheet.append([WARNING])
    for key, value in case.items():
        sheet.append([key, value])
    sheet.column_dimensions['A'].width = 44
    sheet.column_dimensions['B'].width = 68
    notes = book.create_sheet('Verlauf')
    notes.append([WARNING])
    notes.append(['Fall-ID', 'Datum', 'Thema', 'Notiz'])
    notes.append([fid, case['datum'], case['thema'], case['notiz']])
    for column, width in zip('ABCD', (44, 16, 32, 72)):
        notes.column_dimensions[column].width = width
    book.save(folder / 'tabelle.xlsx')
    card(lines, folder / 'bild.png')
    card([WARNING, 'Zusammenfassung', *lines[1:4], lines[-1]], folder / 'schlussbild.png')

    meta = yaml.safe_dump({k: case[k] for k in FIELDS}, allow_unicode=True, sort_keys=False)
    (folder / 'notiz.md').write_text('---\n' + meta + '---\n\n' + '\n\n'.join(lines) + '\n', encoding='utf-8')
    digits = '. '.join('Ziffer ' + WORDS[int(char)] for char in fid)
    spoken = (f"Testdaten. Keine echten Patientendaten. Fallnummer: {digits}. "
              f"Das Thema lautet: {case['thema']}. {case['person']}. {case['notiz']}")
    (folder / 'transkript.txt').write_text('\n'.join(lines) + '\n\nWortlaut:\n' + spoken + '\n', encoding='utf-8')
    run('piper', '-m', str(voice), '--noise-scale', '0', '--noise-w-scale', '0',
        '-f', str(folder / 'diktat.wav'), text=spoken)
    with wave.open(str(folder / 'diktat.wav')) as wav:
        half = wav.getnframes() / wav.getframerate() / 2
    run('ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
        '-loop', '1', '-framerate', '5', '-t', str(half), '-i', str(folder / 'bild.png'),
        '-loop', '1', '-framerate', '5', '-t', str(half + 0.4), '-i', str(folder / 'schlussbild.png'),
        '-i', str(folder / 'diktat.wav'), '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0[v]',
        '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-threads', '2', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-shortest', '-movflags', '+faststart', str(folder / 'film.mp4'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contains_id(text, fid):
    return re.search(r'(?<![A-Za-z0-9])' + re.escape(fid) + r'(?![A-Za-z0-9])', text) is not None


def verify_case(case, folder, tmp, model):
    fid = case['fall_id']
    lines = body(case)
    with zipfile.ZipFile(folder / 'bericht.docx') as archive:
        document = ElementTree.fromstring(archive.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    paragraphs = document.findall('w:body/w:p', ns)
    def word_text(element):
        return ''.join(n.text or '' for n in element.findall('.//w:t', ns))
    for level, expected in ((1, lines[6]), (2, lines[7])):
        require(any(word_text(p) == expected and p.find(
            f'w:pPr/w:pStyle[@w:val="Heading{level}"]', ns) is not None for p in paragraphs),
            f'{fid}: DOCX-Überschrift {level}')
    require({WARNING, lines[-1]} <= {word_text(p) for p in paragraphs}, f'{fid}: DOCX-Absätze')
    table_lines = [' '.join(word_text(cell) for cell in row.findall('w:tc', ns))
                   for row in document.findall('w:body/w:tbl/w:tr', ns)]
    require(table_lines == lines[1:6], f'{fid}: DOCX-Tabelle')
    book = load_workbook(folder / 'tabelle.xlsx', read_only=True)
    try:
        require(book.sheetnames == ['Testfall', 'Verlauf'], f'{fid}: XLSX-Blätter')
        rows = list(book['Testfall'].values)
        require(rows[0][0] == WARNING and dict(rows[1:]) == case, f'{fid}: XLSX-Inhalt')
        notes = list(book['Verlauf'].values)
        require(notes == [(WARNING, None, None, None), ('Fall-ID', 'Datum', 'Thema', 'Notiz'),
                          (fid, case['datum'], case['thema'], case['notiz'])], f'{fid}: XLSX-Verlauf')
    finally:
        book.close()
    plain = run('pdftotext', '-layout', str(folder / 'bericht.pdf'), '-')
    normalized = ' '.join(plain.split())
    require(all(' '.join(line.split()) in normalized for line in lines), f'{fid}: PDF-Inhalt')
    require(not run('pdftotext', str(folder / 'scan.pdf'), '-').strip(), f'{fid}: Scan enthält Textschicht')
    with tempfile.TemporaryDirectory(dir=tmp) as scratch:
        sources = raster_pages(folder / 'bericht.pdf', Path(scratch) / 'text')
        scans = raster_pages(folder / 'scan.pdf', Path(scratch) / 'scan')
        require(len(scans) == len(sources) > 0, f'{fid}: Scan-Seitenzahl')
        for source, scan in zip(sources, scans):
            with Image.open(source) as text_image, Image.open(scan) as scan_image:
                require(all(abs(a - b) <= 1 for a, b in zip(text_image.size, scan_image.size)),
                        f'{fid}: Scan-Seitengrösse')
                def ink(image):
                    return 255 - np.asarray(image.convert('L').filter(ImageFilter.GaussianBlur(1.4)), dtype=float)
                reference = ink(text_image)
                delta = np.abs(reference - ink(scan_image.resize(text_image.size))).sum()
                require(delta <= 0.2 * max(reference.sum(), 1), f'{fid}: Scan stimmt nicht mit Berichtsseite überein')
        video = folder / 'film.mp4'
        streams = json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(video)))['streams']
        require({s['codec_name'] for s in streams} == {'h264', 'aac'}, f'{fid}: MP4-Streams')
        for index, seek in enumerate(('0.2', str(float(streams[0]['duration']) * 0.8))):
            frame = Path(scratch) / f'frame{index}.png'
            run('ffmpeg', '-nostdin', '-loglevel', 'error', '-ss', seek, '-i', str(video),
                '-frames:v', '1', '-threads', '1', str(frame))
            result = run('tesseract', str(frame), 'stdout', '-l', 'deu', '--psm', '6')
            require(contains_id(result, fid) and ('Zusammenfassung' in result) == bool(index), f'{fid}: MP4-Bild {index}')
        for image in (scans[0], folder / 'bild.png', folder / 'schlussbild.png'):
            result = run('tesseract', str(image), 'stdout', '-l', 'deu', '--psm', '6')
            require(contains_id(result, fid), f'{fid}: OCR in {image.name}')
    front, markdown = (folder / 'notiz.md').read_text().split('---\n')[1:]
    require(yaml.safe_load(front) == {k: case[k] for k in FIELDS} and all(line in markdown for line in lines), f'{fid}: Markdown')
    transcript = (folder / 'transkript.txt').read_text()
    require(all(line in transcript for line in lines), f'{fid}: Referenztext')
    with wave.open(str(folder / 'diktat.wav')) as wav:
        require(wav.getnchannels() == 1 and wav.getsampwidth() == 2, f'{fid}: Audioformat')
        duration = wav.getnframes() / wav.getframerate()
        sample_rate = wav.getframerate()
        original = np.frombuffer(wav.readframes(wav.getnframes()), dtype='<i2')
    require(duration > 1 and abs(float(streams[0]['duration']) - duration) < 1, f'{fid}: Spieldauer')
    decoded = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(video),
                                       '-map', '0:a:0', '-f', 's16le', '-ac', '1', '-ar', str(sample_rate), '-'],
                                      timeout=60)
    soundtrack = np.frombuffer(decoded, dtype='<i2')
    frames = min(len(original), len(soundtrack))
    require(abs(len(original) - len(soundtrack)) <= sample_rate and frames > 0 and
            np.corrcoef(original[:frames], soundtrack[:frames])[0, 1] > 0.95, f'{fid}: MP4-Tonspur')
    segments, _ = model.transcribe(str(folder / 'diktat.wav'), language='de', beam_size=3, temperature=0)
    received = ' '.join(seg.text.strip() for seg in segments)
    # The opening phrase contains the ID only. Preserve every recognized digit including zeroes.
    opening = received.lower().split('das thema', 1)[0]
    digits = re.findall(r'[0-9]+|\b(?:' + '|'.join(WORDS) + r')\b', opening)
    recognized_id = ''.join(str(WORDS.index(d)) if d in WORDS else d for d in digits)
    require(recognized_id == fid, f'{fid}: Gesprochene Fallnummer falsch: {received}')
    required_words = re.findall(r'\w+', case['thema'].lower())
    anchors = [w for w in required_words if len(w) >= 4]
    require(all(w in received.lower() for w in anchors), f'{fid}: ASR-Thema fehlt: {received}')
    return {'fall_id': fid, 'verified': True, 'audio_seconds': round(duration, 2),
            'asr_model': 'faster-whisper-small', 'asr_text': received, 'asr_fall_id': recognized_id,
            'asr_checked_words': anchors,
            'checks': ['docx-text', 'docx-headings-table', 'xlsx-string-id', 'xlsx-multiple-sheets',
                       'pdf-text', 'image-only-pdf-ocr', 'scan-matches-report-pages', 'md-frontmatter',
                       'png-ocr', 'mp4-two-frames-ocr', 'mp4-audio-video', 'wav-pcm', 'offline-asr-theme']}
