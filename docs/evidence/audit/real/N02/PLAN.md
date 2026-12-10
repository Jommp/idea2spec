# PLAN

## Arquitectura

**Supuesto explícito; revisar**

Se propone una arquitectura de aplicación web local utilizando .NET MAUI para la interfaz y SQLite.NET como motor de persistencia, siguiendo el patrón de acceso a datos descrito en la documentación oficial. Se asume que la aplicación se ejecuta en un entorno aislado sin necesidad de servidor externo ni base de datos remota.

## Decisiones

**Supuesto explícito; revisar**

Se decide utilizar el paquete NuGet **sqlite-net-pcl** para la gestión de datos, tal como se recomienda en los recursos documentales. Se asume que no se implementarán dependencias adicionales de DI (Dependency Injection) ni configuraciones avanzadas, limitándose a las operaciones básicas de lectura y escritura.

## Dependencias

**Supuesto explícito; revisar**

La implementación depende del requisito funcional RF-01 para definir el conjunto de operaciones permitidas. No existen dependencias externas o librerías adicionales solicitadas en la especificación actual.

## Implementación

**Supuesto explícito; revisar**

Se trazan los siguientes pasos para cubrir RF-01: 1) Instalar el paquete sqlite-net-pcl; 2) Configurar constantes de conexión; 3) Crear la clase TodoItem; 4) Implementar la clase de acceso a datos; 5) Ejecutar las operaciones CRUD (Crear, Leer, Actualizar estado, Eliminar); 6) Validar que el título no esté vacío antes de insertar.

## Pruebas

**Supuesto explícito; revisar**

Se define un criterio de aceptación para RF-01: la aplicación debe permitir crear, listar, marcar como completada y eliminar tareas con confirmación, persistiendo en SQLite local sin autenticación. Se asume que las pruebas consistirán en verificar el comportamiento de cada operación básica descrita en el alcance.

## Requisitos y criterios de aceptación

### P-01

Instalar el paquete NuGet sqlite-net-pcl en el proyecto .NET MAUI.

Criterio: La aplicación puede persistir datos localmente sin errores de configuración inicial.

Referencias: RF-01

Dependencias: Ninguna

### P-02

Configurar constantes para la conexión a la base de datos SQLite.

Criterio: La aplicación establece una conexión válida a la base de datos local.

Referencias: RF-01

Dependencias: P-01

### P-03

Crear la clase TodoItem para modelar los objetos de tarea.

Criterio: Los datos de las tareas se pueden mapear correctamente a objetos en memoria.

Referencias: RF-01

Dependencias: P-02

### P-04

Implementar la clase de acceso a datos para gestionar operaciones CRUD.

Criterio: Se pueden realizar operaciones de lectura y escritura en la base de datos.

Referencias: RF-01

Dependencias: P-03

### P-05

Validar que el título no esté vacío antes de insertar una tarea nueva.

Criterio: La aplicación rechaza la creación de tareas con títulos vacíos.

Referencias: RF-01

Dependencias: P-04

### P-06

Implementar lógica para marcar tareas como completadas y eliminarlas con confirmación.

Criterio: Se pueden actualizar el estado de las tareas y eliminarlas tras confirmar la acción.

Referencias: RF-01

Dependencias: P-04

## Propuestas pendientes (NO son requisitos confirmados)

Ninguna

## Supuestos explícitos (NO amplían el alcance)

Ninguno

## Dudas bloqueantes

Ninguna
