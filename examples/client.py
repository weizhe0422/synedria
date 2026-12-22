from sdk import Council
from pathlib import Path
import sys,os
if __name__=='__main__':
    root=Path(os.getenv('KAIROS_HOME','~/.kairos')).expanduser()
    client=Council((root/'config/studio.token').read_text())
    state=client.state()
    print(state['project'],state['environment'])
    if '--draft' in sys.argv:
        print(client.draft('Review our deployment plan',['Claude','Codex'])['text'])
