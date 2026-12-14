"""Test the QAFIT ingest sequence with controlled calculated SZA values."""

import ast
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest


@pytest.mark.parametrize('all_invalid', [False, True])
def test_ingest_applies_sza_gate_before_airmass(all_invalid):
    source = Path(__file__).resolve().parents[1] / 'SERI-QC_with_QAFIT' / 'qafit_script.py'
    tree = ast.parse(source.read_text())
    hit_open = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'hitOpen')
    ingest = next(node for node in hit_open.body
                  if isinstance(node, ast.FunctionDef) and node.name == 'okOS')
    processing = next(node for node in ingest.body
                      if isinstance(node, ast.Try)
                      and any(isinstance(child, ast.Expr) and isinstance(child.value, ast.Call)
                              and isinstance(child.value.func, ast.Attribute)
                              and child.value.func.attr == 'calculateZenith' for child in node.body))
    start = next(i for i, node in enumerate(processing.body)
                 if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                 and isinstance(node.value.func, ast.Attribute)
                 and node.value.func.attr == 'calculateZenith')
    stop = next(i for i, node in enumerate(processing.body)
                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr == 'calculateAirmass')
    get_kspace = next(node for node in tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == 'getKspace')
    functions = {}
    exec(compile(ast.Module(body=[get_kspace], type_ignores=[]), str(source), 'exec'), functions)

    angles = [0, 45, np.nextafter(80.0, -np.inf), 80, 80.01, 90, np.nan, 0]
    frame = pd.DataFrame({
        'date': ['2020-01-01'] * len(angles),
        'time': ['12:00'] * len(angles),
        'global': [600] * len(angles),
        'direct': [400] * len(angles),
        'diffuse': [200] * len(angles),
        'ETR': [1000] * (len(angles) - 1) + [0],
        'ETRN': [1000] * len(angles),
        'test_sza': [80] * len(angles) if all_invalid else angles,
    })
    expected_flags = [0] * len(angles) if all_invalid else [1, 1, 1, 0, 0, 0, 1, 0]
    solar = Mock()
    solar.calculateZenith.side_effect = lambda df, *args: df.__setitem__('solzen', df['test_sza'])
    seen = []

    def calculate_kspace(df):
        functions['getKspace'](df)
        seen.append(df['goAhead'].tolist())

    namespace = {
        'ip': frame, 'script': solar, 'getKspace': calculate_kspace,
        'repFreq': 1, 'measFreq': 1, 'avg': 'No',
        'data': {'latitude': 39.74, 'longitude': -105.18, 'elevation': 1827},
        'pressure': 820, 'temperature': 12, 'mainFrame': Mock(),
    }
    exec(compile(ast.Module(body=processing.body[start:stop + 1], type_ignores=[]),
                 str(source), 'exec'), namespace)

    assert seen == [expected_flags]
    assert namespace['ip'] is frame
    assert frame['KN'].tolist() == [40 if flag else -999 for flag in expected_flags]
    solar.calculateAirmass.assert_called_once()
    assert solar.calculateAirmass.call_args.args[0] is namespace['ip']
    assert len(frame) == len(angles)
