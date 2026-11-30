import streamlit as st
import pandas as pd
import plotly.express as px
import hmac,time,statistics
from bson import json_util
from lab import *
import db as store
st.set_page_config(page_title='Rappi NoSQL Lab',page_icon='📦',layout='wide')
st.title('Rappi NoSQL Lab · v1.1')
st.caption('Proyecto académico independiente · Datos exclusivamente sintéticos')
page=st.sidebar.radio('Módulos',['Dashboard','Gestión de pedidos','Explorador NoSQL','Capacidad','Sharding','Replicación','Validación'])
@st.cache_resource
def connection(uri): return store.connect(uri)
admin=False
with st.sidebar.expander('Administración'):
    password=st.text_input('Contraseña',type='password')
    expected=st.secrets.get('ADMIN_PASSWORD','')
    admin=bool(expected and hmac.compare_digest(password,expected))
    st.caption('Escrituras habilitadas' if admin else 'Solo lectura')
db=None
try:
    uri=st.secrets.get('MONGODB_URI','')
    if uri: db=connection(uri).get_database('rappi_lab')
except Exception: st.sidebar.warning('No se pudo conectar a Atlas. Revisa configuración.')
if page=='Capacidad':
    st.header('Proyección teórica de almacenamiento'); daily=st.selectbox('Pedidos diarios',[10000,50000,100000]); k=st.slider('Shards',2,6,3); r=st.selectbox('Copias',[3,5]); o=st.slider('Margen índices (%)',0,50,25); f=st.slider('Espacio libre (%)',0,50,30)
    for label,v in zip(['Bruto anual','Por shard','Con replicación','Provisionado total'],capacity(daily,k,r,o,f)): st.metric(label,f'{v:,.2f} GB')
    st.caption('365 días, 2 KiB por pedido y seis eventos de 0,5 KiB. Sin compresión ni backups.')
elif page=='Sharding':
    st.header('Simulación de particionamiento'); n=st.selectbox('Pedidos',[10000,50000,100000]); k=st.selectbox('Shards',[2,3,4,6]); skew=st.checkbox('Demanda concentrada',True); strategy=st.selectbox('Estrategia',['ID por rango','Ciudad','Fecha por rango','Hash']); a,b=distribution(n,k,strategy,skew)
    df=pd.DataFrame({'Shard':[str(i+1) for i in range(k)],'Acumulados':a,'Recientes':b}); st.plotly_chart(px.bar(df,x='Shard',y=['Acumulados','Recientes'],barmode='group',color_discrete_sequence=['#FF441F','#FFAB99'])); st.metric('CV acumulado',f'{cv(a):.2f}%'); st.metric('CV reciente',f'{cv(b):.2f}%'); st.download_button('Exportar CSV',df.to_csv(index=False),'sharding.csv'); st.caption('Rangos estáticos correlacionados con tiempo; hash SHA-256 módulo N, no algoritmo MongoDB. Último 10% de inserciones.')
elif page=='Replicación':
    st.header('Simulación de disponibilidad'); active=[st.checkbox(f'Nodo {x} conectado',True) for x in 'ABC']; count=sum(active); st.metric('Miembros disponibles',f'{count}/3'); st.write('Mayoría requerida: 2'); primary=next((x for x,v in zip('ABC',active) if v),None) if count>=2 else None
    st.write('Primario ilustrativo:',primary or 'Ninguno'); st.write('Escrituras mayoritarias:', 'Posibles tras elección' if primary else 'Suspendidas'); st.caption('Supone nodos elegibles y sincronizados. No mide RTO ni reproduce elecciones reales.')
elif db is None:
    st.info('Configura MONGODB_URI en Secrets para habilitar los módulos reales. Los simuladores funcionan sin conexión.')
