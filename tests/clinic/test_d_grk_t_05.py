"""GRK-T-05: unknown costs block a total and synthetic totals are labelled."""

import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / 'clinic-spec/supplements/grok-review/planning/tco-inputs.json'
SCRIPT = ROOT / 'scripts/clinic_tco_report.py'


def synthetic_input():
    data = json.loads(TEMPLATE.read_text(encoding='utf-8'))
    data['synthetic'] = True
    for scenario in data['scenarios']:
        for group in ('one_time_chf', 'monthly_chf', 'annual_additional_chf'):
            scenario[group] = dict.fromkeys(scenario[group], 0)
        scenario['one_time_chf'].update(introduction=100.10, migration_exit=20.20)
        scenario['monthly_chf']['licenses'] = 10.05
        scenario['annual_additional_chf']['supplier_support'] = 12.30
        scenario['labor_input'].update(hours=2.5, approved_rate_chf=4.10)
    second = data['scenarios'][1]
    second['monthly_chf']['licenses'] = 10.06
    second['one_time_chf']['development_and_tests'] = 10.25
    second['labor_input']['included_in_cost_items'] = ['one_time_chf.development_and_tests']
    return data


def run_report(tmp_path, payload):
    source = tmp_path / 'tco-inputs.json'
    source.write_text(payload, encoding='utf-8')
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(source)],
        capture_output=True, text=True, encoding='utf-8', timeout=10,
    )


def test_missing_required_cost_prevents_total(tmp_path):
    data = synthetic_input()
    scenario = data['scenarios'][0]
    scenario['one_time_chf']['hardware'] = None
    del scenario['one_time_chf']['training']
    scenario['total_chf'] = 999  # A stale input total must not appear in the report.

    result = run_report(tmp_path, json.dumps(data))

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'unvollständig'
    first, second = report['scenarios']
    assert first == {
        'id': 'current_workflow',
        'total_chf': None,
        'missing_positions': ['one_time_chf.hardware', 'one_time_chf.training'],
    }
    assert second['total_chf'] == '529.61'


def test_synthetic_total_is_correct_and_clearly_labelled(tmp_path):
    result = run_report(tmp_path, json.dumps(synthetic_input()))

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'vollständig'
    assert report['synthetic'] is True
    assert 'Synthetische Testkosten' in report['notice']
    assert [(item['id'], item['total_chf']) for item in report['scenarios']] == [
        ('current_workflow', '529.25'),
        ('speakr_fork_v3', '529.61'),
    ]


@pytest.mark.parametrize('invalid_cost', ['"hardware": false', '"hardware": null, "hardware": 0'])
def test_invalid_amount_produces_no_report(tmp_path, invalid_cost):
    payload = json.dumps(synthetic_input()).replace('"hardware": 0', invalid_cost, 1)

    result = run_report(tmp_path, payload)

    assert result.returncode == 2
    assert not result.stdout
    assert 'hardware' in result.stderr
