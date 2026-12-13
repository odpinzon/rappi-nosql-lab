import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import analytics as a
COLOR=['#FF441F']
def download(df,name):
    st.download_button('Exportar '+name,df.to_csv(index=False).encode('utf-8-sig'),name+'.csv','text/csv',key='analytics_'+name)
def fmt(v,suffix='',digits=2):
    return '—' if v is None else f'{v:,.{digits}f}'+suffix

def history():
    st.header('Analítica histórica'); st.caption('Datos sintéticos históricos · No son operaciones reales de Rappi. Fuente: Gold / NB08. No son datos en vivo.')
    label=st.selectbox('Lote histórico',list(a.LOTS)); d=a.load(a.LOTS[label]); dates=d['demanda_diaria'].fecha
    start,end=dates.min().date(),dates.max().date()
    c1,c2=st.columns(2)
    lo=c1.date_input('Desde',start,min_value=start,max_value=end,key='lo_'+label)
    hi=c2.date_input('Hasta',end,min_value=start,max_value=end,key='hi_'+label)
    if lo>hi: st.warning('La fecha inicial debe preceder a la final.'); return
    d=a.period(d,lo,hi); s=a.summarize(d)
    cols=st.columns(4)
    for col,title,val in zip(cols,['Pedidos','Valor promedio COP','Entrega media','Cancelación'],[fmt(s['pedidos'],digits=0),fmt(s['valor_promedio_cop']),fmt(s['tiempo_promedio_minutos'],' min'),fmt(s['tasa_cancelacion_pct'],'%')]): col.metric(title,val)
    st.caption('Periodo por fecha de creación del pedido (UTC). Valor de productos, no ingresos. Entrega: solo entregados; cancelación: sobre todos los pedidos del periodo.')
    if not s['pedidos']: st.info('No hay pedidos en este periodo.'); return
    st.plotly_chart(px.line(d['demanda_diaria'],x='fecha',y='pedidos',title='Demanda diaria',color_discrete_sequence=COLOR),use_container_width=True)
    city=d['demanda_ciudad'].groupby('ciudad',as_index=False).pedidos.sum().sort_values('pedidos',ascending=False)
    st.plotly_chart(px.bar(city,x='ciudad',y='pedidos',title='Demanda por ciudad',color_discrete_sequence=COLOR),use_container_width=True)
    cat=d['valor_categoria'].groupby('categoria',as_index=False)[['pedidos','suma_valor_cop']].sum(); cat['promedio_cop']=cat.suma_valor_cop/cat.pedidos
    st.plotly_chart(px.bar(cat,x='categoria',y='promedio_cop',title='Valor promedio por categoría (COP)',color_discrete_sequence=COLOR),use_container_width=True)
    for k,y,title in [('entrega','promedio_minutos','Tiempo medio de entrega (min)'),('cancelacion','tasa_pct','Tasa diaria de cancelación (%)')]:
        st.plotly_chart(px.line(d[k],x='fecha',y=y,title=title,color_discrete_sequence=COLOR),use_container_width=True)
    st.subheader('Exportación del periodo'); download(pd.DataFrame([dict(lote=a.LOTS[label],desde=str(lo),hasta=str(hi),**s)]),'resumen_periodo')
    for k,df in d.items(): download(df,k)

def experiments(m):
    st.header('Data Lake y Big Data'); st.caption('Resultados experimentales reproducidos desde NB05–NB08. No son mediciones en vivo.')
    e=json.loads((a.ROOT/'experimentos.json').read_text()); v=json.loads((Path(__file__).parent/'validacion_nb08.json').read_text())
    st.markdown('**Flujo académico:** MongoDB Atlas → Bronze (JSON Lines) → PySpark → Silver (Parquet) → Gold (Parquet) → CSV/JSON → Streamlit. El lote mixto se genera directamente en Colab.')
    st.caption('Google Drive conserva el Data Lake; GitHub solo contiene agregados. Spark local[2], sin clúster distribuido ni sharding real.')
    st.subheader('Almacenamiento por lote'); sizes=pd.DataFrame([dict(lote=k,**{c:b/1e6 for c,b in x['bytes'].items()}) for k,x in v['lotes'].items()]); st.dataframe(sizes,hide_index=True); st.caption('MB decimales, sin auxiliares.'); download(sizes,'capas_mb')
    n=e['NB06']; st.metric('Reducción JSON Lines → Parquet',fmt(n['reduccion_pct'],'%')); st.caption('Comparación de datos equivalentes, JSON sin compresión frente a Parquet Snappy; no representa ahorro total del Data Lake.')
    formats=pd.DataFrame([dict(coleccion=k,**x) for k,x in n['comparacion_equivalente'].items()]); st.dataframe(formats,hide_index=True); download(formats,'formatos')
    st.subheader('Procesamiento de volúmenes crecientes'); sc=pd.DataFrame(e['NB07']['escenarios']); cols=['pedidos','eventos','documentos','mediana_segundos','registros_por_segundo']; st.dataframe(sc[cols],hide_index=True); st.plotly_chart(px.line(sc,x='documentos',y='mediana_segundos',markers=True,color_discrete_sequence=COLOR),use_container_width=True); download(sc[cols],'procesamiento')
    st.caption('Una ejecución de calentamiento y tres medidas; excluye generación, validación posterior y publicación Drive.')
    st.subheader('Particionamiento temporal'); p=pd.DataFrame([dict(configuracion=k,**{f:x[f] for f in ['mediana_segundos','bytes','archivos_totales','archivos_candidatos']}) for k,x in e['NB07']['particionamiento'].items()]); st.dataframe(p,hide_index=True); download(p,'particionamiento'); st.info('La poda de particiones redujo los archivos candidatos, pero no mejoró la mediana de tiempo en esta consulta. No equivale a bytes realmente leídos.')
    with st.expander('Planes de ejecución'):
        for k,x in e['NB07']['particionamiento'].items(): st.write(k); st.code(x['plan'])
    st.subheader('Validación NB08'); st.dataframe(pd.DataFrame([dict(lote=k,indicador=i,**r) for k,x in v['lotes'].items() for i,r in x['indicadores'].items()]),hide_index=True); st.write('Criterios de aceptación al cierre de NB08'); st.json(v['criterios']); st.caption('CA07 y CA08 requieren pruebas de despliegue y revisión final.'); st.success(f"Integridad comprobada de {len(m['archivos'])} recursos del manifiesto.")
    st.download_button('Descargar evidencia NB08',json.dumps(v,ensure_ascii=False,indent=2),'NB08.json','application/json')

def render(page):
    try:
        m=a.verify()
        if page=='Analítica histórica': history()
        else: experiments(m)
    except (OSError,ValueError,KeyError,AssertionError) as exc:
        st.error('No se pudieron validar o leer los recursos analíticos. Revisa los archivos publicados. '+type(exc).__name__)
