# PLAN

## Arquitectura

**Supuesto explícito; revisar**

Se define una arquitectura RESTful donde los endpoints POST y PUT gestionan la creación/actualización de productos, devolviendo códigos HTTP específicos (200 para éxito, 409 para SKU duplicado, 400 para cantidad negativa) según las mejores prácticas documentadas. La representación de recursos se codifica en JSON (`application/json`) y persistencia se realiza en SQLite, sin autenticación ni operaciones DELETE solicitadas.

## Decisiones

**Supuesto explícito; revisar**

Se decide no incluir autenticación, usuarios ni pagos por estar fuera del alcance explícito. Se asume que la validación de integridad del SKU se realiza a nivel de aplicación antes de persistir en SQLite. Se propone devolver 204 (NO CONTENT) para operaciones exitosas sin cuerpo de respuesta, alineado con las referencias de Microsoft sobre DELETE y PATCH.

## Dependencias

**Supuesto explícito; revisar**

La implementación depende del requisito funcional RF-01 que establece el alcance de la API REST, los tipos de datos (SKU único, cantidad no negativa) y los códigos de error específicos (409, 400). No hay dependencias externas a este plan.

## Implementación

**Supuesto explícito; revisar**

Se implementan endpoints para crear y consultar productos utilizando JSON como formato de entrada/salida. El endpoint de actualización debe validar la existencia del SKU antes de modificar la cantidad, retornando 409 si existe duplicado o 400 si la cantidad es negativa, siguiendo los criterios de aceptación definidos en RF-01.

## Pruebas

**Supuesto explícito; revisar**

Se ejecutan pruebas para validar que se retorne el código HTTP 409 ante solicitudes con SKU duplicado y el código 400 ante solicitudes con cantidad negativa, asegurando que la API cumple los criterios de aceptación sin autenticación ni operaciones fuera del alcance.

## Requisitos y criterios de aceptación

### P-01

Implementar endpoints POST y PUT para crear/actualizar productos con validación de SKU único y cantidad no negativa, retornando códigos HTTP 409 y 400 respectivamente.

Criterio: La API debe rechazar solicitudes con SKU duplicado retornando el código HTTP 409. La API debe rechazar solicitudes con cantidad negativa retornando el código HTTP 400.

Referencias: RF-01

Dependencias: Ninguna

### P-02

Configurar la representación de recursos en formato JSON y persistencia en SQLite sin autenticación ni operaciones DELETE.

Criterio: La API debe utilizar JSON como formato de representación de recursos y SQLite como base de datos. La API debe operar sin autenticación de usuarios ni procesamiento de pagos.

Referencias: RF-01

Dependencias: Ninguna

### P-03

Validar integridad del SKU a nivel de aplicación antes de persistir en SQLite y retornar 200 para operaciones exitosas.

Criterio: La API debe permitir crear, consultar y actualizar productos con SKU único, nombre y cantidad no negativa. La API debe devolver códigos HTTP 200 (OK) cuando el recurso fue actualizado o creado exitosamente.

Referencias: RF-01

Dependencias: P-01

### P-04

Ejecutar pruebas para validar errores de SKU duplicado y cantidad negativa sin incluir autenticación ni pagos.

Criterio: La API debe incluir pruebas que validen los errores de SKU duplicado y cantidad negativa. La API debe operar sin autenticación de usuarios ni procesamiento de pagos.

Referencias: RF-01

Dependencias: P-02

### P-05

Documentar el uso de códigos HTTP 409 y 400 según las mejores prácticas RESTful.

Criterio: La API debe rechazar solicitudes con SKU duplicado retornando el código HTTP 409. La API debe rechazar solicitudes con cantidad negativa retornando el código HTTP 400.

Referencias: RF-01

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
