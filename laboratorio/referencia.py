"""La misma regla del bot escrita de otra forma (con pandas) para todo el pasado a la vez. Sirve para el examen y para comprobar bot/regla.py."""
import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import json,lzma,pathlib

def cargar():
    d=json.loads(lzma.open(pathlib.Path(__file__).with_name("precios.json.xz")).read())
    c=pd.DataFrame(d["c"],dtype=float);c.index=pd.to_datetime(d["t0"]+np.arange(len(c))*d["paso"],unit="s",utc=True);return c.ffill(limit=8)
def horas():
    """(inicio de cada hora, monedas, abre, maximo, minimo, cierre) de Coinbase. Sirve para probar el freno dentro de cada hora."""
    a,b=lzma.open(pathlib.Path(__file__).with_name("horas.xz")).read().split(b"\n",1);a=json.loads(a);N,M=a["n"],a["m"];q=np.frombuffer(b,"<i2").reshape(len(M),4,N).astype(float)
    X=np.full((4,N,len(M)),np.nan);t=pd.to_datetime(a["t0"]+np.arange(N)*3600,unit="s",utc=True);S=cargar()
    for j,m in enumerate(M):
        d=q[j];hay=d[3]>-32768;c=a["p"][m][1]*np.exp(np.cumsum(np.where(hay,d[3],0))/2e4);antes=np.r_[a["p"][m][1],c[:-1]]
        for k in range(3): X[k,:,j]=np.where(hay,antes*np.exp(d[k]/2e4),antes)
        X[3,:,j]=c;X[:,t<S[m].first_valid_index(),j]=np.nan
    return t,M,X
def ema(C,n): return C.ewm(span=n,adjust=False,ignore_na=True).mean()
def partes(C,k,win,z_=1):
    o=0
    for f,s in ((4,16),(8,32),(16,64)):
        f,s=f*z_,s*z_;x=ema(C,f*k)-ema(C,s*k);d=C.diff();x=x/np.sqrt(ema(d*d,s*k));o=o+(x/x.abs().rolling(win,min_periods=60*k).mean()).clip(-2,2)/2
    a=(o/3).clip(-1,1);b=0;c=0
    for L in (10,20,40,80):
        n=max(2,round(L*k*z_));hi=C.rolling(n).max();lo=C.rolling(n).min();z=pd.DataFrame(np.nan,C.index,C.columns);z[C>=hi]=1;z[C<=lo]=-1;b=b+z.ffill()
        c=c+np.sign(C/C.shift(n)-1)
    return (a+b/4+c/4)/3
def senal(C6,plazos=1):
    d=C6[C6.index.hour==18]
    return (partes(d,1,400,plazos).reindex(C6.index).ffill()+partes(C6,4,1600,plazos))/2
def pesos(S,C6,tau,tope,cap=.35):
    R=C6.pct_change();v=np.sqrt(ema(R*R,120)*1460);v[C6.notna().cumsum()<120]=np.nan
    W=(S/v).replace([np.inf,-np.inf],np.nan);n=W.notna().sum(axis=1).clip(lower=1);W=W.fillna(0).div(n,axis=0)
    r=(W.shift(1)*R).sum(axis=1);p=np.sqrt(ema(r*r,240)*1460)
    W=W.mul((tau/p).replace(np.inf,0).clip(upper=20),axis=0).clip(-cap,cap);G=W.abs().sum(axis=1);return W.mul((tope/G).clip(upper=1),axis=0).fillna(0)
