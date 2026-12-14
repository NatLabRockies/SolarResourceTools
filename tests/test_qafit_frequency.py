"""Check frequency selections with mixed months and inactive points."""

import ast
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest


@pytest.mark.filterwarnings('error::UserWarning')
@pytest.mark.parametrize('plane', [1, 2, 3])
def test_frequency_views_use_aligned_masks(plane):
    source = Path(__file__).resolve().parents[1] / 'SERI-QC_with_QAFIT' / 'qafit_script.py'
    tree = ast.parse(source.read_text())
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ('freqPlot', 'freqZoomed')]
    frames = [
        pd.DataFrame({
            'month': ['FEB', 'JAN', 'JAN', 'JAN'],
            'NAM': [am] * 4, 'residual': [0.1, 0.1, am / 100, -am / 100],
            'activeKtKn': [1, 0, 1, 1],
            'activeKtKd': [1, 0, 1, 1],
            'activeKnKd': [1, 0, 1, 1],
            'lowExclude': [0, 0, 0, 1],
            'medExclude': [0, 0, 0, 0], 'highExclude': [0, 0, 0, 0],
        }, index=[10, 20, 30, 40])
        for am in (1, 2, 3)
    ]
    namespace = {
        'pd': pd, 'pdLow': frames[0], 'pdMed': frames[1], 'pdHigh': frames[2],
        'data': {'plane': plane}, 'monVar': Mock(get=Mock(return_value='January')),
        'matplotlib': Mock(), 'style': Mock(), 'Figure': Mock(),
        'FigureCanvasTkAgg': Mock(), 'histoCanvas': Mock(), 'plt': Mock(),
        'resource_path': lambda path: path,
        'setWindowIcon': Mock(),
        'close_other_plots': Mock(),
    }
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), 'exec'), namespace)
    namespace['freqPlot']()
    axis = namespace['Figure'].return_value.add_subplot.return_value
    assert axis.hist.call_args.args[0] == [1, 2, 3]
    namespace['freqZoomed'](Mock(dblclick=True))
    histograms = namespace['plt'].hist.call_args_list
    assert histograms[0].args[0] == [1, -1, 2, -2, 3, -3]
    for call, count in zip(histograms[1:], (20, 30, 40)):
        assert call.args[0] == [0] * count
