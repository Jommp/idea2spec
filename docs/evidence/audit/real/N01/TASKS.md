# TASKS

## Estrategia

**Supuesto explícito; revisar**

Se define la estrategia de implementación basada estrictamente en los requisitos funcionales RF-01 aprobados, enfocándose en la validación de SKU único y cantidad no negativa mediante códigos HTTP 409 y 400 respectivamente, sin extender el alcance a operaciones DELETE ni autenticación.

## Requisitos y criterios de aceptación

### T-01

Implementar la lógica de validación para rechazar solicitudes con SKU duplicado retornando el código HTTP 409, siguiendo el criterio de aceptación del RF-01.

Criterio: La API debe rechazar solicitudes con SKU duplicado retornando el código HTTP 409.

Referencias: RF-01

Dependencias: Ninguna

### T-02

Implementar la lógica de validación para rechazar solicitudes con cantidad negativa retornando el código HTTP 400, siguiendo el criterio de aceptación del RF-01.

Criterio: La API debe rechazar solicitudes con cantidad negativa retornando el código HTTP 400.

Referencias: RF-01

Dependencias: Ninguna

### T-03

Configurar la representación de recursos en formato JSON y persistencia en SQLite, alineado con los requisitos del RF-01.

Criterio: La API debe utilizar JSON como formato de representación de recursos y SQLite como base de datos.

Referencias: RF-01

Dependencias: Ninguna

### T-04

Ejecutar pruebas para validar que se retorne el código HTTP 409 ante solicitudes con SKU duplicado y el código 400 ante solicitudes con cantidad negativa.

Criterio: La API debe incluir pruebas que validen los errores de SKU duplicado y cantidad negativa.

Referencias: RF-01

Dependencias: T-01, T-02

### T-05

Documentar el uso de códigos HTTP 409 y 400 según las mejores prácticas RESTful documentadas en las referencias externas.

Criterio: La API debe rechazar solicitudes con SKU duplicado retornando el código HTTP 409. La API debe rechazar solicitudes con cantidad negativa retornando el código HTTP 400.

Referencias: RF-01

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
