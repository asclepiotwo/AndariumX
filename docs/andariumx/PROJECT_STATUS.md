# Estado del proyecto — AndariumX

**Última actualización:** 2026-12-19  
**Fase actual:** Fase 2 autorizada — **Hito 2A (Compilación de referencia en GitHub Actions)**: preparado y subido a `origin/develop`, pendiente de cambio de rama predeterminada a `develop` en GitHub y primera ejecución manual en `xcode-27`.  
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
| Fase 1 — Auditoría técnica exhaustiva (12 documentos en `docs/andariumx/`) | **Completado y aprobado** | `ADR-009` (Estrategia D híbrida) y política pública (`ADR-010`) aprobadas. |
| Fase 2 / Hito 2A — Workflow CI de compilación de referencia (`xcode-27`) | **Preparado, listo para ejecutar** | [`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml) usa URL oficial pública + SHA-256 + `Release` (conserva JIT/AOT) + artefacto 7 días. |
| Fase 2 / Hito 2B — Identidad `AndariumX` (`com.andariumx.app`) | **Siguiente tras Hito 2A** | Se aplicará tras validar la compilación de referencia en `xcode-27`. |
| Fase 2 / Hito 2C — Fundamentos multisistema y aislamiento | **Pendiente (tras Hito 2B)** | `SystemDescriptor`, `SystemCatalog`, `systemID` en perfiles y tests unitarios. |
| Fase 2 / Hito 2D — IPA final AndariumX para SideStore + prueba física | **Pendiente (fin de Fase 2)** | Generación tras Hito 2C + lista ordenada de pruebas en iPhone 17 Pro Max (`A3526`). |
| Fases 3–5 — `Pixel Edition` arranque, root/ADB y GApps | **Pendiente (tras Fase 2)** | No iniciar sin autorización explícita al cierre de Fase 2. |

## Pruebas realizadas hasta la fecha

- Auditoría estática, verificación de metadatos de `Andarium-1.3-20.ipa` y ejecución en Windows de `python -B Andarium/scripts/localization.py check` (en verde).
- **Pendiente de primera ejecución real en GitHub Actions (`xcode-27`):** `swift test` (`GuestHostCore`, `AndariumCore`), `xcodebuild` y checks de binario sobre el `.app` construido.

## Bloqueos / Acciones requeridas para ejecutar Hito 2A

1. **Establecer `develop` como rama predeterminada en GitHub** (o autenticar `gh` CLI) para habilitar el botón **Run workflow** en Actions sobre `develop` (sin modificar `main`).
2. **Confirmación de RAM máxima y JIT en el Andarium 1.3 original del propietario:** recomendada para las pruebas físicas de Hito 2D (no bloquea los hitos de compilación 2A–2C).
