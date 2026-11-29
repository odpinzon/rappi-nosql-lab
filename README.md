# Rappi NoSQL Lab v1.0 — base funcional académica

1. Crear un repositorio GitHub y subir el contenido de esta carpeta (incluida `.streamlit`). No subir secretos.
2. Crear un clúster gratuito en MongoDB Atlas, un usuario de base de datos con permisos sobre `rappi_lab` (incluyendo creación de colecciones e índices y collMod), y configurar Network Access. Si el alojamiento no permite IP fija, permitir acceso desde cualquier IP implica exposición de red: usar exclusivamente un clúster académico aislado, contraseña robusta y permisos mínimos; retirar acceso al terminar.
3. En Streamlit Community Cloud crear una app desde el repositorio, archivo `app.py`. En Advanced settings > Secrets copiar el contenido de `.streamlit/secrets.example.toml` y reemplazar ambos valores. No compartir URI ni contraseña.
4. Abrir la app, introducir contraseña administrativa, entrar a Gestión de pedidos y pulsar Inicializar esquema e índices. Crear pedidos sintéticos y probar transiciones. Si falla collMod o una transacción, comprobar permisos y restricciones del clúster; no desactivar integridad silenciosamente.
5. Usar Validación para exportar mediciones e índices. Los simuladores funcionan incluso sin Atlas.

## Límites
Versión inicial: un producto por pedido desde interfaz, catálogos de demostración, sin generador masivo persistente, sin autenticación multiusuario, sin notebook Colab ni suite de integración completa. El límite de 10.000 es una comprobación simple, no un límite atómico bajo concurrencia. Los simuladores no implementan sharding ni failover reales. No se ha probado contra Atlas ni desplegado. El acceso administrativo mediante secreto compartido es exclusivamente académico; no usar en producción. La interfaz no admite edición de campos arbitrarios ni consultas libres. No usar datos reales.
