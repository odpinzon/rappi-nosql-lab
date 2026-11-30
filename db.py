from pymongo import MongoClient, ASCENDING, ReturnDocument
from pymongo.write_concern import WriteConcern
from pymongo.read_concern import ReadConcern
from lab import order,event,STATES,now

def connect(uri):
    c=MongoClient(uri,serverSelectionTimeoutMS=5000,tz_aware=True)
    c.admin.command('ping'); return c

def setup(db):
    schemas={'pedidos':{'required':['_id','productos','estado_actual','version','valor_total','fecha_creacion'],'properties':{'estado_actual':{'enum':list(STATES)},'version':{'bsonType':'int','minimum':1},'productos':{'bsonType':'array','minItems':1,'maxItems':100,'items':{'bsonType':'object','required':['nombre','cantidad','precio_unitario'],'properties':{'nombre':{'bsonType':'string','minLength':1},'cantidad':{'bsonType':'int','minimum':1},'precio_unitario':{'bsonType':['int','long'],'minimum':0}}}},'valor_total':{'bsonType':['int','long'],'minimum':0}}},'eventos_pedido':{'required':['pedido_id','secuencia','estado_nuevo'],'properties':{'secuencia':{'bsonType':'int','minimum':1},'estado_nuevo':{'enum':list(STATES)}}}}
    for name,schema in schemas.items():
        validator={'$jsonSchema':{'bsonType':'object',**schema}}
        if name not in db.list_collection_names(): db.create_collection(name,validator=validator)
        else: db.command('collMod',name,validator=validator)
    db.eventos_pedido.create_index([('pedido_id',1),('secuencia',1)],unique=True)
    db.pedidos.create_index([('ciudad',1),('estado_actual',1),('fecha_creacion',-1)])
    for keys in [[('ciudad',1),('fecha_creacion',-1)],[('comercio_id',1),('estado_actual',1),('fecha_creacion',-1)],[('estado_actual',1),('fecha_creacion',-1)],[('cliente_id',1),('fecha_creacion',-1)]]: db.pedidos.create_index(keys)
    db.clientes.update_one({'_id':'CLI-DEMO'},{'$set':{'nombre':'Cliente sintético'}},upsert=True)
    db.comercios.update_one({'_id':'COM-DEMO'},{'$set':{'nombre':'Comercio sintético'}},upsert=True)

def transaction(db,fn):
    with db.client.start_session() as s: return s.with_transaction(fn,read_concern=ReadConcern('snapshot'),write_concern=WriteConcern('majority'))

def create(db,p):
    def op(s):
        db.pedidos.insert_one(p,session=s); db.eventos_pedido.insert_one(event(p),session=s)
    transaction(db,op)

def transition(db,p,new):
    if new not in STATES[p['estado_actual']]: raise ValueError('Transición inválida')
    def op(s):
        updated=db.pedidos.find_one_and_update({'_id':p['_id'],'version':p['version']},{'$set':{'estado_actual':new,'fecha_actualizacion':now()},'$inc':{'version':1}},return_document=ReturnDocument.AFTER,session=s)
        if not updated: raise ValueError('Conflicto de versión')
        db.eventos_pedido.insert_one(event(updated,p['estado_actual']),session=s)
    transaction(db,op)

def delete(db,p):
    def op(s):
        if not db.pedidos.delete_one({'_id':p['_id'],'version':p['version']},session=s).deleted_count: raise ValueError('Conflicto de versión')
        db.eventos_pedido.delete_many({'pedido_id':p['_id']},session=s)
    transaction(db,op)

def edit(db,p,products):
    from lab import multi_order
    if p['estado_actual']!='CREADO': raise ValueError('Solo pedidos creados')
    validated=multi_order(p['ciudad'],p['categoria'],products)
    def op(s):
        updated=db.pedidos.find_one_and_update({'_id':p['_id'],'version':p['version'],'estado_actual':'CREADO'},{'$set':{'productos':products,'valor_total':validated['valor_total'],'fecha_actualizacion':now()},'$inc':{'version':1}},return_document=ReturnDocument.AFTER,session=s)
        if not updated: raise ValueError('Conflicto de versión')
        db.eventos_pedido.insert_one(event(updated,'CREADO','EDICION'),session=s)
    transaction(db,op)

def generate(db,n,seed,skew,profile,progress=lambda x:None):
    from lab import synthetic
    from pymongo import UpdateOne
    batch=f'{seed}:{n}:{skew}:{profile}'
    existing=db.pedidos.count_documents({'lote':batch})
    if db.pedidos.count_documents({})+n-existing>10000: raise ValueError('Límite de 10000 pedidos; el pedido previo también cuenta')
    created=0
    def flush(rows):
        def op(s):
            ids=[p['_id'] for p,e in rows]; present={p['_id'] for p in db.pedidos.find({'_id':{'$in':ids}},{'_id':1},session=s)}
            fresh=[(p,e) for p,e in rows if p['_id'] not in present]
            if not fresh:return 0
            for name,key,fields in [('clientes','cliente_id',lambda p:{'nombre_ficticio':'Cliente sintético','ciudad':p['ciudad'],'fecha_registro':p['fecha_creacion']}),('comercios','comercio_id',lambda p:{'nombre':'Comercio sintético','ciudad':p['ciudad'],'categoria':p['categoria']})]:
                unique={p[key]:fields(p) for p,e in fresh}
                db[name].bulk_write([UpdateOne({'_id':k},{'$setOnInsert':v},upsert=True) for k,v in unique.items()],session=s)
            db.pedidos.insert_many([p for p,e in fresh],session=s)
            db.eventos_pedido.insert_many([v for p,e in fresh for v in e],session=s)
            return len(fresh)
        return transaction(db,op)
    rows=[]
    for i,row in enumerate(synthetic(n,seed,skew,profile),1):
        rows.append(row)
        if len(rows)==100 or i==n:
            created+=flush(rows); rows=[]; progress(i/n)
    return created
