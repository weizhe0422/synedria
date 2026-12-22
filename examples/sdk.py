"""Kairos v2 loopback client. No retries, no automatic model confirmation."""
import http.client,json,uuid,contextlib
class Council:
    def __init__(self,token,port=8891):
        self.token=token.strip()
        self.port=port
    def request(self,op,**args):
        with contextlib.closing(http.client.HTTPConnection('127.0.0.1',self.port,timeout=10)) as h:
            h.request('POST','/api/v2',json.dumps(dict(op=op,**args)).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+self.token})
            r=h.getresponse()
            obj=json.loads(r.read())
            if r.status!=200:raise ValueError(obj.get('error',r.status))
            return obj
    def draft(self,topic,agents,mode='quick',request_id=None):
        return self.request('draft',topic=topic,agents=agents,mode=mode,request_id=request_id or uuid.uuid4().hex)
    def decide(self,code,*,approve,request_id):
        if type(approve) is not bool:raise TypeError('approve must be bool')
        return self.request('confirm' if approve else 'cancel',code=code,request_id=request_id)
    def read(self,id):return self.request('read',id=id)
    def state(self):return self.request('state')
    def audit(self,id):return self.request('audit',id=id)
    def search(self,query):return self.request('search',query=query)
