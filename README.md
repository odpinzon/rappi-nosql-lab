# Rappi NoSQL Lab v1.0 — base funcional académica

1. Crear un repositorio GitHub y subir el contenido de esta carpeta (incluida `.streamlit`). No subir secretos.
2. Crear un clúster gratuito en MongoDB Atlas, un usuario de base de datos con permisos sobre `rappi_lab` (incluyendo creación de colecciones e índices y collMod), y configurar Network Access. Si el alojamiento no permite IP fija, permitir acceso desde cualquier IP implica exposición de red: usar exclusivamente un clúster académico aislado, contraseña robusta y permisos mínimos; retirar acceso al terminar.
3. En Streamlit Community Cloud crear una app desde el repositorio, archivo `app.py`. En Advanced settings > Secrets copiar el contenido de `.streamlit/secrets.example.toml` y reemplazar ambos valores. No compartir URI ni contraseña.
4. Abrir la app, introducir contraseña administrativa, entrar a Gestión de pedidos y pulsar Inicializar esquema e índices. Crear pedidos sintéticos y probar transiciones. Si falla collMod o una transacción, comprobar permisos y restricciones del clúster; no desactivar integridad silenciosamente.
5. Usar Validación para exportar mediciones e índices. Los simuladores funcionan incluso sin Atlas.

## Límites
Versión inicial: un producto por pedido desde interfaz, catálogos de demostración, sin generador masivo persistente, sin autenticación multiusuario, sin notebook Colab ni suite de integración completa. El límite de 10.000 es una comprobación simple, no un límite atómico bajo concurrencia. Los simuladores no implementan sharding ni failover reales. No se ha probado contra Atlas ni desplegado. El acceso administrativo mediante secreto compartido es exclusivamente académico; no usar en producción. La interfaz no admite edición de campos arbitrarios ni consultas libres. No usar datos reales.

## Actualización v1.1
Reemplazar app.py, db.py y lab.py en el repositorio existente. Mantener Secrets y URL. Tras el despliegue, entrar como administrador y pulsar Inicializar esquema e índices antes de crear pedidos nuevos. No borra datos. Los pedidos anteriores pueden carecer de fecha_actualizacion y del estado LISTO_PARA_RECOGER en su historial; no se reescriben. Generar primero 100 pedidos, semilla 42, perfil Mixto. Los lotes son aditivos y se confirman en bloques de 100; si hay interrupción, repetir parámetros. No ejecutar generación simultánea desde varias sesiones: el límite total es una comprobación previa, no un bloqueo distribuido. El límite incluye pedidos previos. Para llegar a 10.000 exactos se requiere ajustar el lote o usar una base aislada. No se han ejecutado pruebas contra Atlas desde el entorno de desarrollo.

## Actualización v1.2
Reemplazar app.py y añadir advanced.py y advanced_ui.py en la raíz. No cambia db.py, lab.py, dependencias ni esquemas. No requiere reinicialización. Los laboratorios exportan JSON con parámetros, CSV y gráficos HTML interactivos (sharding). Son modelos educativos, no pruebas de infraestructura. Diagnóstico administrativo muestra código MongoDB sin detalles sensibles.
