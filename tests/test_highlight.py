"""Test queue rendering decisions directly, without importing GTK."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, MagicMock

source = Path(__file__).resolve().parents[1] / 'foldershuffle' / 'foldershuffle.py'
parsed = ast.parse(source.read_text())
methods = {n.name: n for n in ast.walk(parsed) if isinstance(n, ast.FunctionDef)}
ns = {}
exec(compile(ast.Module(body=[methods['paint_playing_row'], methods['paint_cell'], methods['update_highlight']], type_ignores=[]), str(source), 'exec'), ns)
paint = ns['paint_playing_row']


class HighlightTests(TestCase):
    def setUp(self):
        self.view = Mock()
        self.view.highlight = None
        self.cell = Mock()

    def test_theme_colors_and_reset(self):
        tree = Mock()
        tree.get_style_context().lookup_color.side_effect = [(True, 'bg'), (True, 'fg')]
        paint(tree, self.cell, True)
        self.cell.set_property.assert_any_call('weight', 700)
        self.cell.set_property.assert_any_call('cell-background-rgba', 'bg')
        self.cell.set_property.assert_any_call('foreground-rgba', 'fg')
        paint(tree, self.cell, False)
        self.cell.set_property.assert_any_call('weight', 400)
        self.cell.set_property.assert_any_call('cell-background-set', False)
        self.cell.set_property.assert_any_call('foreground-set', False)

    def test_fallback_bold_without_named_theme_colors(self):
        tree = Mock()
        tree.get_style_context().lookup_color.return_value = (False, None)
        paint(tree, self.cell, True)
        self.cell.set_property.assert_any_call('weight', 700)
        self.assertNotIn(('cell-background-rgba', None), [c.args for c in self.cell.set_property.call_args_list])

    def test_parent_when_collapsed_child_when_expanded(self):
        d = SimpleNamespace(current='u', owner={'u': 'group'})
        self.view.c.session_playing.return_value = True
        ns['update_highlight'](self.view, d)
        self.assertEqual(self.view.highlight, ('group', 'u'))
        model = MagicMock()
        model.__getitem__ = Mock(side_effect=lambda i: [
            ['', '', '', 'group', ''],
            ['', '', '', 'group', 'u'],
            ['', '', '', 'group', 'other'],
            ['', '', '', 'different', '']
        ][i])
        self.view.tree.get_style_context().lookup_color.return_value = (False, None)
        for expanded, parent_weight in [(False, 700), (True, 400)]:
            self.view.tree.row_expanded.return_value = expanded
            for row, weight in [(0, parent_weight), (1, 700), (2, 400), (3, 400)]:
                self.cell.reset_mock()
                ns['paint_cell'](self.view, None, self.cell, model, row)
                self.cell.set_property.assert_any_call('weight', weight)
        self.view.c.session_playing.return_value = False
        ns['update_highlight'](self.view, d)
        self.assertIsNone(self.view.highlight)
