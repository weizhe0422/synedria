from pathlib import Path
import unittest
from unittest.mock import patch
from app import setup_ui

ROOT = Path(__file__).resolve().parents[1]


class NyxTests(unittest.TestCase):
    def test_shared_assets(self):
        for name in ('synedria.svg', 'owl-icon.svg'):
            self.assertEqual((ROOT/'web'/name).read_bytes(), (ROOT/'app'/name).read_bytes())
        for folder in ('app','web'):
            css = (ROOT/folder/'style.css').read_text().lower()
            for token in ('#0b0911','#ff83c6','#c49bff'):
                self.assertIn(token, css)

    def test_plain_terminal(self):
        with patch.object(setup_ui, 'interactive', return_value=False):
            self.assertEqual(len(setup_ui.signature().splitlines()), 1)
            self.assertIn('NYX', setup_ui.signature())

    def test_no_color(self):
        with patch.object(setup_ui, 'interactive', return_value=True), patch.dict('os.environ', {'NO_COLOR':'1'}):
            self.assertNotIn('\x1b', setup_ui.signature())
