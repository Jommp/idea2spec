# SPEC

## Problema

Se requiere una API REST para gestionar el inventario de un almacén académico, permitiendo operaciones CRUD sobre productos identificados por SKU único. El sistema debe validar la integridad de los datos (SKU duplicados y cantidades negativas) mediante códigos HTTP específicos, sin involucrar autenticación ni transacciones financieras.

## Alcance

La API permitirá crear productos con POST, consultar existencias con GET, actualizar cantidades con PATCH y eliminar registros con DELETE. Se implementará persistencia en SQLite y comunicación JSON. Los errores de validación se manejarán con códigos 409 (SKU duplicado) y 400 (cantidad negativa), retornando mensajes descriptivos.

## Fuera de alcance

No se incluirá autenticación de usuarios, gestión de pagos ni integración con sistemas externos. No se implementarán notificaciones en tiempo real ni reportes analíticos complejos. La base de datos será SQLite local sin replicación o clustering.

## No funcionales

La API debe soportar formato JSON (`application/json`) y devolver respuestas consistentes. El rendimiento no está sujeto a SLA numéricos específicos, pero las operaciones deben ser idempotentes donde corresponda. La persistencia debe garantizar la consistencia inmediata de las existencias.

## Supuestos

Se asume que el SKU es una cadena única y no nula. Se asume que la cantidad es un número entero no negativo. No se requiere manejo de transacciones distribuidas ni recuperación ante fallos complejos más allá del commit estándar de SQLite.

## Requisitos y criterios de aceptación

### RF-01

Crear producto

Criterio: POST /products con cuerpo JSON válido crea un registro; devuelve 201 si el SKU es único y la cantidad >= 0, 409 si hay duplicado, 400 si la cantidad < 0.

Referencias: Ninguna

Dependencias: Ninguna

### RF-02

Consultar producto

Criterio: GET /products/{sku} devuelve el objeto del producto o 404 si no existe; el cuerpo debe contener nombre, cantidad y SKU.

Referencias: Ninguna

Dependencias: Ninguna

### RF-03

Actualizar inventario

Criterio: PATCH /products/{sku} con cuerpo JSON actualiza la cantidad; devuelve 200 si el SKU existe y la nueva cantidad >= 0, 404 si no existe, 400 si la cantidad < 0.

Referencias: Ninguna

Dependencias: Ninguna

### RF-04

Eliminar producto

Criterio: DELETE /products/{sku} elimina el registro; devuelve 204 si existe, 404 si no existe. No se permite eliminar con cantidad negativa (validación previa).

Referencias: Ninguna

Dependencias: Ninguna

### RF-05

Listar productos

Criterio: GET /products devuelve una lista JSON de todos los productos; el cuerpo debe contener SKU, nombre y cantidad.

Referencias: Ninguna

Dependencias: Ninguna

### RF-06

Validación global

Criterio: Todas las operaciones que modifican datos deben validar antes de persistir: SKU único (409), cantidad no negativa (400). Los errores deben incluir el campo específico fallido.

Referencias: Ninguna

Dependencias: Ninguna

## Dudas bloqueantes

Ninguna
