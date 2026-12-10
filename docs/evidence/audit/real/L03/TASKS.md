# TASKS

## Estrategia

**Supuesto explícito; revisar**

Se ejecutan las tareas de implementación basándose estrictamente en los requisitos funcionales aprobados (RF-01, RF-04, RF-05), sin añadir operaciones CRUD no solicitadas ni tecnologías externas. La validación del título vacío se realiza exclusivamente en el controlador antes de la persistencia, y la visualización incluye todas las tareas creadas sin paginación.

## Requisitos y criterios de aceptación

### T-01

Implementar endpoint POST para crear tarea con validación de título no vacío y persistencia en SQLite.

Criterio: El sistema permite crear una tarea solo si se proporciona un título no vacío. Los datos se guardan en SQLite.

Referencias: RF-01, RF-04

Dependencias: Ninguna

### T-02

Implementar endpoint GET para listar todas las tareas creadas y mostrar su estado de completado.

Criterio: El sistema muestra la lista de todas las tareas creadas. El sistema permite marcar una tarea existente como completada.

Referencias: RF-01, RF-05

Dependencias: Ninguna

### T-03

Implementar endpoint PUT para actualizar el estado de una tarea a completado.

Criterio: El sistema permite marcar una tarea existente como completada.

Referencias: RF-01

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
