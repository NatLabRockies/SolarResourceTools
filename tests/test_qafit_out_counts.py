"""Tests for QAFIT boundary count classification."""

import ast
from pathlib import Path
import sys

import numpy as np
import pandas as pd


APP = Path(__file__).resolve().parents[1] / "SERI-QC_with_QAFIT"
sys.path.insert(0, str(APP))
import utills


def load_counter(settings):
    source = APP / "qafit_script.py"
    tree = ast.parse(source.read_text())
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == "count_boundary_outliers")
    namespace = {"np": np, "ut": utills, "data": {"highAM": settings}}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), namespace)
    return namespace["count_boundary_outliers"]


def test_counts_use_c_boundaries_max_precedence_and_active_pixels():
    counter = load_counter({"shapeLeft": 1, "posLeft": 1, "shapeRight": 1, "posRight": 1})
    frame = pd.DataFrame({
        "KT": [12, 13, 14, 20, 21, 91, 30, 19, 29, 130, 101, 12, 12, 3],
        "KN1": [3, 3, 3, 3, 3, 3, 11, 10, 10, 3, 100, 3, 3, 3],
        "KN": [98] * 14,
        "activeKtKd": [1] * 11 + [0, 1, 1],
        "highExclude": [0] * 12 + [1, 0],
    })
    assert counter(frame, "high", "activeKtKd", "KT", "KN1", 10, 90) == (2, 1, 4)


def test_max_checks_include_active_edge_and_excluded_pixels():
    counter = load_counter({"shapeLeft": 1, "posLeft": 1, "shapeRight": 1, "posRight": 1})
    frame = pd.DataFrame({
        "KT": [130, 101, 90, 91, 130, 90, 1, 91],
        "KN": [30, 100, 100, 0, 30, 3, 0, 3],
        "activeKtKn": [1, 1, 1, 1, 0, 1, 1, 1],
        "highExclude": [0, 0, 0, 0, 0, 0, 0, 1],
    })
    assert counter(frame, "high", "activeKtKn", "KT", "KN", 99, 90) == (0, 1, 5)


def test_odd_position_uses_c_shift_truncation():
    counter = load_counter({"shapeLeft": 1, "posLeft": 2, "shapeRight": 1, "posRight": 2})
    frame = pd.DataFrame({
        "KT": [14, 15, 22, 23],
        "KN": [3, 3, 3, 3],
        "activeKtKn": [1, 1, 1, 1],
        "highExclude": [0, 0, 0, 0],
    })
    assert counter(frame, "high", "activeKtKn", "KT", "KN", 10, 90) == (1, 1, 0)


def test_left_takes_precedence_when_curves_cross():
    counter = load_counter({"shapeLeft": 1, "posLeft": 10, "shapeRight": 1, "posRight": 1})
    frame = pd.DataFrame({
        "KT": [19, 21, 34, 35, 36],
        "KN": [3] * 5,
        "activeKtKn": [1] * 5,
        "highExclude": [0] * 5,
    })
    assert counter(frame, "high", "activeKtKn", "KT", "KN", 10, 90) == (3, 2, 0)
