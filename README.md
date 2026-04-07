# 🌿 Uso del Repositorio – Flujo de Trabajo

## 🚫 Regla principal

**NO trabajar directamente sobre la rama `main`.**

La rama `main` está protegida y solo se actualiza mediante **Pull Requests (PR)**.

---

## ✅ Flujo de trabajo correcto

### 1. Crear una rama nueva

Siempre trabajar sobre una rama basada en `main`:

```bash
git checkout main
git pull origin main
git checkout -b feature/nombre-funcionalidad
```

### 📌 Convención de nombres

```bash
feature/nombre-funcionalidad
fix/nombre-error
chore/tarea-interna
```

Ejemplo:

```bash
feature/etl-scopus
```

---

### 2. Realizar cambios y hacer commit

```bash
git add .
git commit -m "feat: implementación inicial del ETL"
```

### 📌 Convención de commits

* `feat:` nueva funcionalidad
* `fix:` corrección de errores
* `chore:` tareas internas
* `refactor:` mejoras de código sin cambiar funcionalidad

---

### 3. Subir cambios al repositorio

```bash
git push origin feature/nombre-funcionalidad
```

---


---

### 4. Revisión de código

* El PR será revisado (manual o por Copilot)
* Se pueden solicitar cambios
* No hacer merge sin aprobación

---

### 5. Merge

Una vez aprobado:

* Se hace merge a `main`
* La rama puede eliminarse

---

## ⚠️ Restricciones del repositorio

* No se permite hacer push directo a `main`
* No se permiten force push
* Todo cambio debe pasar por PR

---

## 🧠 Buenas prácticas en el repositorio

* Hacer commits pequeños y claros
* No subir código incompleto o roto
* Escribir mensajes de commit descriptivos
* Mantener sincronizada la rama con `main`

```bash
git pull origin main
```

---

## 🎯 Objetivo del flujo

Este flujo busca:

* Mantener estabilidad en `main`
* Evitar errores en producción
* Facilitar revisión de código
* Garantizar trazabilidad de cambios

---

## 📌 Nota final

El uso correcto del repositorio es obligatorio y forma parte de la evaluación del proyecto.

---
