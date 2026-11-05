# 15. Responsables, contactos y proveedores

> Regla aplicada: **ser autor de commits no convierte a nadie en responsable del servicio.** Los datos de git se registran solo como evidencia de quién conoce el código.

## 1. Responsables del servicio

| Rol | Área | Persona | Sustituto | Estado |
|---|---|---|---|---|
| Responsable funcional (dueño del servicio) | Inferido: Biblioteca o Dirección de Investigación de la Universidad Simón Bolívar (el User-Agent de OpenAlex usa `biblioteca@unisimonbolivar.edu.co`; el DDL dice "Universidad Simón Bolívar") | — | — | **Pendiente** |
| Responsable técnico | — | — | — | **Pendiente** |
| Propietario del código en GitHub | — | `@JuanArenas2002` (`.github/CODEOWNERS`: `*`) | Ninguno | Verificado como configuración de GitHub; **no como cargo institucional** |
| Administrador de BD | — | — | — | Pendiente |
| Custodio de credenciales (Scopus, OpenAlex, BD) | — | — | — | Pendiente |
| Operador de los ETL | — | — | — | Pendiente |

## 2. Personas con conocimiento del código (evidencia de git)

En la rama `produccion` (67 commits) hay cinco identidades de autor: `Juan Arenas` (21), `Cristiannn17` (20), `JuanArenas2002` (15), `Juan Manuel Arenas` (8) y `CristianSaltarin` (3). **Inferido:** corresponden a unas dos personas, una con 3 identidades y otra con 2. Hay que confirmarlo.

## 3. Proveedores y canales

| Proveedor | Sistema | Relación | Contacto o canal en el repositorio | Estado |
|---|---|---|---|---|
| Elsevier | Scopus API, Scopus Source List | Requiere API key institucional | — | Pendiente (contrato y contacto) |
| OpenAlex (OurResearch) | API | Gratuita; se identifica con un correo en el User-Agent | `biblioteca@unisimonbolivar.edu.co` (correo de identificación en `openalex_adapter.py`; que ese buzón sea el contacto operativo es **inferido**) | Parcial |
| SCImago Lab | scimagojr.com | Pública (descarga y scraping) | — | Sin relación formal |
| Latindex (UNAM) | latindex.org | Pública (scraping) | — | Sin relación formal |
| ISSN International Centre | portal.issn.org | Pública (scraping) | — | Sin relación formal |
| Minciencias | Publindex | Pública (Selenium + API pública) | — | Sin relación formal |
| DOAJ | CSV público | Pública | — | — |
| Frankfurter | api.frankfurter.app | Pública | — | — |
| GitHub | Hospedaje del código | Cuenta personal | — | Pendiente (¿organización institucional?) |

## 4. Escalamiento

No hay un procedimiento documentado. **Propuesta para validar:** Operador → Responsable técnico → Responsable funcional; para incidentes de seguridad (R-01/R-02), al área de seguridad de la información institucional (contacto pendiente).
