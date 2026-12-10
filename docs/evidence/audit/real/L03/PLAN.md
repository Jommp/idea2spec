# PLAN

## Arquitectura

**Supuesto explícito; revisar**

Se propone una arquitectura de aplicación web simple (single-page) que utiliza SQLite para la persistencia de datos. Se asume el uso de un framework ligero compatible con SQLite y se descartan tecnologías como Kusto o Azure Data Explorer por no estar solicitadas en los requisitos funcionales.

## Decisiones

**Supuesto explícito; revisar**

Se decide que la validación del título vacío se realizará en el controlador de creación antes de persistir datos. Se decide que la visualización mostrará todas las tareas sin paginación, cumpliendo así el requisito de listar tareas y marcando como completadas solo aquellas con estado actualizado.

## Dependencias

**Supuesto explícito; revisar**

P-01 depende de RF-01 (creación), RF-04 (persistencia) y RF-05 (sin login). P-02 depende de RF-01, RF-04 y RF-05. P-03 depende de RF-01, RF-04 y RF-05.

## Implementación

**Supuesto explícito; revisar**

Paso 1: Implementar endpoint POST para crear tarea con validación de título no vacío (RF-01, RF-04). Paso 2: Implementar endpoint GET para listar tareas y mostrar estado completado (RF-01, RF-05). Paso 3: Implementar endpoint PUT para marcar tarea como completada (RF-01).

## Pruebas

**Supuesto explícito; revisar**

Se verificará que la creación de tarea con título vacío sea rechazada. Se verificará que la lista muestre todas las tareas creadas. Se verificará que el estado de completado se persista en SQLite tras recarga.

## Requisitos y criterios de aceptación

### P-01

Implementar lógica para crear tarea con validación de título no vacío y persistencia en SQLite.

Criterio: El sistema permite crear una tarea solo si se proporciona un título no vacío. Los datos se guardan en SQLite.

Referencias: RF-01, RF-04

Dependencias: Ninguna

### P-02

Implementar lógica para listar todas las tareas y mostrar su estado de completado.

Criterio: El sistema muestra la lista de todas las tareas creadas. El sistema permite marcar una tarea existente como completada.

Referencias: RF-01, RF-05

Dependencias: Ninguna

### P-03

Implementar lógica para actualizar el estado de una tarea a completado.

Criterio: El sistema permite marcar una tarea existente como completada.

Referencias: RF-01

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
