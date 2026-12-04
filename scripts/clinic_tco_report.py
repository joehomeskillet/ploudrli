#!/usr/bin/env python3
"""Erstellt einen CHF-Kostenbericht aus einer Kopie der JSON-TCO-Vorlage."""

import argparse
import json
from decimal import ROUND_HALF_UP, Decimal, DecimalException
from pathlib import Path


COST_GROUPS = {
    'one_time_chf': (
        'introduction', 'development_and_tests', 'manufacturer_integration',
        'hardware', 'training', 'migration_exit',
    ),
    'monthly_chf': ('licenses', 'operations', 'hosting_storage_backup'),
    'annual_additional_chf': (
        'maintenance_security_model_updates', 'supplier_support', 'device_administration',
    ),
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'JSON-Feld doppelt vorhanden ({key!r}).')
        result[key] = value
    return result


def require_object(value, name):
    if not isinstance(value, dict):
        raise ValueError(f'{name} muss ein JSON-Objekt sein.')
    return value


def read_amount(value, position, missing):
    if value is None:
        missing.append(position)
        return None
    if type(value) is int:
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise ValueError(f'{position} muss null oder eine endliche Zahl ab 0 sein.')
    return value


def scenario_report(scenario, months):
    missing = []
    costs = {}
    cost_positions = set()
    for group, required in COST_GROUPS.items():
        items = require_object(scenario.get(group, {}), group)
        subtotal = Decimal(0)
        for name in dict.fromkeys(required) | items:
            position = f'{group}.{name}'
            cost_positions.add(position)
            value = read_amount(items.get(name), position, missing)
            if value is not None:
                subtotal += value
        costs[group] = subtotal

    labor = require_object(scenario.get('labor_input', {}), 'labor_input')
    hours = read_amount(labor.get('hours'), 'labor_input.hours', missing)
    rate = read_amount(labor.get('approved_rate_chf'), 'labor_input.approved_rate_chf', missing)
    included = labor.get('included_in_cost_items', [])
    if not isinstance(included, list) or any(
        not isinstance(position, str) or position not in cost_positions for position in included
    ):
        raise ValueError('labor_input.included_in_cost_items muss auf Kostenpositionen verweisen.')

    total_chf = None
    if not missing:
        total = costs['one_time_chf'] + costs['monthly_chf'] * months
        if not included:
            total += hours * rate
        total += costs['annual_additional_chf'] * months / 12
        total_chf = str(total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

    return {'id': scenario['id'], 'total_chf': total_chf, 'missing_positions': missing}


def build_report(data):
    data = require_object(data, 'Vorlage')
    months = data.get('comparison_months')
    synthetic = data.get('synthetic', False)
    scenarios = data.get('scenarios')
    if data.get('currency') != 'CHF' or type(months) is not int or months <= 0:
        raise ValueError('Währung muss CHF sein. Vergleichsmonate müssen eine positive Ganzzahl sein.')
    if not isinstance(synthetic, bool):
        raise ValueError('synthetic muss true oder false sein.')
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError('Die Vorlage braucht mindestens ein Szenario.')

    reports = []
    ids = set()
    for scenario in scenarios:
        scenario = require_object(scenario, 'Szenario')
        name = scenario.get('id')
        if not isinstance(name, str) or not name.strip() or name in ids:
            raise ValueError('Jedes Szenario braucht eine eindeutige id.')
        ids.add(name)
        reports.append(scenario_report(scenario, months))

    return {
        'currency': 'CHF',
        'comparison_months': months,
        'status': 'unvollständig' if any(item['missing_positions'] for item in reports) else 'vollständig',
        'synthetic': synthetic,
        'notice': 'Synthetische Testkosten. Keine Budgetfreigabe.' if synthetic else 'Keine Budgetfreigabe.',
        'scenarios': reports,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Pfad zur JSON-Kostenvorlage')
    args = parser.parse_args()
    try:
        with args.source.open(encoding='utf-8') as source:
            data = json.load(source, parse_float=Decimal, object_pairs_hook=unique_object)
        report = build_report(data)
    except (OSError, ValueError, DecimalException) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
