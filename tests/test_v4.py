import http.client, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import engine, observatory as obs, runtime, test_incidents, test_v2


class Controls(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p=patch.object(runtime,'private',Path(d.name))
        p.start()
        self.addCleanup(p.stop)

    def test_rotate(self):
        token='Bearer '+obs.member('p','Alex','observer')
        self.assertIsNone(obs.authenticate('q',token))
        self.assertEqual(obs.authenticate('p',token),('Alex','observer'))
        obs.member('p','Alex','proposer')
        self.assertIsNone(obs.authenticate('p',token))

    def test_bound_proposal(self):
        key=obs.control('p','Alex','proposer',dict(op='submit',topic='safe'))
        x=dict(op='resolve',id=key,topic='other',status='approved')
        with self.assertRaises(ValueError):obs.control('p','owner','owner',x)
        x['topic']='safe'
        with self.assertRaises(ValueError):obs.control('p','Alex','proposer',x)
        obs.control('p','owner','owner',x)
        with self.assertRaises(ValueError):obs.control('p','owner','owner',x)

    def test_budget(self):
        cfg=dict(steps=[1,2])
        obs.guard('p',cfg,'q',True)
        rule=dict(op='rule',cap=3,a=1,b=2,revision=0)
        obs.control('p','owner','owner',rule)
        with self.assertRaises(ValueError):obs.control('p','owner','owner',rule)
        with self.assertRaises(ValueError):obs.guard('p',cfg,'q')
        with self.assertRaises(ValueError):obs.guard('p',dict(steps=[1]*4),'q',True)
        obs.guard('q',cfg,'q')

    def test_no_secrets(self):
        with self.assertRaises(ValueError):obs.guard('p',dict(steps=[]),'client_secret=hidden',True)
        with obs.store() as db:self.assertNotIn('hidden',str(list(db.execute('select * from events'))))

    def test_redact(self):
        data=obs.capture(dict(topic='private',memory=[dict(id=4,content='private')],discussion=['private']),{})
        self.assertNotIn('private',str(data))
        self.assertEqual(data['memory'],['M4'])


class Counts(unittest.TestCase):
    setUpBase=test_incidents.Cases.setUpBase
    setUp=test_incidents.Cases.setUp
    act=test_incidents.Cases.act

    def test_latest(self):
        d=self.act('decision',**self.x,text='t',prediction='p',confirm=True)
        for verdict in ('成立','排除'):
            d=self.act('outcome',**d,target='D3.1',evidence=2,verdict=verdict,text='evidence')
        counts=obs.analytics(self.db,engine.P,self.owner)['prediction']
        self.assertEqual((counts['成立'],counts['排除']),(0,1))
        self.assertFalse(obs.analytics(self.db,engine.P,self.owner+1))


class Studio(unittest.TestCase):
    setUp=test_v2.Community.setUp
    start=test_v2.Community.start
    api=test_v2.Community.api
    cli=test_v2.Community.cli
    meeting=test_v2.Community.meeting

    def send(self,key,op,path='/api',code=200,**args):
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5)
        try:
            conn.request('POST',path,json.dumps(dict(op=op,**args)),{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
            r=conn.getresponse()
            self.assertEqual(r.status,code)
            return json.loads(r.read())
        finally:conn.close()

    def test_roles(self):
        self.start()
        viewer=self.cli('member','Bob','observer')
        author=self.cli('member','Alice','proposer')
        self.send(author,'submit',topic='private')
        for path in ['/api','/api/v2']:
            for op in ('command','submit','case','backup','resolve','rule','read','draft','confirm'):
                self.send(viewer,op,path,403)
        self.assertNotIn('private',str(self.send(viewer,'observe')))
        self.assertNotIn('private',str(self.send(self.token,'observe')['events']))
        self.cli('member','Bob','revoke')
        self.send(viewer,'observe',code=403)

    def test_routing(self):
        self.start()
        for q,mode in [('explain SQL','單席'),('migration','辯論'),('一般問題','快議'),('incident',None),('deploy',None)]:
            self.assertEqual(self.send(self.token,'route',topic=q).get('mode'),mode)

    def test_solo(self):
        self.start()
        sid=self.meeting('solo',['Claude'])
        r=self.send(self.token,'observe')
        self.assertEqual(r['jobs'][0]['id'],sid)
        self.assertEqual(r['n'],1)
        self.assertNotIn('Oracle SQL',str(r))
        self.assertEqual(self.send(self.token,'observe',scope='live')['n'],0)
