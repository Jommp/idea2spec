# SPEC

## Problema

**Supuesto explícito; revisar**

Se requiere especificar una aplicación web de gestión de tareas para un solo usuario que permita crear tareas con título obligatorio, listarlas y marcarlas como completadas.

## Alcance

**Supuesto explícito; revisar**

La aplicación debe permitir la creación de tareas con campo título obligatorio, la visualización de la lista de tareas y la acción de marcar una tarea como completada. Los datos se guardarán en SQLite y persistirán tras recarga.

## Fuera de alcance

**Supuesto explícito; revisar**

No se incluye autenticación (login), eliminación de tareas, exportación/importación de datos, notificaciones, pagos ni paginación. Las capacidades no solicitadas como auth, delete, export, import, incomplete, notifications, optional_content y pagination están excluidas.

## No funcionales

**Supuesto explícito; revisar**

El sistema debe operar en modo single-user sin requerir inicio de sesión. La persistencia se realizará mediante SQLite asegurando que los datos se conserven después de una recarga.

## Supuestos

**Supuesto explícito; revisar**

Se asume que el título es un campo obligatorio para la creación de tareas y que el sistema debe rechazar cualquier intento de creación con título vacío. Se asume que las tareas completadas deben ser visibles en la lista.

## Fuente de alcance del usuario (sin ampliaciones del modelo)

Especifica una web de tareas single-user: create task con título obligatorio, list tasks y mark done. Guardar en SQLite, preserve after reload. Sin login. Acceptance: empty title rejected y completadas visibles.

## Requisitos y criterios de aceptación

### RF-01

Especifica una web de tareas single-user: create task con título obligatorio, list tasks y mark done. Guardar en SQLite, preserve after reload. Sin login. Acceptance: empty title rejected y completadas visibles.

Criterio: El sistema permite crear una tarea solo si se proporciona un título no vacío.
El sistema muestra la lista de todas las tareas creadas.
El sistema permite marcar una tarea existente como completada.

Referencias: Ninguna

Dependencias: Ninguna

### RF-04

Guardar en SQLite, preserve after reload.

Criterio: Los datos de las tareas se guardan en una base de datos SQLite y persisten tras recargar la aplicación.

Referencias: Ninguna

Dependencias: Ninguna

### RF-05

Sin login.

Criterio: El sistema no requiere autenticación de usuario para acceder a sus funcionalidades.

Referencias: Ninguna

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
