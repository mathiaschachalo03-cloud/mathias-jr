import json,urllib.request,time,base64,lzma,array,math
from concurrent.futures import ThreadPoolExecutor
M=["BTC","ETH","SOL","XRP","ADA","DOGE","LINK","LTC","AVAX","DOT"];T0=1609459200;T1=int(time.time())//3600*3600-3600
def get(u):
    for i in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'mathias-jr/2'}),timeout=30).read())
        except Exception as e: err=e;time.sleep(1+2*i)
    print('FALLA',u[-90:],err);return []
def uno(a):
    m,s=a;x=get(f'https://api.exchange.coinbase.com/products/{m}-USD/candles?granularity=3600&start={s}&end={min(T1,s+299*3600)}');time.sleep(.45);return m,x
J=[(m,s) for m in M for s in range(T0,T1+1,300*3600)];D={m:{} for m in M}
with ThreadPoolExecutor(4) as p:
    for m,x in p.map(uno,J):
        for r in x: D[m][r[0]]=r
N=(T1-T0)//3600+1;b=b'';P={}
for m in M:
    v=D[m];k=sorted(v);P[m]=[k[0],v[k[0]][3]];last=v[k[0]][3];A=array.array('h')
    for i in range(N):
        r=v.get(T0+i*3600)
        if not r: A.extend([-32768]*4);continue
        q=[]
        for p_ in (r[3],r[2],r[1],r[4]):      # o h l c en diezmilesimas de log contra el ultimo cierre reconstruido
            q.append(max(-32000,min(32000,round(math.log(p_/last)*2e4))))
        last=last*math.exp(q[3]/2e4);A.extend(q)
    o=array.array('h');[o.extend(A[j::4]) for j in range(4)];b+=o.tobytes();print(m,len(v),'de',N)
z=base64.b64encode(lzma.compress(b,preset=9|lzma.PRESET_EXTREME)).decode();print('CABEZA '+json.dumps({'t0':T0,'n':N,'m':M,'p':P}));print('tam',len(z))
for i in range(0,len(z),30000): print('Z DATO:'+z[i:i+30000])
