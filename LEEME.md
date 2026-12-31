# Sistema de ferretería

    pip install -r requirements.txt
    export ADMIN_PASSWORD="tu-clave"      # PowerShell: $env:ADMIN_PASSWORD="tu-clave"
    python app.py                          # http://127.0.0.1:5000

Usa SQLite por defecto. Para Neon define DATABASE_URL (una base nueva) y SECRET_KEY.
Precios sin IVA. Configura la retención en Contabilidad (empieza en 0).
Un contador debe validar las cuentas y asientos antes de usarlo con datos reales.

## Desplegar en Render con Neon
1. En Neon crea una base de datos nueva y copia la cadena de conexión.
2. Sube esta carpeta a un repositorio de GitHub.
3. En Render: New > Web Service, elige el repositorio.
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn app:app`
4. En Environment agrega DATABASE_URL (la de Neon), ADMIN_PASSWORD y SECRET_KEY (texto largo y aleatorio).
