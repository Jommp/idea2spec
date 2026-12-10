# SPEC

## Problema

**Supuesto explícito; revisar**

Se requiere definir una API REST para gestionar el inventario de un almacén académico, enfocándose en la creación, consulta y actualización de productos sin autenticación ni pagos.

## Alcance

**Supuesto explícito; revisar**

La API debe soportar operaciones CRUD para productos con SKU único, nombre y cantidad no negativa, utilizando JSON como formato de representación y SQLite como base de datos.

## Fuera de alcance

**Supuesto explícito; revisar**

No se incluyen usuarios, autenticación, pagos ni operaciones de eliminación (DELETE) explícitamente solicitadas en la solicitud original.

## No funcionales

**Supuesto explícito; revisar**

La API debe devolver códigos HTTP 409 para SKU duplicado y 400 para cantidad negativa, siguiendo las mejores prácticas de diseño RESTful documentadas.

## Supuestos

**Supuesto explícito; revisar**

Se asume que el cliente enviará solicitudes HTTP estándar con encabezados JSON y que la validación de integridad del SKU se realiza a nivel de aplicación antes de persistir en SQLite.

## Fuente de alcance del usuario (sin ampliaciones del modelo)

Especifica una API REST de inventario para un almacén académico. Productos con SKU único, nombre y cantidad no negativa. Crear, consultar y ajustar existencias; rechazar SKU duplicado con 409 y cantidad negativa con 400. Sin usuarios ni pagos. JSON y SQLite, pruebas de esos errores.

## Requisitos y criterios de aceptación

### RF-01

Especifica una API REST de inventario para un almacén académico. Productos con SKU único, nombre y cantidad no negativa. Crear, consultar y ajustar existencias; rechazar SKU duplicado con 409 y cantidad negativa con 400. Sin usuarios ni pagos. JSON y SQLite, pruebas de esos errores.

Criterio: La API debe permitir crear, consultar y actualizar productos con SKU único, nombre y cantidad no negativa.
La API debe rechazar solicitudes con SKU duplicado retornando el código HTTP 409.
La API debe rechazar solicitudes con cantidad negativa retornando el código HTTP 400.
La API debe utilizar JSON como formato de representación de recursos y SQLite como base de datos.
La API debe incluir pruebas que validen los errores de SKU duplicado y cantidad negativa.
La API debe operar sin autenticación de usuarios ni procesamiento de pagos.

Referencias: Ninguna

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
