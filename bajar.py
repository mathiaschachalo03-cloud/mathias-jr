import json,urllib.request,urllib.parse,time,base64,lzma
def get(u,d=None,h={}):
    for i in range(4):
        try:
            r=urllib.request.Request(u,data=json.dumps(d).encode() if d is not None else None,headers={'User-Agent':'Mozilla/5.0','Content-Type':'application/json',**h})
            return json.loads(urllib.request.urlopen(r,timeout=40).read())
        except Exception as e: err=e;time.sleep(2+3*i)
    print('FALLA',u[:90],str(d)[:90],type(err).__name__,str(err)[:120]);return None
HL='https://api.hyperliquid.xyz/info';out={'hl':{},'fund':{},'yh':{},'ctx':{}}
dex=get(HL,{'type':'perpDexs'});names=[d['name'] for d in dex or [] if d];print('dexs',names)
for dx in ['']+names:
    x=get(HL,{'type':'metaAndAssetCtxs','dex':dx})
    if not x: continue
    for u,c in zip(x[0]['universe'],x[1]):
        if u.get('isDelisted'): continue
        out['ctx'][u['name']]=[u.get('maxLeverage'),u.get('szDecimals'),c.get('dayNtlVlm'),c.get('funding'),c.get('openInterest'),c.get('markPx'),c.get('impactPxs'),u.get('growthMode')]
tops=sorted(out['ctx'],key=lambda k:-float(out['ctx'][k][2] or 0));print('mercados',len(tops));
for k in tops[:70]: print(k,out['ctx'][k])
now=int(time.time()*1000)
quiero=['BTC','ETH','SOL','XRP','ADA','DOGE','LINK','LTC','AVAX','DOT','BNB','HYPE','SUI','PAXG']+[k for k in tops if ':' in k][:45]
for k in quiero:
    v=get(HL,{'type':'candleSnapshot','req':{'coin':k,'interval':'1d','startTime':now-5000*86400000,'endTime':now}})
    if v: out['hl'][k]=[[x['t']//1000,float(x['o']),float(x['h']),float(x['l']),float(x['c'])] for x in v]
    time.sleep(.3)
for k in ['BTC','ETH','SOL','XRP','DOGE','PAXG']+[k for k in tops if ':' in k][:12]:
    s=1683849600000 if ':' not in k else now-400*86400000;a=[]
    while s<now:
        x=get(HL,{'type':'fundingHistory','coin':k,'startTime':s})
        if not x: break
        a+=[[y['time']//3600000,float(y['fundingRate'])] for y in x];s=x[-1]['time']+1
        if len(x)<400: break
        time.sleep(.55)
    d={}
    for h,f in a: d[h//24]=d.get(h//24,0)+f
    out['fund'][k]=sorted(d.items());print('fund',k,len(a),'anual medio',round(sum(f for _,f in a)/max(1,len(a))*24*365*100,1))
Y=['GC=F','SI=F','HG=F','CL=F','NG=F','ES=F','NQ=F','YM=F','RTY=F','EURUSD=X','GBPUSD=X','JPY=X','AUDUSD=X','CAD=X','CHF=X','ZN=F','ZB=F','ZC=F','ZS=F','ZW=F','PL=F','^N225','^GDAXI','TSLA','NVDA','AAPL','MSFT','GOOGL','AMZN','META','COIN','MSTR']
for k in Y:
    x=None
    for host in('query1','query2'):
        x=get(f'https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(k)}?period1=1262304000&period2={now//1000}&interval=1d')
        if x: break
    try:
        r=x['chart']['result'][0];q=r['indicators']['quote'][0];out['yh'][k]=[[t,round(o,6),round(h,6),round(l,6),round(c,6)] for t,o,h,l,c in zip(r['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in(o,h,l,c)];print('yh',k,len(out['yh'][k]))
    except Exception as e: print('yh falla',k,type(e).__name__)
    time.sleep(.5)
z=base64.b64encode(lzma.compress(json.dumps(out,separators=(',',':')).encode(),preset=9)).decode();print('tam',len(z))
for i in range(0,len(z),30000): print('Z DATO:'+z[i:i+30000])
