"""Verify curve-position shifts in QAFIT without starting its Tk GUI."""

import ast
from pathlib import Path
from unittest.mock import Mock
import sys

import numpy as np
import pandas as pd
import pytest

APP = Path(__file__).resolve().parents[1] / 'SERI-QC_with_QAFIT'
sys.path.insert(0, str(APP))
import curveArea
import utills


@pytest.fixture
def source_tree():
    return ast.parse((APP / 'qafit_script.py').read_text())


@pytest.mark.parametrize('position', [1, 12, 20, 30])
def test_every_curve_shift_uses_one_based_position(source_tree, position):
    expressions = [
        node for node in ast.walk(source_tree)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
        and any(isinstance(child, ast.Constant) and child.value == 2.5
                for child in ast.iter_child_nodes(node))
    ]
    assert len(expressions) == 16
    namespace = {
        'position': position, 'positionL': position, 'positionR': position,
        'posL': position, 'posR': position,
        'pos_left': position, 'pos_right': position,
        'amass': 'low',
        'data': {'lowAM': {'posLeft': position, 'posRight': position}},
    }
    for expression in expressions:
        shift = eval(compile(ast.Expression(body=expression), '<curve-shift>', 'eval'), namespace)
        assert shift == (position - 1) * 2.5, f'Incorrect shift on line {expression.lineno}'


@pytest.mark.parametrize('position', [1, 12, 20, 30])
def test_generated_left_and_right_boundaries_match_labeled_position(source_tree, position):
    function = next(node for node in source_tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'getBoundaries')
    frame = pd.DataFrame({
        'KT': [60, 70], 'KN': [20, 40], 'activeKtKn': [1, 1],
        'lowExclude': [0, 0], 'medExclude': [0, 0], 'highExclude': [0, 0],
    })
    namespace = {
        'pd': pd, 'np': np, 'ut': utills, 'cAr': curveArea,
        'pdLow': frame, 'pdMed': frame.copy(), 'pdHigh': frame.copy(),
        'lowCanvas': Mock(), 'medCanvas': Mock(), 'highCanvas': Mock(),
        'plotGraph': Mock(),
        'data': {'plane': 1, 'month': 'January'},
        'boundary': pd.DataFrame({
            'month': ['JAN'],
            **{f'{am}_{field}': [value] for am in ('LA', 'MA', 'HA')
               for field, value in (
                   ('Left_S', 1), ('Right_S', 1), ('Left_P', position), ('Right_P', position),
               )},
        }),
    }
    for am in ('low', 'med', 'high'):
        namespace['data'][am + 'AM'] = {
            'ktMax': 130, 'knMax': 60, 'shapeLeft_original': None,
        }
    counter = next(node for node in source_tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == 'count_boundary_outliers')
    exec(compile(ast.Module(body=[counter, function], type_ignores=[]), '<boundaries>', 'exec'), namespace)
    namespace['getBoundaries']()
    for am in ('low', 'med', 'high'):
        result = namespace['data'][am + 'AM']
        assert result['posLeft'] == position
        assert result['posRight'] == position
        shift = (position - 1) * 2.5
        left = np.maximum(utills.curveLeft[0][:60] + shift, 0)
        np.testing.assert_allclose(result['lBound'][1:61], left)
        right = utills.curveRight[0][:60] + shift
        right = right[right <= 130]
        np.testing.assert_allclose(result['rBound'][1:1 + len(right)], right)


@pytest.mark.parametrize('side,count', [('left', 8), ('right', 7)])
def test_area_tables_include_all_curves_and_positions(side, count):
    table = curveArea.getArea(side)
    assert table.shape == (100, 1 + count * 30)
    assert table.columns.tolist() == ['y'] + [
        f'{curve}-{position}' for curve in range(1, count + 1) for position in range(1, 31)
    ]


def test_fitting_area_lookups_use_correct_named_columns(source_tree):
    lookups = [
        node for node in ast.walk(source_tree)
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
        and isinstance(node.value.value, ast.Name)
        and node.value.value.id in ('areaLeft', 'areaRight')
    ]
    assert len(lookups) == 4
    for lookup in lookups:
        side = 'left' if lookup.value.value.id == 'areaLeft' else 'right'
        count = 8 if side == 'left' else 7
        table = curveArea.getArea(side)
        code = compile(ast.Expression(body=lookup), '<area-lookup>', 'eval')
        for curve in range(count):
            for position in range(1, 31):
                result = eval(code, {
                    'areaLeft': table, 'areaRight': table, 'knMax': 60,
                    'curve': curve, 'position': position,
                })
                assert result == table.loc[59, f'{curve + 1}-{position}']
