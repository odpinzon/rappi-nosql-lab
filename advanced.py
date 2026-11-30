"""Reproducible educational models; no MongoDB infrastructure is modified."""
import random, hashlib, statistics
STRATEGIES=['ID por rango','Ciudad','Fecha por rango','Hash']
def simulate(n,k,seed,skew,events):
    rng=random.Random(seed)
    counts={s:[0]*k for s in STRATEGIES}; recent={s:[0]*k for s in STRATEGIES}
    for i in range(n):
        city=rng.choices(range(5),weights=[45,25,15,10,5] if skew else [1]*5)[0]
        r=min(k-1,i*k//n)
        h=int.from_bytes(hashlib.sha256(f'{seed}:{i}'.encode()).digest()[:8],'big')%k
        for s,j in zip(STRATEGIES,[r,city%k,r,h]):
            counts[s][j]+=1
            if i>=n-int(n*.1): recent[s][j]+=1
    rows=[]; metrics=[]
    for s in STRATEGIES:
        a,b=counts[s],recent[s]
        for j in range(k): rows.append(dict(estrategia=s,shard=j+1,pedidos=a[j],documentos_estimados=a[j]*(1+events),recientes=b[j],porcentaje=100*a[j]/n,porcentaje_reciente=100*b[j]/sum(b)))
        metrics.append(dict(estrategia=s,CV_acumulado=100*statistics.pstdev(a)/statistics.mean(a),CV_reciente=100*statistics.pstdev(b)/statistics.mean(b),maximo_pct=100*max(a)/n,maximo_reciente_pct=100*max(b)/sum(b),shards_utilizados=sum(x>0 for x in a),factor_hotspot=max(b)/(sum(b)/k)))
    return rows,metrics

def replica(active,previous='A'):
    eligible=[x for x,v in zip('ABC',active) if v]; majority=len(eligible)>=2
    primary=(previous if previous in eligible else eligible[0]) if majority else None
    return dict(nodos=len(eligible),mayoria=majority,primario=primary or 'Ninguno',eleccion=bool(primary and primary!=previous),escritura_majority=majority,escritura_w1=bool(primary))

def capacity_model(daily,days,events,shards,copies,overhead,reserve):
    raw=daily*days*(2048+512*events)/1e9
    return dict(pedidos=daily*days,eventos=daily*days*events,GB_brutos=raw,GB_por_shard=raw/shards,GB_replicados=raw*copies,GB_provisionados=raw*copies*(1+overhead/100)/(1-reserve/100),GB_por_nodo=raw*(1+overhead/100)/(1-reserve/100)/shards)
