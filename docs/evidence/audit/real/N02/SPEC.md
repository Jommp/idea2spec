# SPEC

## Problema

**Supuesto explícito; revisar**

Se requiere una aplicación web local para gestionar tareas personales sin cuentas ni colaboración.

## Alcance

**Supuesto explícito; revisar**

Crear título obligatorio, listar, marcar completada y eliminar con confirmación. Persistir en SQLite; al recargar conservar tareas. Validar título vacío.

## Fuera de alcance

**Supuesto explícito; revisar**

Sin cuentas, colaboración ni notificaciones.

## No funcionales

**Supuesto explícito; revisar**

Persistencia en SQLite local; conservación de datos al recargar.

## Supuestos

**Supuesto explícito; revisar**

La aplicación es web local para una persona. Se usa SQLite para persistencia. No hay autenticación ni sincronización multiusuario.

## Fuente de alcance del usuario (sin ampliaciones del modelo)

Especifica una aplicación web local de tareas para una persona: crear título obligatorio, listar, marcar completada y eliminar con confirmación. Persistir en SQLite; al recargar conservar tareas. Sin cuentas, colaboración ni notificaciones. Validar título vacío.

## Requisitos y criterios de aceptación

### RF-01

Especifica una aplicación web local de tareas para una persona: crear título obligatorio, listar, marcar completada y eliminar con confirmación. Persistir en SQLite; al recargar conservar tareas. Sin cuentas, colaboración ni notificaciones. Validar título vacío.

Criterio: La aplicación permite crear, listar, marcar como completada y eliminar tareas con confirmación, persistiendo en SQLite local sin autenticación.

Referencias: Ninguna

Dependencias: Ninguna

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
