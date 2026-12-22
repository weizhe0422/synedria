"""Process configuration, immutable for the lifetime of a running service."""
import os
from pathlib import Path
root=Path(os.environ.get('KAIROS_HOME','~/.kairos')).expanduser().resolve()
private=root/'private'
mode='legacy'
room=True
notify=True
bind='127.0.0.1'
port=8791
def service():
    return {'version':'2.1.0','mode':mode,'openab':room,'line':notify}
def identity(uid):
    return 'local' if uid=='local-owner' and mode!='legacy' else 'line'
prefs={}
