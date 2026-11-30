import streamlit as st
import pandas as pd
import plotly.express as px
import json
from advanced import simulate, replica, capacity_model

def export(data,name):
    st.download_button('Exportar parámetros y resultados JSON',json.dumps(data,ensure_ascii=False,indent=2),name+'.json',mime='application/json',key=name+'json')
def chart(fig,name):
    st.plotly_chart(fig,use_container_width=True)
    st.download_button('Exportar gráfico HTML',fig.to_html(include_plotlyjs=True),name+'.html',mime='text/html',key=name+'html')
def sharding():
    st.header('Laboratorio avanzado de sharding'); st.caption('SIMULACIÓN · No ejecuta sharding en Atlas.')
    n=st.selectbox('Pedidos',[10000,50000,100000]); k=st.selectbox('Shards',[2,3,4,6],index=1); seed=st.number_input('Semilla',0,2147483647,42); skew=st.checkbox('Demanda concentrada',True); events=st.slider('Eventos por pedido (estimación)',1,12,6)
    rows,metrics=simulate(n,k,int(seed),skew,events); df=pd.DataFrame(rows); m=pd.DataFrame(metrics)
    st.dataframe(m.round(2),hide_index=True); st.caption('CV poblacional: desviación estándar / media × 100. Factor hotspot: máximo reciente / media reciente. Último 10% de pedidos.')
    for field,title in [('porcentaje','Distribución acumulada (%)'),('porcentaje_reciente','Último 10% de inserciones (%)')]:
        chart(px.bar(df,x='shard',y=field,color='estrategia',barmode='group',title=title,color_discrete_sequence=['#FF441F','#FF987F','#555555','#A0A0A0']),field)
    st.download_button('Exportar distribución CSV',df.to_csv(index=False),'sharding_distribucion.csv'); st.download_button('Exportar métricas CSV',m.to_csv(index=False),'sharding_metricas.csv')
    st.caption('Rangos estáticos de igual tamaño, ID y fecha perfectamente correlacionados; ciudad asignada por módulo (cinco ciudades, pesos 45/25/15/10/5); SHA-256 módulo N no equivale al hash de MongoDB. Sin balancer ni migraciones. Documentos estimados no representan colocación física conjunta de colecciones.')
    st.subheader('Enrutamiento teórico'); point=st.slider('Consultas puntuales por ID (%)',0,100,70); avg=point/100+(1-point/100)*k; st.metric('Shards consultados en promedio',f'{avg:.2f} de {k}'); st.caption('Supone consultas por igualdad sobre la clave hashed y consultas restantes sin clave de shard; no mide latencia.')
    export(dict(tipo='simulacion',pedidos=n,shards=k,semilla=int(seed),concentrada=skew,eventos=events,consultas_puntuales_pct=point,shards_promedio=avg,distribucion=rows,metricas=metrics),'sharding')
def replication():
    st.header('Laboratorio de replicación'); st.caption('SIMULACIÓN · Tres miembros votantes, elegibles y sincronizados; sin particiones parciales ni medición de tiempos.')
    scenario=st.selectbox('Escenario',['Normal','Pérdida de secundario','Pérdida de primario','Pérdida de mayoría','Todos caídos','Recuperación','Personalizado']); options={'Normal':[1,1,1],'Pérdida de secundario':[1,1,0],'Pérdida de primario':[0,1,1],'Pérdida de mayoría':[1,0,0],'Todos caídos':[0,0,0],'Recuperación':[1,1,1]}
    previous='B' if scenario=='Recuperación' else 'A'
    active=[st.checkbox(f'Nodo {x} disponible',True) for x in 'ABC'] if scenario=='Personalizado' else options[scenario]
    r=replica(active,previous); cols=st.columns(3)
    for c,x,v in zip(cols,'ABC',active): c.metric('Nodo '+x,'Primario' if r['primario']==x else 'Secundario' if v else 'Caído')
    st.write('Mayoría requerida: 2 de 3'); st.write('Elección ilustrativa:', 'Sí' if r['eleccion'] else 'No'); st.write('Escritura majority:', 'Posible' if r['escritura_majority'] else 'Suspendida'); st.write('Escritura w:1:', 'Posible' if r['escritura_w1'] else 'Suspendida')
    st.caption('Estado estable posterior a detección/elección. w:1 confirma en primario; majority requiere mayoría. No garantiza ausencia de pérdida con w:1 ni estima RTO/RPO.')
    table=[dict(escenario=s,**replica(a,'B' if s=='Recuperación' else 'A')) for s,a in options.items()]; st.dataframe(table,hide_index=True); st.download_button('Exportar escenarios CSV',pd.DataFrame(table).to_csv(index=False),'replicacion.csv'); export(dict(tipo='simulacion',escenario=scenario,activos=active,resultado=r,escenarios=table),'replicacion')
def capacity():
    st.header('Estimador avanzado de capacidad'); st.caption('PROYECCIÓN TEÓRICA · GB decimales, tamaños supuestos, sin compresión ni backups.')
    daily=st.selectbox('Pedidos diarios',[1000,10000,50000,100000],index=3); days=st.selectbox('Días',[30,180,365],index=2); events=st.slider('Eventos por pedido',1,12,6); k=st.slider('Shards',1,6,3); copies=st.selectbox('Copias por shard',[1,3,5],index=1); overhead=st.slider('Margen índices y metadatos (%)',0,50,25); reserve=st.slider('Reserva libre (%)',0,50,30); reads=st.slider('Lecturas por pedido',1,30,10); peak=st.slider('Factor pico',1,10,5)
    r=capacity_model(daily,days,events,k,copies,overhead,reserve); r.update(escrituras_pico_s=daily*2*events/86400*peak,lecturas_pico_s=daily*reads/86400*peak)
    for label,value in r.items(): st.metric(label.replace('_',' '),f'{value:,.2f}' if isinstance(value,float) else f'{value:,}')
    st.caption('2 KiB/pedido y 0,5 KiB/evento; 2e escrituras lógicas por pedido; distribución ideal uniforme. No incluye clientes, comercios ni infraestructura auxiliar.')
    export(dict(tipo='proyeccion',diarios=daily,dias=days,eventos=events,shards=k,copias=copies,margen=overhead,reserva=reserve,lecturas=reads,pico=peak,resultados=r),'capacidad')
