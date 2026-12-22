"""Distribution guardrails exercised against the shipped launcher."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class Distribution(unittest.TestCase):
    def test_private_paths(self):
        with tempfile.TemporaryDirectory() as home:
            for path in [Path.cwd(), Path(home), Path(home)/'Kairos'/'new']:
                with self.subTest(path=path):
                    proc = subprocess.run(
                        ['./kairos', 'status'], capture_output=True, text=True,
                        env=dict(os.environ, HOME=home, KAIROS_HOME=str(path)),
                    )
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn('directory', proc.stderr)
                    self.assertFalse((path/'database').exists())

    def test_fresh_launch_from_another_directory(self):
        with tempfile.TemporaryDirectory() as home:
            result = subprocess.run(
                [str(Path.cwd()/'kairos'), 'init', '--project', 'Sample'],
                cwd=home, env=dict(os.environ, HOME=home), capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(home)/'.kairos/database/kairos.db').is_file())
