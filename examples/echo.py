"""Protocol example. Never sends data off-device."""
import json,sys
r=json.load(sys.stdin)
assert r['protocol']==1
print(json.dumps({'protocol':1,'text':'Local plugin example. Input characters: '+str(len(r['prompt']))}))
