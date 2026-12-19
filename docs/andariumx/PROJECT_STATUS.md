# Estado del proyecto — AndariumX

**Última actualización:** 2026-12-19  
**Fase actual:** Fase 2 — **Implementación y compilación CI completadas (Hitos 2A, 2B, 2C y 2D en verde)**; pendiente **prueba física única agrupada** en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore gratuita) para dar por validada la Fase 2.  
**Rama activa:** `develop` (sincronizada con `origin/develop` y predeterminada en GitHub; `main` intacta en `44ad76c2b`).

## Entorno confirmado del propietario

- **Equipo de desarrollo:** Windows
- **Dispositivo de pruebas principal:** iPhone 17 Pro Max (modelo `A3526`), `iOS 27.3 RC` *(sin limitar compatibilidad artificialmente a este modelo)*
- **Sideloading y firma:** SideStore con Apple ID gratuita
- **Repositorio GitHub:** Público (`asclepiotwo/AndariumX`)
- **Artefactos base:** `Andarium-1.3-20.ipa` oficial verificado (`1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`) y consumido automáticamente en GitHub Actions desde su release público.

## Resumen de estado

| Área | Estado | Evidencia / Notas |
| --- | --- | --- |
| Fase 0 — Inicialización, `.gitignore`, jerarquía de autoridad (`ADR-006`) y push inicial | **Completado** | Commits `053540c9c`, `514bd144e`. |
| Fase 1 — Auditoría técnica exhaustiva (12 documentos en `docs/andariumx/`) | **Completado y aprobado** | Commits `87cb3b960`, `f0ab4f5bf`; `ADR-009` y `ADR-010` aprobadas. |
| Fase 2 / Hito 2A — Compilación de referencia y fixes CI (`xcode-27`) | **Completado en CI** | Ejecución [`50550665138`](https://github.com/asclepiotwo/AndariumX/actions/runs/50550665138) (`e1470b6a4`): IPA de referencia `AndariumX-ref-Release-1.3-20-e1470b6a4-unsigned.ipa` (artefacto `andariumx-ipa-Release-8`) + fix fallback `.apk` en `002012fab`. |
| Fase 2 / Hito 2B — Identidad independiente (`AndariumX` / `com.andariumx.app`) | **Completado y verificado en CI** | Commit `c3f9224df`: Bundle IDs, `CFBundleDisplayName`, `AdbKeyStore` (`com.andariumx.app.adb-key`), colas GCD y `SideloadSourceTests` adaptado. |
| Fase 2 / Hito 2C — Fundamentos multisistema y aislamiento | **Completado y verificado en CI** | Commit `11d531a59`: `Systems.swift`, `VirtualMachines.swift` (`systemID` + migración retrocompatible), `AppEntry.swift` (`validateBoot`) y `SystemsTests.swift`. |
| Fase 2 / Hito 2D — IPA final `AndariumX` + validación CI completa | **IPA listo en GitHub Actions; falta prueba física** | Commit `4548dcb3e`, ejecución [`50552497900`](https://github.com/asclepiotwo/AndariumX/actions/runs/50552497900) **100% en verde**. Artefacto [`andariumx-ipa-Release-9`](https://github.com/asclepiotwo/AndariumX/actions/runs/50552497900/artifacts/17335229065) (`AndariumX-Release-1.3-20-4548dcb3e-unsigned.ipa`, SHA-256 `a509b83900ed98bb5359f31e8ee1b455244af189c5fb28dd52161532654804ba`). |
| Fases 3–5 — `Pixel Edition` arranque, root/ADB y GApps | **Pendiente (esperando aprobación)** | No iniciar hasta completar la prueba física de Fase 2 y recibir autorización explícita. |

## Pruebas automatizadas realmente ejecutadas (ejecución `50552497900`, commit `4548dcb3e`)

- **Localización y catálogos (`localization.py check`):** **PASS** (`the String Catalogs are complete`).
- **`GuestHostCore` (`swift test` en `xcode-27`):** **820 / 820 PASS** (`785` tests en `72` suites en paralelo + `35` tests de `UpdateNoticeTests` en `--no-parallel`), incluyendo `SideloadSourceTests` adaptado verificando `com.andariumx.app`.
- **`AndariumCore` (`swift test` en `xcode-27`):** **4617 / 4617 PASS** en `349` suites (`729.485 s`, `2` known issues esperados), incluyendo los nuevos `SystemsTests` y `SendFeedbackFilesTests`.
- **Compilación `Release` + verificaciones de bundle e IPA (`xcode-27`):** **PASS** (`8m 26s`): `CFBundleIdentifier=com.andariumx.app`, `CFBundleDisplayName=AndariumX`, `stikdebug` en `LSApplicationQueriesSchemes`, 5 frameworks y `andarium-system/` presentes, `check-no-fexcore.py` / `check-no-x86-engine.py` / `check-no-aot-diagnostics.py` limpios en 6 binarios.
- **Pruebas físicas en iOS real:** **NO ejecutadas todavía** (pendientes en la sesión de pruebas del propietario sobre iPhone 17 Pro Max `A3526`).
