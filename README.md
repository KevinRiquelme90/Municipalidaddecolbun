# Sistema Municipal de Permisos de Circulación

Continuación de la aplicación web de la Municipalidad de Colbún de la Evaluación 2. La solución conserva las páginas institucionales Angular y agrega una compra de permisos conectada a FastAPI, PostgreSQL y una aplicación Ionic Angular de consulta.

## Arquitectura

- **Angular web**: sitio municipal, búsqueda de clientes, selección de varios vehículos, cotización, compra, cuotas, comprobantes e interfaz administrativa.
- **Ionic Angular móvil**: búsqueda de contribuyentes, consulta de vehículos y estados, saldos, pagos y descarga de comprobantes desde la misma API.
- **FastAPI**: validaciones, cálculo de cotizaciones, compra y pago transaccionales, generación PDF, logs y administración restringida de tarifas y cargos.
- **SQLAlchemy + PostgreSQL**: clientes, vehículos, tarifas, historial de tarifas, cargos, cotizaciones, compras, detalle, permisos por período, cuotas y pagos.

El repositorio recibido contenía una aplicación Angular de Evaluación 2; no incluía un backend, una base SQL ni una aplicación Ionic. Se conservan sus secciones municipales y se reemplazó la persistencia de negocio en `localStorage` por la API. No se encontró un sistema de autenticación de Evaluación 2 para integrar.

## Requisitos

- Node.js 20.19+ y npm 10+.
- Python 3.12+ para desarrollo local del backend.
- PostgreSQL 16 o Docker Desktop con Docker Compose.

Las versiones web se mantienen en `package-lock.json`. Las dependencias del backend se fijan en `backend/requirements.txt`; `backend/requirements-dev.txt` añade pytest y httpx. La aplicación móvil usa Ionic Angular 9 junto al Angular 21 del proyecto.

## Inicio rápido con Docker

1. Inicia Docker Desktop.
2. Desde la raíz del repositorio, ejecuta:

   ```powershell
   docker compose up --build -d
   ```

3. Inicia los clientes en dos terminales:

   ```powershell
   npm ci
   npm start
   ```

   ```powershell
   npm run start:mobile
   ```

4. Abre la web en `http://localhost:4200`, la aplicación móvil en `http://localhost:8100` y Swagger en `http://localhost:8000/docs`.

Compose inicia PostgreSQL, aplica la migración inicial y carga los datos demo de forma idempotente. El volumen `municipalidad-data` conserva los datos entre reinicios. `docker compose down` detiene los servicios y conserva el volumen.

La base usa valores ficticios para desarrollo académico. La clave de administración por defecto es `demo-admin-key-change-before-deployment`; cámbiala antes de cualquier despliegue y configura `WEB_ORIGINS` con los orígenes permitidos. No publiques el servicio con los valores demo.

## Inicio local del backend

1. Crea un entorno virtual y copia la configuración de ejemplo:

   ```powershell
   python -m venv backend/.venv
   Copy-Item backend/.env.example backend/.env
   backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
   ```

2. Configura `DATABASE_URL` en `backend/.env` para una instancia PostgreSQL disponible.
3. Desde la carpeta `backend`, ejecuta:

   ```powershell
   .venv/Scripts/python -m alembic upgrade head
   .venv/Scripts/python -m app.seed
   .venv/Scripts/python -m uvicorn app.main:app --reload
   ```

La API queda en `http://localhost:8000`. La carga demo no borra ni recrea registros existentes.

## Clientes y datos de prueba

La carga demo crea dos clientes de ejemplo. María Elena Ruiz (`11.111.111-1`) tiene tres vehículos: `ABCD12`, `LMNO34` y `PQRS56`. Javier Soto (`22.222.222-2`) tiene `EFGH78`. Los nombres y correos `.example.test` son datos ficticios; no hay cuentas ni contraseñas porque la Evaluación 2 recibida no tenía autenticación.

Se cargan las municipalidades de Colbún y Linares, tarifas 2026 para Sedan, SUV y Pickup, un cargo activo y un cargo inactivo. Solo el cargo activo se incluye en la cotización. El período puede cambiarse mediante `PERMIT_PERIOD` en el entorno del backend.

La administración está en `/admin/tarifas`. Usa la clave de desarrollo indicada arriba. El navegador la conserva solo mientras la escribes en el formulario y la envía en `X-Admin-Key`; esta clave es una protección académica local, no un sistema de identidad municipal.

