from pathlib import Path
import runpy

import pytest


GENERATOR = Path(__file__).resolve().parents[2] / 'scripts/generate_testdata.py'
generator = runpy.run_path(str(GENERATOR))
validate_cases = generator['validate_cases']


def example(fid):
    return dict(fall_id=fid, autor='sozialarbeit', zugriff='Klinik', typ='Verlaufsbericht',
                person='Testperson', datum='2026-01-12', thema='Test', notiz='Synthetischer Fall.')


def test_fixture_ids_remain_distinct_strings():
    assert [c['fall_id'] for c in validate_cases([example('00142'), example('142')])] == ['00142', '142']


@pytest.mark.parametrize('bad', [142, '../142', '/tmp/142', '', 'eins/zwei'])
def test_invalid_fixture_id_cannot_become_a_target_path(bad):
    with pytest.raises(ValueError):
        validate_cases([example(bad)])


def test_duplicate_cases_and_unknown_personas_fail_before_writing():
    with pytest.raises(ValueError):
        validate_cases([example('142'), example('142')])
    with pytest.raises(ValueError):
        validate_cases([{**example('142'), 'autor': 'keine-persona'}])


def test_manifest_joins_cases_and_personas_and_references_media_in_order(tmp_path):
    matrix = {'personas': {'sozialarbeit': 'p-sozialarbeit'},
              'groups': {'OC-Klinik': ['p-sozialarbeit'], 'OC-Ambulanz': []}}
    case = example('00142')
    records = {}
    for name in ('diktat.wav', 'film.mp4', 'bericht.pdf', 'scan.pdf'):
        path = tmp_path / name
        path.write_bytes(b'Synthetische Testdatei')
        records[name] = generator['file_record'](case, path, matrix)
    video = records['film.mp4']
    assert video['format'] == 'MP4'
    assert video['expected_content']['notiz'] == case['notiz']
    assert video['expected_destination'] == 'Klinik/Faelle/00142'
    assert (video['persona_id'], video['ad_account']) == ('sozialarbeit', 'p-sozialarbeit')
    assert video['direct_ad_groups'] == ['OC-Klinik']
    assert video['png_frames'] == ['00142/bild.png', '00142/schlussbild.png']
    assert video['audio_path'] == '00142/diktat.wav'
    assert records['diktat.wav']['transcript_path'] == '00142/transkript.txt'
    assert records['bericht.pdf']['pdf_kind'] == 'text'
    assert records['scan.pdf']['pdf_kind'] == 'image_only'
