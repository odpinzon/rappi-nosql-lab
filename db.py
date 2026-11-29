from pymongo import MongoClient, ASCENDING, ReturnDocument
from pymongo.write_concern import WriteConcern
from pymongo.read_concern import ReadConcern
from lab import order,event,STATES,now

def connect(uri):
    c=MongoClient(uri,serverSelectionTimeoutMS=5000,tz_aware=True)
    c.admin.command('ping'); return c

def setup(db):
    schemas={'pedidos':{'required':['_id','productos','estado_actual','version','valor_total','fecha_creacion'],'properties':{'estado_actual':{'enum':list(STATES)},'version':{'bsonType':'int','minimum':1},'productos':{'bsonType':'array','minItems':1},'valor_total':{'bsonType':['int','long','double'],'minimum':0}}},'eventos_pedido':{'required':['pedido_id','secuencia','estado_nuevo'],'properties':{'secuencia':{'bsonType':'int','minimum':1},'estado_nuevo':{'enum':list(STATES)}}}}
    for name,schema in schemas.items():
        validator={'$jsonSchema':{'bsonType':'object',**schema}}
        if name not in db.list_collection_names(): db.create_collection(name,validator=validator)
        else: db.command('collMod',name,validator=validator)
    db.eventos_pedido.create_index([('pedido_id',1),('secuencia',1)],unique=True)
    db.pedidos.create_index([('ciudad',1),('estado_actual',1),('fecha_creacion',-1)])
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
        updated=db.pedidos.find_one_and_update({'_id':p['_id'],'version':p['version']},{'$set':{'estado_actual':new},'$inc':{'version':1}},return_document=ReturnDocument.AFTER,session=s)
        if not updated: raise ValueError('Conflicto de versión')
        db.eventos_pedido.insert_one(event(updated,p['estado_actual']),session=s)
    transaction(db,op)

def delete(db,p):
    def op(s):
        if not db.pedidos.delete_one({'_id':p['_id'],'version':p['version']},session=s).deleted_count: raise ValueError('Conflicto de versión')
        db.eventos_pedido.delete_many({'pedido_id':p['_id']},session=s)
    transaction(db,op)
