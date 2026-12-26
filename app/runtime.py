"""Process configuration, immutable for the lifetime of a running service."""
import os
from pathlib import Path
root=Path(os.environ.get('KAIROS_HOME','~/.kairos')).expanduser().resolve()
private=root/'private'
mode='legacy'
room=True
notify=True
local_only=os.environ.get('SYNEDRIA_LOCAL_ONLY','0')=='1'
bind='127.0.0.1'
port=8791
def service():
    return {'version':'1.0.0-beta.4.1','mode':mode,'local_only':local_only,'openab':room,'line':notify}
def identity(uid):
    return 'local' if uid=='local-owner' and mode!='legacy' else 'line'
prefs={}
