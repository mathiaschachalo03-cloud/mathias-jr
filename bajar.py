import json,urllib.request,time,base64,lzma
from concurrent.futures import ThreadPoolExecutor
T0=1609459200;V=21600;T1=int(time.time())//V*V-V
def get(u,d=None):
    for i in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(d).encode() if d else None,headers={'User-Agent':'mathias-jr/2','Content-Type':'application/json'}),timeout=30).read())
        except Exception as e:
            err=e
            if getattr(e,'code',0) in(400,404): break
            time.sleep(1+2*i)
    print('FALLA',u[-80:],err);return []
h=get('https://api.hyperliquid.xyz/info',{'type':'metaAndAssetCtxs'});hl={}
for u,c in zip(h[0]['universe'],h[1]):
    n=u['name'];n=n[1:] if n.startswith('k') and n[1:].isupper() else n
    if not u.get('isDelisted') and c.get('impactPxs'): a,b=map(float,c['impactPxs']);hl[n]=[round(float(c['dayNtlVlm'])),round((b/a-1)/2*1e4,2)]
    elif u.get('isDelisted'): hl.setdefault(n,[0,None])
cb={p['base_currency']:p['status'] for p in get('https://api.exchange.coinbase.com/products') if p['quote_currency']=='USD'}
M=sorted(k for k in cb if k in hl);print('en las dos',len(M));print('HL '+json.dumps({k:hl[k] for k in hl}))
def uno(a):
    m,s=a;x=get(f'https://api.exchange.coinbase.com/products/{m}-USD/candles?granularity={V}&start={s}&end={min(T1,s+299*V)}');time.sleep(.45);return m,x
J=[(m,s) for m in M for s in range(T0,T1+1,300*V)];D={m:{} for m in M}
with ThreadPoolExecutor(4) as p:
    for m,x in p.map(uno,J):
        for r in x: D[m][(r[0]-T0)//V]=r[4]
n=(T1-T0)//V+1;out={'t0':T0,'n':n,'c':{m:[[i,D[m][i]] for i in sorted(D[m])] for m in M if len(D[m])>1200}};print('utiles',len(out['c']),{m:len(x) for m,x in out['c'].items()})
z=base64.b64encode(lzma.compress(json.dumps(out,separators=(',',':')).encode(),preset=9)).decode();print('tam',len(z))
for i in range(0,len(z),30000): print('Z DATO:'+z[i:i+30000])
