"""Public engineering checks. No provider calls or production data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    'REL-001': 'test_beta5.Health.test_rel001',
    'EVIDENCE': 'test_beta5.Reports.test_ledger',
    'RESTORE-GUARD': 'test_beta5.Reports.test_restore_and_integrity',
    'SQL': 'test_oracle.Replay.test_chain',
    'ABA': 'test_core.Test.test_aba100',
    'ROLLBACK': 'test_session.Session.test_site_baselines',
}

if __name__ == '__main__':
    results = {}
    for name, case in CASES.items():
        with tempfile.TemporaryDirectory() as home:
            env = dict(HOME=home, PATH=os.environ['PATH'], PYTHONPATH='app:tests',
                       PYTHONNOUSERSITE='1', PYTHONUTF8='1')
            p = subprocess.run([sys.executable,'-B','-m','unittest','-b',case],
                               cwd=ROOT, env=env, capture_output=True, text=True)
            results[name] = dict(test=case, passed=p.returncode==0)
            if p.returncode:
                print(p.stderr[:900], file=sys.stderr)
    print(json.dumps(dict(suite='engineering-v2', model_calls=0, tests=results),indent=2))
    sys.exit(int(not all(x['passed'] for x in results.values())))
