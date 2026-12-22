import base64,hmac,re
MAX=262144
def sign(secret,data):
    return base64.b64encode(hmac.digest(secret,data,'sha256')).decode()

def read_body(h):
    enc=h.headers.get('Transfer-Encoding','').lower()
    sizes=h.headers.get_all('Content-Length',[])
    if enc=='chunked' and not sizes:
        data=bytearray()
        for _ in range(1024):
            line=h.rfile.readline(100)
            if not re.fullmatch(rb'[0-9A-Fa-f]{1,8}\r\n',line):raise ValueError()
            n=int(line,16)
            if len(data)+n>MAX:raise ValueError()
            data.extend(h.rfile.read(n))
            if h.rfile.read(2)!=b'\r\n':raise ValueError()
            if not n:return bytes(data)
        raise ValueError()
    if enc or len(sizes)!=1 or not sizes[0].isdigit():raise ValueError()
    n=int(sizes[0])
    if not 0<n<=MAX:raise ValueError()
    data=h.rfile.read(n)
    if len(data)!=n:raise ValueError()
    return data
