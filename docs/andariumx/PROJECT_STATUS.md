# Estado del proyecto — AndariumX

**Última actualización:** 2026-12-19  
**Fase actual:** Fase 1 — Auditoría técnica exhaustiva y preparación CI (completada, en espera de aprobación del usuario para iniciar Fase 2).  
**Rama activa:** `develop` (sincronizada con `origin/develop`; `main` intacta en `44ad76c2b`).

## Entorno confirmado del propietario

- **Equipo de desarrollo:** Windows
- **Dispositivo de pruebas principal:** iPhone 17 Pro Max (modelo `A3526`), `iOS 27.3 RC` *(sin limitar compatibilidad artificialmente a este modelo)*
- **Sideloading y firma:** SideStore con Apple ID gratuita
- **Repositorio GitHub:** Público (`asclepiotwo/AndariumX`)
- **Artefactos base:** `Andarium-1.3-20.ipa` recibido e inspeccionado localmente (`1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`), verificados sus 5 frameworks y `andarium-system/` (prohibido subirlo a Git o publicarlo).

## Resumen de estado

| Área | Estado | Notas |
| --- | --- | --- |
| Fase 0 — Inicialización, `.gitignore`, jerarquía de autoridad (`ADR-006`) y push inicial | **Completado** | `origin/develop` sincronizada; política permanente de control de versiones documentada. |
| Fase 1 — Auditoría técnica exhaustiva (12 documentos en `docs/andariumx/`) | **Completado** | Cubre arquitectura, Android 17/EROFS, viabilidad Pixel, hardware virtual, GApps, matriz de funciones, perfiles, root/ADB, compilación, pruebas, recursos y riesgos. |
| Fase 1 — Workflow GitHub Actions (`xcode-27`, `workflow_dispatch`) | **Preparado (sin ejecutar)** | Creado [`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml). Primera ejecución/compilación reservada para Fase 2. |
| Identidad `AndariumX` (`com.andariumx.app`) | **Pendiente (Fase 2)** | Auditada al detalle en [`BUILD_AUDIT.md`](BUILD_AUDIT.md); sin cambios aplicados todavía en el código/Xcode. |
| Gestión multi-sistema y perfiles vinculados | **Pendiente (Fase 2–3)** | Arquitectura conceptual en [`SYSTEM_PROFILE_ARCHITECTURE.md`](SYSTEM_PROFILE_ARCHITECTURE.md). |
| Primer arranque de `Pixel Edition` y GApps | **Pendiente (Fases 3–5)** | Estrategia híbrida recomendada en [`PIXEL_FEASIBILITY.md`](PIXEL_FEASIBILITY.md). |

## Pruebas realizadas hasta la fecha

- Auditoría estática sobre el árbol fuente, scripts de build, `project.xcproj`, `AndariumCore`, `GuestHost`, `Kernarium` y `android/lineage-24`.
- **No se han ejecutado compilaciones en Xcode/CMake ni pruebas en Simulador o iPhone físico** todavía (la compilación funcional comienza en Fase 2 tras aprobación).

## Bloqueos / Dependencias externas para iniciar Fase 2

1. **Aprobación explícita del usuario** de las decisiones propuestas en el informe de Fase 1 (especialmente Estrategia D Híbrida para Pixel Edition y flujo de compilación rápida en `xcode-27`).
2. **Provisión privada de `Andarium-1.3-20.ipa` para CI** (por ejemplo mediante secreto `PREBUILT_IPA_URL` apuntando a una ubicación privada accesible temporalmente por el runner) cuando se autorice ejecutar la primera build de Fase 2. Ver [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md).
