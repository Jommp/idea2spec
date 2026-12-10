# TASKS

## Estrategia

**Supuesto explícito; revisar**

Se ejecutan las tareas de implementación basándose estrictamente en los pasos del PLAN aprobado (P-01 a P-06), utilizando únicamente el paquete sqlite-net-pcl y la arquitectura definida como supuestos. No se introducen nuevas operaciones ni tecnologías; cada tarea verifica su correspondiente requisito funcional RF-01 sin ampliar el alcance.

## Requisitos y criterios de aceptación

### T-01

Instalar el paquete NuGet sqlite-net-pcl en el proyecto .NET MAUI.

Criterio: La aplicación puede persistir datos localmente sin errores de configuración inicial.

Referencias: RF-01

Dependencias: Ninguna

### T-02

Configurar constantes para la conexión a la base de datos SQLite.

Criterio: La aplicación establece una conexión válida a la base de datos local.

Referencias: RF-01

Dependencias: T-01

### T-03

Crear la clase TodoItem para modelar los objetos de tarea.

Criterio: Los datos de las tareas se pueden mapear correctamente a objetos en memoria.

Referencias: RF-01

Dependencias: T-02

### T-04

Implementar la clase de acceso a datos para gestionar operaciones CRUD.

Criterio: Se pueden realizar operaciones de lectura y escritura en la base de datos.

Referencias: RF-01

Dependencias: T-03

### T-05

Validar que el título no esté vacío antes de insertar una tarea nueva.

Criterio: La aplicación rechaza la creación de tareas con títulos vacíos.

Referencias: RF-01

Dependencias: T-04

### T-06

Implementar lógica para marcar tareas como completadas y eliminarlas con confirmación.

Criterio: Se pueden actualizar el estado de las tareas y eliminarlas tras confirmar la acción.

Referencias: RF-01

Dependencias: T-04

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

La implementación se limita estrictamente a las operaciones CRUD descritas en el PLAN (P-01 a P-06) sin añadir funcionalidades adicionales.
Se utiliza exclusivamente el paquete sqlite-net-pcl como motor de persistencia, descartando Microsoft.Data.Sqlite por no estar explícitamente solicitado en la solicitud original.

## Dudas bloqueantes

Ninguna
