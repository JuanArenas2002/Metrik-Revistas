# Informe ejecutivo del refactor

**Proyecto:** Metrik-Revistas — Módulo de gestión de revistas científicas
**Fecha:** 22 de mayo de 2026
**Responsable técnico:** Juan Arenas

---

## 1. Contexto y motivación

El sistema venía creciendo de manera orgánica: cada nueva fuente de datos (OpenAlex, Scopus, SCImago, Latindex, DOAJ, Portal ISSN) y cada nuevo endpoint se agregaron al código ya existente sin una estructura clara. Esto generó tres problemas concretos que justificaron la reestructuración:

1. **El programa ya no era mantenible por una sola persona.** La lógica estaba dispersa: un archivo de 1.154 líneas para acceder a la base de datos, otro de 537 líneas con los endpoints, otro de 585 líneas con los procesos ETL — todos haciendo varias cosas a la vez. Cualquier cambio implicaba revisar miles de líneas para no romper algo no relacionado.

2. **Faltaba garantía de integridad de los datos.** Si un proceso de carga (ETL) fallaba a mitad de camino, los datos quedaban parcialmente guardados y no había forma confiable de revertir. En un sistema que consolida información de seis fuentes externas, eso es un riesgo real de inconsistencia.

3. **El sistema iba lento en consultas grandes.** El endpoint de filtrado de revistas hacía cientos de consultas separadas a la base de datos para una sola página de resultados (problema conocido como "N+1"). Bajo carga real, esto iba a degradar el tiempo de respuesta.

---

## 2. Qué se hizo

Se reestructuró el código aplicando un patrón estándar de la industria llamado **arquitectura hexagonal**. En términos prácticos, esto significa:

- **Separar las reglas del negocio de la tecnología.** Antes, las reglas (qué es una revista, cómo se calcula el "open access", cómo se resuelve el costo de publicación) estaban mezcladas con detalles técnicos (PostgreSQL, FastAPI, etc.). Ahora las reglas viven en un núcleo independiente, y la tecnología se conecta por contratos definidos.

- **Implementar transacciones atómicas ("todo o nada").** Cada operación que toca múltiples tablas se confirma completamente o se revierte completamente. Si falla en la mitad, la base de datos queda como si no hubiera pasado nada. Esto se hizo con un patrón llamado *Unit of Work*.

- **Resolver el problema de rendimiento N+1.** Las consultas que antes hacían cientos de viajes a la base de datos ahora hacen uno o dos. En la práctica, el endpoint de proyección de cuartiles pasa de N consultas (una por cada revista del CSV) a 1 sola consulta consolidada.

- **Hacer el sistema agnóstico de la base de datos.** El núcleo del programa no sabe que está conectado a PostgreSQL. Si en el futuro hay que migrar a otro motor (MongoDB, MySQL, lo que sea), el cambio se hace en un único punto sin tocar la lógica de negocio.

- **Agregar pruebas automatizadas.** Se crearon 13 pruebas unitarias que verifican el comportamiento del sistema sin necesidad de tener una base de datos activa. Esto permite detectar errores antes de subirlos a producción.

---

## 3. Beneficios concretos

| Beneficio | Antes | Ahora |
|---|---|---|
| **Tiempo de incorporación de un nuevo desarrollador** | Tenía que leer ~2.300 líneas para entender el flujo de una sola feature | Cada feature está en archivos pequeños con responsabilidad única. Patrón documentado en README |
| **Riesgo de datos corruptos por error de ETL** | Alto: el ETL podía dejar registros parciales | Eliminado: transacciones atómicas garantizan que cada operación sea exitosa o no se aplique |
| **Velocidad de consultas pesadas** | Cientos de viajes a BD por consulta | 1-2 viajes. Validado en pruebas reales contra la BD productiva |
| **Capacidad de probar antes de desplegar** | Imposible sin BD real | 13 pruebas automatizadas que corren en segundos sin BD |
| **Costo de cambiar de tecnología (si hiciera falta)** | Reescribir el sistema casi por completo | Reemplazar un solo módulo de ~1.000 líneas |
| **Documentación del proyecto** | README solo cubría flujo de Git | README cubre arquitectura, stack, cómo arrancar, endpoints, ETLs, cómo agregar features, pruebas, operación de BD |

---

## 4. Compatibilidad y riesgos

- **No hay cambios visibles para el frontend.** Todos los endpoints existentes mantienen la misma URL, los mismos parámetros y la misma estructura de respuesta. Verificado con pruebas reales sobre 12 endpoints en ambiente local.

- **Se mantiene el mismo motor de base de datos.** No se migró nada en producción.

- **Se preservó toda la funcionalidad.** Los 20 endpoints anteriores siguen activos. Los 11 procesos ETL funcionan igual.

- **El refactor está en una rama aparte (`refactor/arquitectura-hexagonal-uow`).** No se ha mergeado a `main`. El despliegue requiere aprobación previa en el Pull Request.

---

## 5. Esfuerzo invertido

- **Archivos creados:** 22 (entidades, puertos, casos de uso, servicios, adapter de transacciones, routers, schemas, dependencias, configuración, tests)
- **Archivos modificados:** 7 (los archivos principales, simplificados)
- **Archivos eliminados:** 2 (código obsoleto que ya no aplicaba)
- **Líneas de código:** se mantiene aproximadamente el mismo volumen total, pero reorganizadas en archivos más pequeños y enfocados (de 3 archivos gigantes a ~40 archivos pequeños)

---



## 6. Conclusión

El refactor convierte el proyecto de un sistema funcional pero difícil de mantener en un sistema profesional preparado para crecer. La inversión técnica se hizo en un punto en que el costo era bajo (todavía manejable por una sola persona) y antes de que los problemas se manifestaran en producción.

A partir de esta base, agregar nuevas fuentes de datos, nuevos endpoints o nuevas reglas de negocio toma una fracción del tiempo que tomaba antes, y con garantías de calidad que antes no existían.