## Casos para demostrar

1. En `/permiso-circulacion`, busca a María por RUT o nombre y revisa sus tres vehículos.
2. Selecciona `ABCD12` y `LMNO34`, pulsa **Cotizar selección** y revisa el desglose por vehículo y total.
3. Elige pago completo o dos cuotas. La primera cuota se registra en la misma transacción que confirma la compra.
4. Para pagar la segunda cuota, vuelve a buscar al cliente; usa el botón de cuota pendiente en **Compras y saldos**.
5. Intenta cotizar otra vez un vehículo comprado para el mismo período: la API rechaza el duplicado.
6. Abre **Historial** y entra al comprobante de cada pago. El botón PDF descarga un archivo generado por FastAPI desde la compra y pago persistidos.
7. En `/admin/tarifas`, edita una tarifa, crea un cargo o activa/desactiva uno existente. El historial de tarifa conserva el valor anterior y las compras mantienen sus propios importes históricos.
8. Abre la aplicación Ionic en el puerto 8100 y busca el mismo cliente; consulta vehículos, saldos, pagos y PDF desde los mismos datos.

Los pagos son operaciones de demostración registradas en base de datos. No hay pasarela bancaria ni transferencia de dinero real.

## API principal

| Método | Ruta | Uso |
| --- | --- | --- |
| GET | `/health` | Estado de la API y conexión a la base |
| GET | `/municipalities` | Municipalidades configuradas |
| GET | `/clients?q=` | Buscar por RUT, nombre o correo |
| GET | `/clients/{id}/vehicles?period=2026` | Vehículos y estado del permiso |
| GET | `/tariffs` / `/tariffs/history` | Tarifas y su historial |
| GET | `/surcharges` | Cargos vigentes y no vigentes |
| POST | `/quotes` | Cotizar vehículos del mismo cliente y municipalidad |
| POST | `/purchases` | Confirmar compra y primer pago |
| GET | `/purchases?client_id=` | Historial de compras |
| POST | `/purchases/{id}/payments` | Pagar la cuota pendiente |
| GET | `/receipts/{payment_id}` | Comprobante desde datos persistidos |
| GET | `/receipts/{payment_id}/pdf` | Descargar PDF |
| POST/PUT | `/admin/tariffs`, `/admin/surcharges` | Administrar valores con `X-Admin-Key` |

FastAPI publica los contratos completos y códigos de respuesta en `/docs` y `/openapi.json`. Las solicitudes de escritura usan `snake_case`; las respuestas de negocio usan `camelCase`.

## Aplicación móvil

La aplicación Ionic está en `mobile/` y se compila como un proyecto Angular independiente dentro del mismo workspace:

```powershell
npm run build:mobile
npm run start:mobile
```

La vista móvil consulta la misma API. Para usarla desde un teléfono físico, cambia el valor por defecto en `src/app/services/api-url.token.ts` a la dirección LAN de la computadora y añade el origen del teléfono a `WEB_ORIGINS`. Para un emulador Android, el host habitual del equipo es `10.0.2.2`. No se configuró una envoltura nativa Capacitor ni se probó en Android/iOS.

## Variables de entorno

`backend/.env.example` documenta las variables:

- `DATABASE_URL`: URL SQLAlchemy de PostgreSQL.
- `ADMIN_API_KEY`: clave para operaciones administrativas.
- `WEB_ORIGINS`: lista separada por coma de orígenes CORS autorizados.
- `PERMIT_PERIOD`: período usado por las consultas de vehículos.

Los `.env` reales se excluyen del ZIP y de Git.

## Pruebas

Frontend:

```powershell
npm test -- --watch=false
npm run build
npm run build:mobile
```

Backend:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
backend/.venv/Scripts/python -m pytest backend/tests -q
```

Las pruebas API automatizadas usan SQLite temporal para verificar contratos, importes, transacciones, duplicados, permisos de administración, PDF y migración. No sustituyen una ejecución de integración contra PostgreSQL.

## Evidencias

Las capturas recientes de la aplicación en ejecución están en `docs/evidencias/`; muestran el portal de permisos y el mantenedor municipal. Las capturas antiguas de `docs/screenshots/` pertenecen a la Evaluación 2 y no prueban el flujo nuevo. La guía describe qué demuestra cada archivo y cómo reproducir los casos automatizados. El informe final separa evidencia visual, pruebas automatizadas y verificaciones no disponibles.
