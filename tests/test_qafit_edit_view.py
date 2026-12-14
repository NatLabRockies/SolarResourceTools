"""Configuration plot view preservation without starting Tk."""

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from matplotlib.backend_bases import NavigationToolbar2
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import numpy as np
import pandas as pd


SOURCE = Path(__file__).resolve().parents[1] / "SERI-QC_with_QAFIT" / "qafit_script.py"


def test_configuration_reuses_window_and_preserves_navigation():
    tree = ast.parse(SOURCE.read_text())
    config = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == "graphConfig")
    plot = next(node for node in config.body
                if isinstance(node, ast.FunctionDef) and node.name == "plotForEdit")
    factory = ast.parse("def make_plotter():\n    edit_axes = None\n").body[0]
    factory.body.extend([plot, ast.Return(value=ast.Name(id="plotForEdit", ctx=ast.Load()))])
    module = ast.fix_missing_locations(ast.Module(body=[factory], type_ignores=[]))
    figures = []
    toolbars = []
    pyplot = Mock()

    class Window:
        def __init__(self):
            self.geometry = "600x500+10+20"
            self.visible = False
            self.callbacks = {}

        def wm_geometry(self, geometry=None):
            if geometry is not None:
                self.geometry = geometry
            return self.geometry

        def protocol(self, name, callback):
            self.callbacks[name] = callback

        def withdraw(self):
            self.visible = False

        def deiconify(self):
            self.visible = True

    def figure(**kwargs):
        result = Figure(**kwargs)
        figures.append(result)
        toolbars.append(NavigationToolbar2(FigureCanvasAgg(result)))
        result.canvas.manager = SimpleNamespace(
            window=Window(), set_window_title=Mock(), show=Mock())
        return result

    pyplot.figure.side_effect = figure
    namespace = {
        "np": np, "plt": pyplot, "style": Mock(), "setOutFlag": Mock(),
        "toggle_selector": Mock(), "getCoordinates": Mock(),
        "RectangleSelector": Mock(), "setWindowIcon": Mock(),
        "edit_figure": None, "edit_selector": None,
        "data": {"siteIdentifier": "Test", "lowAM": {
            "xLB": [0, 40], "yLB": [0, 100],
            "xRB": [70, 130], "yRB": [0, 100],
        }, "highAM": {
            "xLB": [0, 35], "yLB": [0, 100],
            "xRB": [75, 130], "yRB": [0, 100],
        }},
    }
    namespace["RectangleSelector"].side_effect = lambda *args, **kwargs: Mock()
    exec(compile(module, str(SOURCE), "exec"), namespace)
    redraw = namespace["make_plotter"]()
    frame = pd.DataFrame({"KT": [50], "KN": [30], "active": [1], "densBin": [1]})
    args = ("low", frame, "active", "KT", "KN", "Global, Direct")

    redraw(*args)
    axes = figures[-1].axes[0]
    window = figures[-1].canvas.manager.window
    assert window.visible
    assert axes.get_xlim() == (-2, 130)
    assert axes.get_ylim() == (0, 100)

    for xlim, ylim, geometry in [
        ((20, 65), (10, 55), "640x545+320+240"),
        ((35, 80), (25, 70), "700x560-120+80"),
    ]:
        axes.set_xlim(xlim)
        axes.set_ylim(ylim)
        window.wm_geometry(geometry)
        toolbars[-1].push_current()
        namespace["data"]["lowAM"]["xLB"] = [5, 45]
        old_selector = namespace["edit_selector"]
        redraw(*args)
        assert len(figures) == 1
        assert figures[-1].axes[0] is axes
        assert window.wm_geometry() == geometry
        old_selector.disconnect_events.assert_called_once()
        assert axes.get_xlim() == xlim
        assert axes.get_ylim() == ylim
        assert axes.lines[1].get_xdata().tolist() == [5, 45]

        toolbars[-1].home()
        assert axes.get_xlim() == (-2, 130)
        assert axes.get_ylim() == (0, 100)
        toolbars[-1].back()
        assert axes.get_xlim() == xlim
        assert axes.get_ylim() == ylim

    window.callbacks["WM_DELETE_WINDOW"]()
    assert not window.visible
    namespace["make_plotter"]()("high", *args[1:])
    assert len(figures) == 1
    assert window.visible
    assert window.wm_geometry() == geometry
    assert axes.get_xlim() == (-2, 130)
    assert axes.get_ylim() == (0, 100)
    assert axes.lines[1].get_xdata().tolist() == [0, 35]
    pyplot.close.assert_not_called()


def test_configuration_close_hides_reusable_plot():
    tree = ast.parse(SOURCE.read_text())
    config = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == "graphConfig")
    callbacks = [node for node in ast.walk(config)
                 if isinstance(node, ast.FunctionDef) and node.name in ("close", "handleGraphCross")]
    assert len(callbacks) == 2
    window = Mock()
    namespace = {
        "data": {"editWinFlag": 1, "xAxis": "KT", "yAxis": "KN", "flag": "active"},
        "edit_figure": SimpleNamespace(canvas=SimpleNamespace(manager=SimpleNamespace(window=window))),
        "editGraph": Mock(), "plt": Mock(), "plotGraph": Mock(),
        "filterDict": {"low": pd.DataFrame({"KT": [50]})},
        "dframe": pd.DataFrame(), "amass": "low", "locationDict": {"low": Mock()},
        "x": "KT", "y": "KN", "flag": "active",
    }
    exec(compile(ast.Module(body=callbacks, type_ignores=[]), str(SOURCE), "exec"), namespace)
    for callback in callbacks:
        namespace["data"]["editWinFlag"] = 1
        namespace[callback.name]()
        assert namespace["data"]["editWinFlag"] == 0
    assert window.withdraw.call_count == 2
    assert namespace["editGraph"].withdraw.call_count == 2
    namespace["plt"].close.assert_not_called()


def test_closing_other_plots_keeps_configuration_figure():
    tree = ast.parse(SOURCE.read_text())
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == "close_other_plots")
    pyplot = Mock()
    pyplot.get_fignums.return_value = [1, 2, 3]
    namespace = {"plt": pyplot, "edit_figure": SimpleNamespace(number=2)}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE), "exec"), namespace)
    namespace["close_other_plots"]()
    assert [call.args[0] for call in pyplot.close.call_args_list] == [1, 3]
