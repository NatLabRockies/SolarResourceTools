"""Test K-space conversion without starting the QAFIT GUI."""

import ast
from pathlib import Path

import pandas as pd
import pytest


@pytest.mark.filterwarnings('error::DeprecationWarning')
@pytest.mark.parametrize('mixed', [False, True])
def test_integer_conversion_preserves_values_and_sentinels(mixed):
    source = Path(__file__).resolve().parents[1] / 'SERI-QC_with_QAFIT' / 'qafit_script.py'
    tree = ast.parse(source.read_text())
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'getKspace')
    namespace = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), namespace)
    rows = [
        ['2020-01-01', '12:00', 609, 409, 209, 1000, 1000],
        ['2020-01-01', '12:01', -19, -19, -19, 1000, 1000],
    ]
    expected = [[61, 21, 41, 62, 40], [0, -2, 0, 0, 0]]
    if mixed:
        rows.extend([
            ['2020-01-01', '00:00', 609, 409, 209, 0, 1000],
            ['2020-01-01', '12:02', 609, 9900, 209, 1000, 1000],
            ['2020-01-01', '12:03', 609, 409, 9900, 1000, 1000],
        ])
        expected.extend([
            [-999, -999, -999, -999, -999],
            [61, 21, 0, 9900, 40],
            [61, -999, 41, 9900, 9900],
        ])
    frame = pd.DataFrame(rows, columns=['date', 'time', 'global', 'direct', 'diffuse', 'ETR', 'ETRN'])
    frame['solzen'] = 45.0
    namespace['getKspace'](frame)
    assert frame[['KT', 'KD', 'KN', 'KT1', 'KN1']].values.tolist() == expected
    assert frame.loc[0, 'XN'] == 0.409
