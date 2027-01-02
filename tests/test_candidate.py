import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import acceptance
import session
import observatory
import reliability
import runtime


class Candidate(unittest.TestCase):
    def test_disposable_check(self):
        with tempfile.TemporaryDirectory() as root:
            env=dict(os.environ,SYNEDRIA_HOME=root,SYNEDRIA_LOCAL_ONLY='1')
            result=json.loads(subprocess.check_output(['./synedria','acceptance'],env=env,timeout=60))
            self.assertEqual((result['steps'],result['model_calls'],result['restore']),(9,0,'REHEARSAL PASS'))
            self.assertEqual(len(result['waves']),2)
            self.assertFalse(list(Path(root).iterdir()))
            r=subprocess.run(['./synedria','acceptance','--live'],env=env,capture_output=True,timeout=30)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b'Local-only',r.stderr)

    def test_previous_runtime(self):
        with patch.object(runtime,'mode','live'):
            cfg=dict(edition=43,runtime=dict(runtime.service(),version='1.0.0-beta.7'))
            self.assertTrue(reliability.compatible(cfg))
            cfg['runtime']['local_only']=not runtime.local_only
            self.assertFalse(reliability.compatible(cfg))

    def test_soak_detects_gaps(self):
        response=subprocess.CompletedProcess([],0,stdout='{"snapshot_age_seconds":2}')
        for step in (300,600):
            with patch('acceptance.time.time',side_effect=[0]+[t for i in range(0,3601,step) for t in (i,i)]), \
                 patch('acceptance.time.sleep'),patch('acceptance.subprocess.run',return_value=response), \
                 contextlib.redirect_stdout(io.StringIO()) as buf:
                if step==600:self.assertRaises(ValueError,acceptance.soak,1,8891)
                else:
                    acceptance.soak(1,8891)
                    self.assertIn('13 samples',buf.getvalue())

    def test_stream_usage_and_unknown_prices(self):
        old=observatory.usage.set(None)
        price=observatory.charge.set(None)
        try:
            data=io.BytesIO(b'data: {"choices":[{"delta":{"content":"demo"},"finish_reason":"stop"}]}\n'
                            b'data: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":8}}\n'
                            b'data: [DONE]\n')
            self.assertEqual(session.stream(data),'demo')
            self.assertEqual(observatory.usage.get(),[7,8])
            self.assertIsNone(observatory.charge.get())
        finally:
            observatory.usage.reset(old)
            observatory.charge.reset(price)
