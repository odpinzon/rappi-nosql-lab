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

STATES['EN_PREPARACION']=['LISTO_PARA_RECOGER','CANCELADO']
STATES['LISTO_PARA_RECOGER']=['EN_CAMINO']
PATH=['CREADO','CONFIRMADO','EN_PREPARACION','LISTO_PARA_RECOGER','EN_CAMINO','ENTREGADO']
CITIES=['Bogotá','Medellín','Cali','Barranquilla','Bucaramanga']
CATEGORIES=['Restaurante','Supermercado','Farmacia']
DETAILS={'Restaurante':{'instrucciones':'Sin cebolla','cubiertos':False},'Supermercado':{'permite_sustitucion':True,'entrega_programada':False},'Farmacia':{'requiere_refrigeracion':False,'manejo_especial':False}}
from datetime import timedelta

def multi_order(city,category,products, pid=None, created=None):
    if city not in CITIES or category not in CATEGORIES or not 1<=len(products)<=100: raise ValueError('Datos inválidos')
    for p in products:
        if not p['nombre'].strip() or type(p['cantidad']) is not int or p['cantidad']<1 or type(p['precio_unitario']) is not int or p['precio_unitario']<0: raise ValueError('Producto inválido')
    t=created or now()
    return {'_id':pid or str(uuid.uuid4()),'ciudad':city,'categoria':category,'cliente_id':'CLI-DEMO','comercio_id':'COM-DEMO','productos':products,'valor_total':sum(p['cantidad']*p['precio_unitario'] for p in products),'estado_actual':'CREADO','version':1,'fecha_creacion':t,'fecha_actualizacion':t,'moneda':'COP','schema_version':2,'detalle_categoria':dict(DETAILS[category])}

def event(p,old=None,kind=None):
    return {'_id':f"{p['_id']}:{p['version']}",'pedido_id':p['_id'],'secuencia':p['version'],'estado_anterior':old,'estado_nuevo':p['estado_actual'],'fecha_evento':p.get('fecha_actualizacion',now()),'tipo_evento':kind or ('CREACION' if old is None else 'CAMBIO_ESTADO'),'responsable':'LAB'}

def synthetic(n,seed,skew,profile):
    rng=random.Random(seed); base=datetime(2026,11,1,tzinfo=timezone.utc)
    batch=f'{seed}:{n}:{skew}:{profile}'
    for i in range(n):
        city=rng.choices(CITIES,weights=[45,25,15,10,5] if skew else [1]*5)[0]; cat=rng.choice(CATEGORIES)
        pid=str(uuid.uuid5(uuid.NAMESPACE_URL,f'rappi-lab:{batch}:{i}'))
        products=[{'producto_id':f'P{j+1}','nombre':f'{cat} demo {j+1}','cantidad':rng.randint(1,4),'precio_unitario':rng.randrange(3000,50001,1000)} for j in range(rng.randint(1,4))]
        p=multi_order(city,cat,products,pid,base+timedelta(minutes=rng.randrange(40000)))
        p['lote']=batch; p['cliente_id']=f'CLI-{city}-{i%max(1,n//3)}'; p['comercio_id']=f'COM-{city}-{cat}-{i%max(1,n//50)}'
        path=PATH[:] if profile=='Todos entregados' else PATH[:rng.randint(1,5 if profile=='En proceso' else 6)]
        if profile=='Mixto' and rng.random()<.1: path=PATH[:rng.randint(1,3)]+['CANCELADO']
        events=[]; old=None
        for j,state in enumerate(path,1):
            p.update(estado_actual=state,version=j,fecha_actualizacion=p['fecha_creacion']+timedelta(minutes=8*(j-1)))
            events.append(event(p,old)); old=state
        yield p,events
