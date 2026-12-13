"""Exercise the actual toolbar callback without a GTK display."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

source = Path(__file__).resolve().parents[1] / 'foldershuffle' / 'foldershuffle.py'
method = next(n for n in ast.walk(ast.parse(source.read_text())) if isinstance(n, ast.FunctionDef) and n.name == 'toolbar_play')
namespace = {'STATE_FILE': Mock()}
exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
toolbar_play = namespace['toolbar_play']


class ToolbarTests(TestCase):
    def setUp(self):
        namespace['STATE_FILE'].exists.return_value = False
        self.c = Mock()
        self.c.active = True
        self.c.pending = self.c.dialog = self.c.deck = None
        self.c.legacy_warning = ''
        self.c.shell = SimpleNamespace(props=SimpleNamespace(selected_page=object()))
        self.c.is_selection.return_value = True

    def test_existing_queue_resumes_without_navigation(self):
        self.c.deck = object()
        toolbar_play(self.c)
        self.c.resume.assert_called_once_with()
        self.c.open_queue.assert_not_called()
        self.c.replace.assert_not_called()

    def test_empty_queue_starts_from_selected_music(self):
        toolbar_play(self.c)
        self.c.replace.assert_called_once_with('new')
        self.assertIs(self.c.last_source, self.c.shell.props.selected_page)
        self.c.open_queue.assert_not_called()

    def test_unresolved_saved_state_never_replaced(self):
        namespace['STATE_FILE'].exists.return_value = True
        toolbar_play(self.c)
        self.c.open_queue.assert_called_once_with()
        self.c.replace.assert_not_called()

    def test_invalid_source_opens_queue(self):
        self.c.is_selection.return_value = False
        toolbar_play(self.c)
        self.c.open_queue.assert_called_once_with()
        self.c.replace.assert_not_called()

    def test_busy_transition_ignored(self):
        self.c.pending = object()
        toolbar_play(self.c)
        self.c.resume.assert_not_called()
        self.c.open_queue.assert_not_called()
        self.c.replace.assert_not_called()
