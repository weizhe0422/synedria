"""Exercise the distribution as a user with an isolated home."""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest


class Setup(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)/'.synedria'
        self.env = dict(os.environ, HOME=home.name, KAIROS_HOME=str(Path(home.name)/'legacy'))
        self.env.pop('SYNEDRIA_HOME',None)
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            self.port = str(s.getsockname()[1])

    def call(self,*args,answers='',ok=True):
        r = subprocess.run(args,env=self.env,text=True,input=answers,capture_output=True,timeout=15)
        self.assertEqual(r.returncode==0,ok,r.stderr+r.stdout)
        return r.stdout+r.stderr

    def setup(self,last='y',mode='1'):
        return self.call('./install.sh',answers=f'小凱\nLab_A\n2,1\n2\n{self.port}\n{mode}\n{last}\n')

    def test_new(self):
        self.setup()
        prefs=json.loads((self.root/'studio-settings.json').read_text())
        self.assertEqual(prefs,dict(assistant='小凱',seats=['Codex','Claude'],port=int(self.port),discussion='圓桌',startup='demo'))
        self.assertFalse(Path(self.env['KAIROS_HOME']).exists())
        self.assertIn('Lab_A',self.call('./synedria','status'))
        self.assertFalse(json.loads((self.root/'config/agents/Grok.json').read_text())['enabled'])
        self.assertEqual((self.root/'config/studio.token').stat().st_mode & 0o077,0)

    def test_cancel(self):
        self.setup('')
        self.assertFalse(self.root.exists())
        self.call('./install.sh',answers='/q\n')
        self.assertFalse(self.root.exists())

    def test_guard(self):
        self.setup()
        token=self.call('./synedria','token')
        self.call('./install.sh',ok=False)
        self.assertEqual(token,self.call('./synedria','token'))

    def test_live_needs_tty(self):
        self.setup(mode='2')
        self.assertIn('Cancelled',self.call('./synedria','start',answers='LIVE\n',ok=False))

    def test_invalid_seats_and_port(self):
        out=self.call('./install.sh',answers=f'\n\n1,1\n1,2\n4\n1\n8787\n{self.port}\n1\ny\n')
        for warning in ('不重複編號','目前人數可選','排除 8787'):
            self.assertIn(warning,out)

    def test_edit(self):
        self.setup('e\nNova\n\n\n\n\n\ny')
        self.assertIn('Nova',self.call('./synedria','status'))
