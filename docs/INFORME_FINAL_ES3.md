# Informe final — Evaluación Sumativa 3

**Fecha de revisión:** 30 de noviembre de 2026  
**Proyecto:** Sistema Municipal de Permisos de Circulación  
**Resultado técnico estimado:** 36/50 puntos  
**Veredicto:** **LISTO CON OBSERVACIONES**

La puntuación es una estimación técnica aplicando los diez criterios de la pauta. No es una calificación académica garantizada.

## A. Resumen ejecutivo

El repositorio recibido era una aplicación web Angular de la Evaluación 2 con secciones municipales y una simulación de pago guardada en `localStorage`. No contenía un backend, base de datos relacional ni aplicación Ionic. Se conservaron las secciones institucionales Angular y se integraron con una API FastAPI y un nuevo cliente Ionic Angular.

El flujo de compra consulta datos desde SQLAlchemy, cotiza en el backend, conserva importes históricos, crea compras, cuotas y pagos transaccionalmente y genera comprobantes HTML/PDF desde registros persistidos. También se agregaron administración de tarifas/cargos, historial de tarifas, logs, overlay, alertas, seeding y una migración Alembic.

La compilación de producción web y móvil y las pruebas unitarias/integración terminaron correctamente. La prueba real contra PostgreSQL no se pudo ejecutar porque Docker Desktop no estaba disponible. Tampoco se integró autenticación: no existía en el proyecto recibido. La clave administrativa de demostración protege los endpoints del mantenedor, pero no equivale a autenticación por usuario y rol.

## B. Evaluación de los diez criterios

| N.º | Criterio | Estimación | Evidencia y límite principal |
| --- | --- | ---: | --- |
| 1 | Continuidad y arquitectura | **3/5 — Básico** | Se conservan las secciones del sitio Angular y se añaden Ionic, FastAPI y persistencia relacional. El proyecto entregado no contenía los módulos de autenticación, Ionic o backend de E2 que la pauta pide integrar. |
| 2 | Clientes y múltiples vehículos | **4/5 — Competente** | Seed con dos clientes, tres vehículos para María y uno para Javier; GET `/clients` comprobado y prueba API consulta la relación 1:N. Búsqueda web visual no confirmada en esta revisión. |
| 3 | Tarifas y cargos municipales | **4/5 — Competente** | Mantenedor de tarifas y cargos por municipalidad/período, estados activo/inactivo, vigencia e historial de tarifa. Prueba backend comprueba actualización e historial; no se ejecutó una modificación desde la UI en esta revisión. |
| 4 | Compra multivehículo | **4/5 — Competente** | Cotización de varios vehículos, validación de propiedad y precio calculado en backend. Pruebas ejercitan dos vehículos, cargos inactivos y total consolidado. |
| 5 | Pago total y dos cuotas | **4/5 — Competente** | Pruebas cubren pago total, primer pago al crear plan, segunda cuota separada, redondeo impar, saldo, rechazo de monto incorrecto y duplicado. No se probó una carrera concurrente real entre solicitudes. |
| 6 | Boleta, PDF e historial | **4/5 — Competente** | Comprobante consultado desde BD y PDF válido con tipo de contenido y firma `%PDF`; historial de compras/cuotas expuesto. No se hizo lectura visual automatizada del PDF ni captura del flujo desde UI. |
| 7 | API, BD independiente y ORM | **3/5 — Básico** | SQLAlchemy, relaciones, restricciones, Alembic, transacciones y Compose/PostgreSQL configurados. Migración y pruebas funcionaron con SQLite; PostgreSQL no se ejecutó. |
| 8 | Logs, espera y alertas | **3/5 — Básico** | Servicios reutilizables y logging del backend integrados en las solicitudes. Falta evidencia de interfaz que demuestre un flujo exitoso y otro fallido con los tres servicios visibles. |
| 9 | Validaciones, UX y móvil | **3/5 — Básico** | Formularios reactivos, validación de RUT, mensajes y build Ionic funcional. El cliente móvil permite consultas y pagos/compras completos se realizan en Angular web; no se probó dispositivo nativo. No se integró autenticación. |
| 10 | Pruebas y documentación | **4/5 — Competente** | README, guía de demostración, capturas reales, pruebas de flujo crítico y ZIP preparado. La integración PostgreSQL y la evidencia manual completa de los diez criterios faltan. |
|  | **Total estimado** | **36/50** | La pauta fija 30/50 como corte; el puntaje definitivo corresponde al docente. |

