"""Prueba, desde GitHub, si abre cada fuente gratis de la seccion J de la biblioteca. Solo mira y no guarda nada."""
import json, sys, time, urllib.error, urllib.request

AHORA = int(time.time())
FUENTES = [
    ("TFTC fondos", "https://tftc.io/bitcoin-etf-flows/data.json", None),
    ("Miedo y euforia", "https://api.alternative.me/fng/?limit=3", None),
    ("Coinbase BTC 2016", "https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&start=2016-01-01T00:00:00Z&end=2016-01-05T00:00:00Z", None),
    ("Coinbase ETH 2017", "https://api.exchange.coinbase.com/products/ETH-USD/candles?granularity=86400&start=2017-01-01T00:00:00Z&end=2017-01-05T00:00:00Z", None),
    ("Coinbase PAXG 2021", "https://api.exchange.coinbase.com/products/PAXG-USD/candles?granularity=86400&start=2021-06-01T00:00:00Z&end=2021-06-05T00:00:00Z", None),
    ("Coinbase PAXG 2023", "https://api.exchange.coinbase.com/products/PAXG-USD/candles?granularity=86400&start=2023-06-01T00:00:00Z&end=2023-06-05T00:00:00Z", None),
    ("Coinbase PAXG 2025", "https://api.exchange.coinbase.com/products/PAXG-USD/candles?granularity=86400&start=2025-06-01T00:00:00Z&end=2025-06-05T00:00:00Z", None),
    ("Hyperliquid costo deuda", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "ETH", "startTime": 0}),
    ("Fed tasa historica", "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=2024-01-02&endDate=2024-01-05", None),
    ("Fed calendario", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", None),
    ("BLS calendario inflacion", "https://www.bls.gov/schedule/news_release/cpi.htm", None),
    ("BLS calendario empleo", "https://www.bls.gov/schedule/news_release/empsit.htm", None),
    ("BLS inflacion", "https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0", None),
    ("Banco Central Europeo historia", "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", None),
    ("Binance precios respaldo", "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=2", None),
    ("Binance archivos costo deuda", "https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2021-01.zip", None),
    ("Binance archivos dinero apostado", "https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-2024-01-02.zip", None),
    ("CoinGecko", "https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd", None),
    ("FRED sin clave", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS&cosd=2026-12-01", None),
    ("mempool", "https://mempool.space/api/v1/prices", None),
    ("DefiLlama dolares digitales", "https://stablecoins.llama.fi/stablecoincharts/all?stablecoin=1", None),
    ("Deribit", "https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd", None),
    ("CFTC", "https://publicreporting.cftc.gov/resource/gpe5-46if.json?$limit=1&$where=market_and_exchange_names%20like%20'%25BITCOIN%25'&$order=report_date_as_yyyy_mm_dd%20DESC", None),
]


def probar(nombre, url, cuerpo):
    q = urllib.request.Request(url, None if cuerpo is None else json.dumps(cuerpo).encode(),
                               {"User-Agent": "Mozilla/5.0 (compatible; mathias-jr/1.0)", "Accept": "*/*", "Content-Type": "application/json"})
    for i in range(2):
        try:
            with urllib.request.urlopen(q, timeout=25) as r:
                d = r.read(20_000_000)
                return True, f"{r.status} {len(d)} letras", d
        except urllib.error.HTTPError as x:
            with x:
                return False, f"{x.code}", x.read(300)
        except Exception as x:
            dijo = type(x).__name__
            time.sleep(2)
    return False, dijo, b""


if __name__ == "__main__":
    for n, u, c in FUENTES:
        ok, dice, d = probar(n, u, c)
        print(("ABRE   " if ok else "NO ABRE"), n, "|", dice, "|", d[:260].decode("utf-8", "replace").replace("\n", " "))
        if n == "TFTC fondos" and ok:
            j = json.loads(d)
            print("   forma:", type(j).__name__, list(j)[:20] if isinstance(j, dict) else len(j))
            for k, v in (j.items() if isinstance(j, dict) else []):
                print("   ", k, type(v).__name__, len(v) if hasattr(v, "__len__") else "", "|", json.dumps(v[:2] if isinstance(v, list) else v)[:500], "| final:", json.dumps(v[-2:])[:500] if isinstance(v, list) else "")
        if n == "Fed calendario" and ok:
            t = d.decode("utf-8", "replace"); i = t.find("2027 FOMC"); print("   2027:", " ".join(__import__("re").sub("<[^>]+>", " ", t[i:i + 9000]).split())[:900])
        sys.stdout.flush()
