"""Build the public static site from the committed community release only."""
import base64, hashlib, io, subprocess, sys, textwrap, zipfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
def git(*args):
    return subprocess.check_output(['git',*args],cwd=root)

from seat_icons import icon
for n in range(8):
    (out/f'seat-{n}.png').write_bytes(icon(n))
archive=git('archive','--format=zip','--prefix=synedria/','HEAD','.',':(exclude)docs/candidate.jpg',':(exclude)docs/replay.jpg',':(exclude)docs/strategy.jpg',':(exclude)docs/decision.jpg',':(exclude)docs/research.jpg',':(exclude)docs/operations.jpg',':(exclude)docs/seat-*.png',':(exclude)docs/*.zip',':(exclude)docs/*.txt',':(exclude)docs/*.html',':(exclude)docs/*.js',':(exclude)docs/*.svg',':(exclude)docs/style.css',':(exclude)docs/install.sh',':(exclude)docs/.nojekyll')
(out/'Synedria-CE-1.0.0-rc.1.zip').write_bytes(archive)
with zipfile.ZipFile(io.BytesIO(archive)) as src:
    def read(path):
        return src.read('synedria/'+path)
    (out/'screens-v4.json').write_bytes(read('docs/screens-v4.json'))
    runtime=io.BytesIO()
    with zipfile.ZipFile(runtime,'w',zipfile.ZIP_DEFLATED) as z:
        for item in src.infolist():
            path=item.filename.removeprefix('synedria/')
            if item.is_dir():
                continue
            if path.startswith('app/') or path in ('synedria','LICENSE','NOTICE','SECURITY.md'):
                z.writestr(zipfile.ZipInfo(path,(2026,12,22,0,0,0)),read(path),compress_type=zipfile.ZIP_DEFLATED)
            if path.startswith('web/'):
                (out/Path(path).name).write_bytes(read(path))
    payload=runtime.getvalue()
    program=read('scripts/bootstrap.py.in').decode().replace('@DIGEST@',hashlib.sha256(payload).hexdigest()).replace('@PAYLOAD@',textwrap.fill(base64.b64encode(payload).decode(),width=88,break_on_hyphens=False))
    for name in ('SECURITY.md','LICENSE','NOTICE','docs/INSTALL.zh-TW.md','docs/API.md','docs/COUNCIL.md','docs/INCIDENT.md','docs/INCIDENT-PILOT.md','docs/RESEARCH.md','docs/OPERATIONS.md'):
        (out/(Path(name).name+'.txt')).write_bytes(read(name))
    (out/'install.sh').write_text("""#!/bin/sh
# Synedria Community Edition v1.0.0-rc.1 · macOS / Linux · Python 3.11+
set -eu
install_synedria() {
  command -v python3 >/dev/null || { echo 'Please install Python 3.11+ first.' >&2; exit 1; }
  python3 -IB - <<'SYNEDRIA_END'
"""+program+"""SYNEDRIA_END
}
install_synedria
""")
(out/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256((out/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ('install.sh','Synedria-CE-1.0.0-rc.1.zip')))