## C. Arquitectura final

- **Angular web:** conserva las páginas municipales del sitio y agrega búsqueda, selección múltiple, cotización, compra, cuotas, historial, comprobantes y mantenimiento de valores.
- **Ionic Angular:** aplicación móvil separada dentro del workspace, compilada con `npm run build:mobile`, que consulta la misma API para clientes, vehículos, estados, saldos, pagos e historial.
- **FastAPI:** API REST para búsqueda, tarifas/cargos, cotizaciones, compras, pagos, historial, comprobantes y PDF. Las cotizaciones e importes definitivos se validan en backend.
- **SQLAlchemy:** ORM relacional con PostgreSQL previsto para ejecución normal. Las pruebas usan SQLite temporal.
- **Servicios transversales:** `LogService`, `LoadingService` e `AlertService`; el frontend muestra el overlay durante solicitudes HTTP y centraliza alertas/logs.
- **Despliegue:** `docker-compose.yml` incluye PostgreSQL y API; su arranque no pudo validarse sin Docker Desktop.

El frontend del teléfono debe apuntar a una dirección LAN accesible y a un origen CORS autorizado para operar desde un dispositivo físico.

## D. Modelo de datos

Entidades SQLAlchemy: `Municipality`, `Client`, `Vehicle`, `Tariff`, `TariffHistory`, `Surcharge`, `Quote`, `Purchase`, `PurchaseDetail`, `PermitRecord`, `Installment` y `Payment`.

Las relaciones incluyen municipalidad-cliente/vehículo, cliente-vehículos, compra-detalles, compra-cuotas y cuota-pagos. Las restricciones únicas impiden repetir permiso por vehículo/período, cuota pagada y claves de idempotencia. El detalle de compra conserva los montos usados para que un cambio tarifario posterior no reescriba operaciones existentes. Alembic crea el esquema inicial.

## E. Pruebas ejecutadas

| Comando o verificación | Resultado |
| --- | --- |
| `npm run build` | Aprobado; build web de producción. |
| `npm run build:mobile` | Aprobado; build Ionic de producción. |
| `npm test -- --watch=false` | Aprobado; 2 archivos de prueba, 6 pruebas. |
| `backend/.venv/Scripts/python -m pytest backend/tests -q` | Aprobado; 6 pruebas, 1 advertencia de deprecación de Starlette/httpx. |
| Alembic y carga de datos repetida sobre SQLite | Aprobado; la migración crea las tablas y el seed es idempotente. |
| `GET /clients?q=11.111.111-1` y búsqueda por “María” contra API local | HTTP 200; devuelve María Elena Ruiz desde la base SQLite de demostración. |
| `docker compose ps` / disponibilidad de PostgreSQL | No ejecutado con éxito: Docker Desktop no estaba disponible y el daemon no respondió. |
| Prueba de concurrencia de pagos en PostgreSQL | No ejecutada. Las restricciones/idempotencia se cubren parcialmente en SQLite. |
| Recorrido completo de compra desde navegador y móvil | No demostrado en esta revisión. Se capturaron pantallas reales del portal y del mantenedor; los flujos críticos se verificaron con pruebas API. |

Las pruebas automatizadas cubren clientes y vehículos, cotización de dos vehículos, importes y redondeo, primera y segunda cuota, error de importe, duplicado, propietario incorrecto, permiso ya comprado, pago completo, recibo/PDF, clave administrativa, historial de tarifa y migración.

## F. Casos académicos

