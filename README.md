# Flujo de Trabajo del Repositorio

## Principio Fundamental

**No se debe trabajar directamente sobre la rama `main`.** Esta rama está protegida y todas las actualizaciones deben realizarse exclusivamente mediante Pull Requests (PR).

---

## Flujo de Trabajo Estándar

### 1. Crear una Rama de Trabajo

Antes de iniciar cualquier trabajo, cree una rama nueva basada en `main`:

```bash
git checkout main
git pull origin main
git checkout -b feature/nombre-funcionalidad
```

#### Convención de Nombres para Ramas

Los nombres de las ramas deben seguir el siguiente formato:

```bash
feature/nombre-funcionalidad    # para nuevas funcionalidades
fix/nombre-error                # para correcciones de errores
chore/tarea-interna             # para tareas de mantenimiento
refactor/mejora-codigo          # para refactorización de código
```

**Ejemplo:**
```bash
feature/etl-scopus
fix/validacion-datos
chore/actualizacion-dependencias
```

---

### 2. Realizar Cambios y Commits

Ejecute los comandos para preparar y registrar los cambios:

```bash
git add .
git commit -m "feat: descripción clara del cambio"
```

#### Convención de Mensajes de Commit

Todos los commits deben seguir la especificación Conventional Commits:

| Tipo | Propósito | Ejemplo |
|------|-----------|---------|
| `feat:` | Nueva funcionalidad | `feat: implementación inicial del ETL` |
| `fix:` | Corrección de errores | `fix: validación de campos null` |
| `chore:` | Tareas de mantenimiento | `chore: actualizar dependencias` |
| `refactor:` | Mejoras sin cambio funcional | `refactor: simplificar lógica de validación` |
| `docs:` | Cambios en documentación | `docs: actualizar guía de instalación` |
| `test:` | Adición o cambio de pruebas | `test: agregar casos de prueba para ETL` |

---

### 3. Publicar Cambios

Una vez realizados los commits, publique la rama en el repositorio remoto:

```bash
git push origin feature/nombre-funcionalidad
```

---

### 4. Crear un Pull Request

Navegue al repositorio en la plataforma de hosting (GitHub, GitLab, etc.) y:

1. Cree un Pull Request de su rama hacia `main`
2. Complete la descripción del PR detallando:
   - Resumen de cambios
   - Problemas que resuelve
   - Cambios realizados
   - Consideraciones especiales

---

### 5. Proceso de Revisión

El Pull Request será revisado según el siguiente proceso:

1. Revisión de código manual y/o automática
2. Ejecución de pruebas
3. Solicitud de cambios si es necesario
4. **No se permitirá hacer merge sin aprobación explícita**

Durante la revisión:
- Responda constructivamente a los comentarios
- Realice los cambios solicitados en nuevos commits
- Sincronice su rama si es necesario con `main`

```bash
git pull origin main
```

---

### 6. Merge a Main

Una vez el Pull Request haya sido aprobado:

1. Se realiza el merge a `main`
2. Se cierra el Pull Request
3. La rama puede ser eliminada de forma segura

```bash
git branch -d feature/nombre-funcionalidad
```

---

## Restricciones del Repositorio

Las siguientes acciones están **prohibidas**:

- Push directo a la rama `main`
- Force push (`git push --force`)
- Merge sin aprobación previa
- Commits directamente a `main`

---

## Buenas Prácticas

### En la Elaboración de Código

1. **Commits pequeños y enfocados**: Cada commit debe representar un cambio lógico específico
2. **Evitar código incompleto**: No publicar código que no compile o que rompa funcionalidades existentes
3. **Mantener sincronización**: Regularmente actualizar la rama local con cambios de `main`

```bash
git pull origin main
```

### En la Documentación de Cambios

1. **Mensajes descriptivos**: Explicar claramente qué y por qué se cambió algo
2. **Referencias**: Incluir números de ticket o issues cuando aplique
3. **Claridad**: Usar lenguaje profesional y evitar jerga innecesaria

### En la Revisión

1. **Revisar exhaustivamente**: No aprobar cambios sin comprenderlos completamente
2. **Ser constructivo**: Proporcionar retroalimentación útil y educativa
3. **Ser oportuno**: Revisar los PR de manera expedita

---

## Objetivo del Flujo de Trabajo

Este procedimiento está diseñado para:

- Mantener la estabilidad e integridad de la rama `main`
- Prevenir la introducción de errores en producción
- Facilitar la revisión de código y mejora de calidad
- Garantizar trazabilidad e historial clara de cambios
- Permitir colaboración efectiva entre desarrolladores

---

## Evaluación y Cumplimiento

El uso correcto del repositorio y la adherencia a este flujo de trabajo son **obligatorios** y forman parte de la evaluación del proyecto. La no conformidad puede resultar en:

- Devolución de cambios
- Solicitud de retrabajos


---

## Referencias

Este flujo de trabajo se basa en las convenciones estándar de industria:

- Conventional Commits: https://www.conventionalcommits.org/
- Git Flow: https://nvie.com/posts/a-successful-git-branching-model/
- GitHub Flow: https://guides.github.com/introduction/flow/
