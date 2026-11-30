# Evidencias de Evaluación 3

Las imágenes de esta carpeta son capturas de la aplicación Angular ejecutándose en el navegador local. Las capturas documentan lo que aparece en pantalla; no se presentan como prueba de una compra que no se haya ejecutado desde la interfaz.

## Capturas

| Archivo | Evidencia visible |
| --- | --- |
| `02-portal-compra.jpg` | Portal de compra, búsqueda de contribuyente y acceso al historial. |
| `03-admin-tarifas.jpg` | Mantenedor municipal y tarifas vigentes para 2026. |
| `04-tarifas-cargos.jpg` | Tarifas base e historial de cambios. |
| `05-cargos-vigencia.jpg` | Formulario de cargos, monto/porcentaje y vigencias. |
| `06-cargos-lista.jpg` | Cargo activo y cargo inactivo de demostración. |

![Portal de compra](02-portal-compra.jpg)

![Tarifas municipales](04-tarifas-cargos.jpg)

![Formulario y cargos municipales](06-cargos-lista.jpg)

## Cómo reproducir los casos funcionales

1. Sigue las instrucciones de ejecución de `README.md` y usa una base de datos de demostración.
2. En `/permiso-circulacion`, busca a María Elena Ruiz (`11.111.111-1`), que tiene tres vehículos, o a Javier Soto (`22.222.222-2`), que tiene uno.
3. Selecciona dos vehículos de María y solicita la cotización. El backend calcula los importes con tarifas de la base, incluye cargos activos y guarda la cotización.
4. Para el pago completo o el pago de la primera cuota, confirma la compra. La compra y el primer pago se registran en la misma transacción.
5. En una compra de dos cuotas, paga la cuota pendiente desde el historial del cliente. Comprueba saldo, estado y comprobante de cada pago.
6. Repite un pago o intenta cotizar un permiso ya comprado para el período. La API debe rechazar el duplicado.
7. Abre el comprobante y descarga su PDF desde la API.
8. En `/admin/tarifas`, consulta tarifas, historial y cargos activos/inactivos. Las pruebas incluyen una actualización de tarifa y comprueban que el valor anterior queda en el historial.
9. Ejecuta `npm run start:mobile` y busca al mismo cliente desde Ionic para consultar sus vehículos, estados, saldos e historial en la misma API.
10. Ejecuta las pruebas documentadas para verificar el flujo de dos vehículos, pago total, dos cuotas, importes incorrectos, duplicados, PDF y migración.

## Alcance de la evidencia

- Las pruebas de FastAPI usan una base SQLite temporal e incluyen consulta de dos clientes, cliente con varios vehículos, cotización múltiple, actualización de tarifa, pago completo, dos cuotas separadas, rechazo de importes incorrectos y duplicados, autorización del mantenedor, comprobante/PDF y migración.
- Las capturas no cubren la navegación móvil, resultados de compra, estados de espera/alerta, ni descarga visual de PDF. No se afirma que esos resultados hayan sido capturados desde la interfaz.
- La búsqueda GET de demostración fue comprobada directamente contra FastAPI. La interacción del buscador web no quedó confirmada en esta revisión manual.
- El contenedor PostgreSQL está definido en Docker Compose, pero no pudo iniciarse en este equipo porque Docker Desktop no estaba disponible. La migración y las pruebas se ejecutaron sobre SQLite.
- La aplicación recibida no incluía autenticación ni un proyecto Ionic anterior; estas capturas no prueban continuidad de esos módulos.