- **Dos clientes y flota 1:N:** María Elena Ruiz y Javier Soto están en el seed; María tiene tres vehículos. Verificado por API y prueba automatizada.
- **Tarifas y cargos:** tarifas 2026 para Sedan, SUV y Pickup en Colbún y Linares; un cargo activo y uno inactivo. La pantalla del mantenedor se capturó; la API omite cargos inactivos de la cotización.
- **Compra de dos vehículos:** el backend permite selección conjunta y la prueba suma sus importes. No hay captura de la operación completa hecha desde el navegador.
- **Pago completo y cuotas:** tests cubren compra pagada, primera cuota confirmada junto con compra y pago separado de la segunda con saldo cero.
- **Duplicados:** se rechazan pago repetido y permiso ya adquirido; monto incorrecto también se rechaza. No se realizó un ensayo simultáneo con dos clientes HTTP concurrentes.
- **PDF e historial:** la prueba recibe un PDF con encabezado válido y comprueba cliente/vehículo/total del recibo persistido. La descarga visible desde UI queda para demostración manual.
- **Logs, overlay y alertas:** integrados en el código, pero no hay captura de una operación exitosa y otra fallida demostrando los tres servicios juntos.
- **Web, móvil y API:** API local responde; build de Ionic aprobado y se usa la misma URL/configuración de API. No se verificó sincronización interactiva entre las dos interfaces ni un teléfono físico.

## G. Archivos principales

- `src/app/pages/permiso-compra.*`: búsqueda, selección, cotización, compras y cuotas desde Angular.
- `src/app/pages/admin-tarifas.*`: mantenedor de tarifas/cargos.
- `src/app/pages/permiso-comprobante.*` y `permiso-historial.*`: consulta de pagos y comprobantes.
- `src/app/services/`: API HTTP, alertas, carga, logs e interceptor.
- `backend/app/`: API, esquemas, modelos, configuración y seeding.
- `backend/migrations/`: migración inicial Alembic.
- `backend/tests/test_permit_flow.py`: seis pruebas de integración API/BD.
- `mobile/src/`: aplicación móvil Ionic Angular.
- `docker-compose.yml`: PostgreSQL y API.
- `README.md`: instalación, ejecución, endpoints, datos de prueba y recorrido demostrativo.

Se retiraron las páginas antiguas de búsqueda/detalle/pago que persistían la simulación en `localStorage`; las rutas anteriores redirigen al nuevo portal. Las páginas institucionales existentes se conservaron.

## H. Documentación y entrega

- README: `README.md`.
- Capturas y guía: `docs/evidencias/README.md` y cinco capturas `docs/evidencias/02-portal-compra.jpg` a `docs/evidencias/06-cargos-lista.jpg`.
- Informe: `docs/INFORME_FINAL_ES3.md`.
- Archivo de entrega: `Municipalidad-ES3.zip`.

El ZIP excluye `node_modules`, `dist`, `.venv`, `.env` y la base SQLite local. Incluye los fuentes, lockfiles, aplicación móvil, backend, migración, pruebas, README, variables de ejemplo y capturas E3.

## I. Pendientes y riesgos

1. No se pudo probar PostgreSQL en vivo, ni levantar `docker-compose`; las pruebas de persistencia usan SQLite.
2. No hay autenticación de clientes ni roles. La app recibida no traía autenticación de E2. La clave administrativa demo no reemplaza el control de identidad y autorización exigible fuera del entorno académico.
3. La app Ionic es un cliente web Ionic Angular; no se configuró Capacitor ni se probó en Android/iOS o dispositivo físico.
4. El buscador web y el recorrido completo de pago no quedaron comprobados manualmente en el navegador. Las pruebas de negocio se ejecutaron contra FastAPI con TestClient.
5. No se capturaron comprobantes, PDF, overlay/alerta de error ni sincronización entre móvil y web.
6. No se probó la resistencia a pagos simultáneos en un PostgreSQL real. El esquema tiene unicidad e idempotencia, pero queda pendiente la prueba concurrente.
7. `PERMIT_PERIOD` puede configurarse en backend; el portal Angular presenta el período 2026 en su componente, por lo que debe actualizarse para otra temporada.

La clave presente en `.env.example` es ficticia para demostración local. No exponer el servicio de esta entrega públicamente con esa configuración.

## J. Veredicto

**LISTO CON OBSERVACIONES.** El código implementa la arquitectura y los flujos principales, las compilaciones pasan y los tests críticos de API/BD finalizan correctamente. La entrega conserva continuidad visible de Angular y añade Ionic. Quedan brechas de autenticación/continuidad real de E2, prueba PostgreSQL, recorrido de UI y evidencia manual de varios estados; por ello no se afirma que los diez criterios estén plenamente demostrados ni que corresponda 50/50.
