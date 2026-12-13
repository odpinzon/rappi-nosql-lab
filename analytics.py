from pathlib import Path
import hashlib,json
import pandas as pd
ROOT=Path(__file__).resolve().parent/'rappi_analytics'
FILES=['demanda_diaria','demanda_ciudad','valor_categoria','entrega','cancelacion']
LOTS={'NB07 · 100.000 pedidos mixtos':'nb07_seed42_100000_mixto','NB01 · 10.000 pedidos entregados':'nb01_seed42_10000_entregados'}
def verify():
    m=json.loads((ROOT/'manifiesto.json').read_text())
    for name,meta in m['archivos'].items():
        data=(ROOT/name).read_bytes()
        if len(data)!=meta['bytes'] or hashlib.sha256(data).hexdigest()!=meta['sha256']: raise ValueError('Integridad incorrecta: '+name)
    return m

def load(lot):
    if lot not in LOTS.values(): raise ValueError('Lote desconocido')
    return {k:pd.read_csv(ROOT/lot/(k+'.csv'),parse_dates=['fecha']) for k in FILES}

def ratio(n,d): return float(n/d) if d else None

def period(data,start,end):
    a,b=pd.Timestamp(start),pd.Timestamp(end)
    if a>b: raise ValueError('Periodo inválido')
    return {k:v.loc[v.fecha.between(a,b)].copy() for k,v in data.items()}

def summarize(d):
    n=int(d['demanda_diaria'].pedidos.sum()); v=d['valor_categoria']; e=d['entrega']; c=d['cancelacion']
    assert n==int(v.pedidos.sum())==int(c.pedidos.sum())==int(d['demanda_ciudad'].pedidos.sum())
    delivered=int(e.entregados.sum()); canceled=int(c.cancelados.sum()); assert delivered+canceled<=n
    return dict(pedidos=n,valor_promedio_cop=ratio(v.suma_valor_cop.sum(),n),tiempo_promedio_minutos=ratio(e.suma_minutos.sum(),delivered),tasa_cancelacion_pct=ratio(100*canceled,n),entregados=delivered,cancelados=canceled,activos=n-delivered-canceled)
