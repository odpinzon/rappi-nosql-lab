import random, hashlib, statistics, uuid
from datetime import datetime, timezone
STATES={'CREADO':['CONFIRMADO','CANCELADO'],'CONFIRMADO':['EN_PREPARACION','CANCELADO'],'EN_PREPARACION':['EN_CAMINO','CANCELADO'],'EN_CAMINO':['ENTREGADO'],'ENTREGADO':[],'CANCELADO':[]}
def now(): return datetime.now(timezone.utc)
def order(city, category, product, price):
    return {'_id':str(uuid.uuid4()),'ciudad':city,'categoria':category,'cliente_id':'CLI-DEMO','comercio_id':'COM-DEMO','productos':[{'nombre':product,'cantidad':1,'precio_unitario':price}],'valor_total':price,'estado_actual':'CREADO','version':1,'fecha_creacion':now()}
def event(p, old=None):
    return {'_id':str(uuid.uuid4()),'pedido_id':p['_id'],'secuencia':p['version'],'estado_anterior':old,'estado_nuevo':p['estado_actual'],'fecha_evento':now()}
def distribution(n,k,strategy,skew=True):
    rng=random.Random(42); counts=[0]*k; recent=[0]*k
    for i in range(n):
        city=rng.choices(range(3),weights=[55,30,15] if skew else [1,1,1])[0]
        if strategy=='Hash': j=int.from_bytes(hashlib.sha256(str(i).encode()).digest()[:8],'big')%k
        elif strategy=='Ciudad': j=city%k
        else: j=min(k-1,i*k//n)
        counts[j]+=1
        if i>=n*0.9: recent[j]+=1
    return counts,recent

def cv(values): return 100*statistics.pstdev(values)/statistics.mean(values) if sum(values) else 0

def capacity(daily,shards,replicas,overhead,reserve):
    raw=daily*365*5120/1e9
    return raw,raw/shards,raw*replicas,raw*(1+overhead/100)/(1-reserve/100)*replicas