else:
    try:
        if page=='Dashboard':
            cols=st.columns(4)
            cols[0].metric('Pedidos',db.pedidos.count_documents({})); cols[1].metric('Eventos',db.eventos_pedido.count_documents({}))
            stats=list(db.pedidos.aggregate([{'$group':{'_id':None,'promedio':{'$avg':'$valor_total'}}}]))
            cols[2].metric('Valor medio COP',f"{stats[0]['promedio']:,.0f}" if stats else '—')
            delivered=list(db.pedidos.aggregate([{'$match':{'estado_actual':'ENTREGADO','fecha_actualizacion':{'$type':'date'}}},{'$group':{'_id':None,'minutos':{'$avg':{'$divide':[{'$subtract':['$fecha_actualizacion','$fecha_creacion']},60000]}}}}]))
            cols[3].metric('Entrega media (min)',f"{delivered[0]['minutos']:.1f}" if delivered else '—')
            st.caption('Tiempo de entrega calculado únicamente para documentos con fecha de actualización disponible.')
            for field in ['estado_actual','ciudad','categoria']:
                rows=list(db.pedidos.aggregate([{'$group':{'_id':'$'+field,'total':{'$sum':1}}}]))
                if rows:
                    df=pd.DataFrame(rows); st.plotly_chart(px.bar(df,x='_id',y='total',title=field,color_discrete_sequence=['#FF441F']),key=field); st.download_button('Exportar '+field,df.to_csv(index=False),field+'.csv',key='dl'+field)
        elif page=='Gestión de pedidos':
            if admin:
                if st.button('Inicializar esquema e índices'): store.setup(db); st.success('Inicialización completada')
                city=st.selectbox('Ciudad',CITIES); cat=st.selectbox('Categoría',CATEGORIES)
                count=st.number_input('Número de productos',1,100,2)
                with st.form('create'):
                    products=[]
                    for i in range(count):
                        c1,c2,c3=st.columns(3)
                        name=c1.text_input('Producto sintético',f'Producto {i+1}',key=f'name{i}')
                        qty=c2.number_input('Cantidad',1,100,1,key=f'qty{i}')
                        price=c3.number_input('Valor unitario COP',0,10000000,15000,key=f'price{i}')
                        products.append(dict(producto_id=f'P{i+1}',nombre=name,cantidad=int(qty),precio_unitario=int(price)))
                    if st.form_submit_button('Crear pedido'):
                        if db.pedidos.count_documents({})>=10000: st.warning('Límite académico alcanzado')
                        else: store.create(db,multi_order(city,cat,products)); st.success('Pedido creado')
                with st.expander('Generación de datos sintéticos'):
                    n=st.selectbox('Cantidad del lote',[100,1000,5000,10000]); seed=st.number_input('Semilla',0,2147483647,42); skew=st.checkbox('Demanda concentrada',True); profile=st.selectbox('Perfil',['Mixto','Todos entregados','En proceso'])
                    st.caption('Agrega datos sin borrar los existentes. Repetir parámetros omite pedidos ya presentes. Límite total: 10.000.')
                    if st.button('Generar lote'):
                        bar=st.progress(0.0); added=store.generate(db,n,int(seed),skew,profile,bar.progress); st.success(f'{added} pedidos nuevos')
            ids=[p['_id'] for p in db.pedidos.find({}, {'_id':1}).sort('fecha_creacion',-1).limit(100)]
            lookup=st.text_input('Buscar identificador exacto')
            if lookup and db.pedidos.find_one({'_id':lookup}): ids=[lookup]+[x for x in ids if x!=lookup]
            if ids:
                pid=st.selectbox('Pedidos',ids); p=db.pedidos.find_one({'_id':pid}); st.code(json_util.dumps(p,indent=2),language='json'); st.code(json_util.dumps(list(db.eventos_pedido.find({'pedido_id':pid}).sort('secuencia',1)),indent=2),language='json')
                if admin:
                    if p['estado_actual']=='CREADO':
                        with st.form('edit'):
                            edited=[]
                            for i,item in enumerate(p['productos']):
                                name=st.text_input('Producto',item['nombre'],key=f'en{i}'); qty=st.number_input('Cantidad',1,100,int(item['cantidad']),key=f'eq{i}'); price=st.number_input('Precio COP',0,10000000,int(item['precio_unitario']),key=f'ep{i}'); edited.append(dict(nombre=name,cantidad=int(qty),precio_unitario=int(price),producto_id=f'P{i+1}'))
                            if st.form_submit_button('Guardar edición'): store.edit(db,p,edited); st.rerun()
                    choices=STATES[p['estado_actual']]
                    if choices:
                        new=st.selectbox('Nuevo estado',choices)
                        if st.button('Actualizar'): store.transition(db,p,new); st.rerun()
                    if st.checkbox('Confirmar eliminación del pedido sintético') and st.button('Eliminar'): store.delete(db,p); st.rerun()
        elif page=='Explorador NoSQL':
            name=st.selectbox('Colección',['pedidos','eventos_pedido','clientes','comercios']); col=db[name]; st.code(json_util.dumps(list(col.find().limit(10)),indent=2),language='json'); st.write('Índices'); st.json(json_util.loads(json_util.dumps(col.index_information())))
            if name=='pedidos':
                city=st.selectbox('Filtrar por ciudad',CITIES); rows=list(col.find({'ciudad':city}).sort('fecha_creacion',-1).limit(50)); data=json_util.dumps(rows,indent=2); st.code(data,language='json'); st.download_button('Exportar consulta JSON',data,'consulta.json')
                agg=list(col.aggregate([{'$group':{'_id':'$categoria','pedidos':{'$sum':1},'valor':{'$sum':'$valor_total'}}}])); st.dataframe(agg); st.download_button('Exportar agregación',pd.DataFrame(agg).to_csv(index=False),'agregacion.csv')
        elif page=='Validación':
            st.header('Mediciones reales bajo demanda'); st.caption('No constituye una prueba de carga ni de sharding real.')
            for key in ['latencia','indices']:
                if key in st.session_state: st.download_button('Descargar último '+key,st.session_state[key],key+'.csv',key='saved'+key)
            p=db.pedidos.find_one()
            if p and admin and st.button('Medir 30 lecturas puntuales'):
                times=[]
                for _ in range(30):
                    start=time.perf_counter(); result=db.pedidos.find_one({'_id':p['_id']}); times.append((time.perf_counter()-start)*1000)
                    if result is None: raise ValueError('Pedido no encontrado')
                df=pd.DataFrame({'ms':times}); st.write({'media_ms':statistics.mean(times),'mediana_ms':statistics.median(times),'p95_ms':float(df.ms.quantile(.95))}); st.session_state['latencia']=df.to_csv(index=False); st.download_button('Exportar mediciones',st.session_state['latencia'],'latencia.csv')
            if p and admin and st.button('Comparar índice de ciudad con escaneo'):
                query={'ciudad':p['ciudad']}; results=[]
                for hint in ['$natural','ciudad_1_estado_actual_1_fecha_creacion_-1']:
                    h={'$natural':1} if hint=='$natural' else hint
                    e=db.command('explain',{'find':'pedidos','filter':query,'hint':h},verbosity='executionStats')['executionStats']; results.append({'plan':hint,'documentos_examinados':e['totalDocsExamined'],'claves_examinadas':e['totalKeysExamined'],'devueltos':e['nReturned']})
                df=pd.DataFrame(results); st.dataframe(df); st.session_state['indices']=df.to_csv(index=False); st.download_button('Exportar comparación',st.session_state['indices'],'indices.csv')
    except Exception as exc: st.error('Operación no completada. Revisa permisos, esquema y conexión. Tipo: '+type(exc).__name__)
