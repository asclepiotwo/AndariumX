# Estado del proyecto — AndariumX

**Última actualización:** 2026-12-19  
**Fase actual:** Fase 0 — Inicialización y documentación (completada, en espera de revisión y aprobación del usuario).  
**Rama activa:** `develop` (sobre base `main` en commit `44ad76c2b`, equivalente a upstream `25a7873c4` / Andarium `1.3` build `20`).

## Resumen de estado

| Área | Estado | Notas |
| --- | --- | --- |
| Configuración Git (`origin` / `upstream` / `develop`) | **Completado** | `upstream` apuntando a `imxieyi/Kernarium` (push deshabilitado); `develop` creada desde `main`. |
| Exclusiones `.gitignore` | **Completado** | Añadidas exclusiones para IPAs, APKs, claves, certificados y directorios locales de artefactos. |
| Documentación persistente (`docs/andariumx/`) | **Completado** | Creados los 16 archivos Markdown obligatorios y establecida la jerarquía de autoridad e independencia ([ADR-006](DECISIONS.md)). |
| Auditoría inicial de identidad (`com.imxieyi.andarium`) | **Completado** | Identificadas todas las referencias en `project.xcproj`, `AdbKeyStore.swift`, colas GCD y lecturas dinámicas. |
| Identidad `AndariumX` (`com.andariumx.app`) | **Pendiente (Fase 1)** | No aplicada todavía por restricción de Fase 0. |
| Compilación reproducible en GitHub Actions (`xcode-27`) | **Pendiente (Fase 1)** | Workflow aún no creado ni ejecutado. |
| Gestión multi-sistema y perfiles vinculados | **Pendiente (Fase 2)** | Diseño inicial documentado en `SYSTEMS_AND_PROFILES.md`. |
| Primer arranque de `Pixel Edition` | **Pendiente (Fase 3)** | Sin cambios en imágenes Android todavía. |
| Integración de GApps | **Pendiente (Fases 4–5)** | Sujeta a recursos autorizados y arranque estable previo. |

## Pruebas realizadas hasta la fecha

- **Comprobación de estado Git y estructura de archivos** (verificación de remotes, ramas, historial base y referencias a `com.imxieyi`).
- **No se han ejecutado compilaciones CMake/Xcode ni pruebas de runtime** en esta fase de inicialización desde Windows.

## Bloqueos / Dependencias externas actuales

1. **Aprobación del usuario** del informe de inicialización para autorizar el inicio de la **Fase 1**.
2. **Definición de recursos de Fase 1** (ver [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md)): origen de artefactos precompilados (`Andarium-1.3-20.ipa` o compilación desde fuente), datos del iPhone/sideloading del usuario y confirmación sobre el uso de `xcode-27` en GitHub Actions (visibilidad pública/privada del fork).
