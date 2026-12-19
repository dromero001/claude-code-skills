# 6. Generar las facturas en PDF en el servidor

- Estado: propuesta
- Fecha: 2026-12-10

## Contexto

Las empresas que compran en la tienda piden una factura en PDF por cada pedido, y hoy se hacen a mano.

## Decisión

Las facturas se generan en el servidor al capturar el pago y se guardan junto al pedido; la web solo las descarga.

## Consecuencias

- Una factura emitida no cambia aunque después cambie la plantilla.
- Hace falta una cola para no retrasar la captura del pago.
