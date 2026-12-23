# Estado del proyecto — AndariumX

**Última actualización:** 2026-12-23  
**Fase actual:** **Fase 3 aprobada y cerrada oficialmente** tras validación física real en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore cuenta gratuita, BariStore JIT, `Doctor overall: PASS`). **Fase 4 (Correcciones físicas de Fase 3 + pipeline GApps Etapa 1)** implementada y verificada en Windows/WSL2; ejecutando verificación final de CI (`test_scope: full`, `Release`) en `xcode-27` y pendiente prueba física de GApps Etapa 1 en el iPhone.  
**Rama activa:** `develop` (predeterminada en GitHub y sincronizada con `origin/develop`; `main` intacta en `44ad76c2b`).

## Cierre oficial de la Fase 3 (verificado en dispositivo físico real)

- **Dispositivo:** iPhone 17 Pro Max (`A3526`), `iOS 27.3 RC`, SideStore (cuenta Apple gratuita), JIT vía **BariStore**
- **`Doctor overall`:** **PASS (`source=andariumx-diag`)**
- **RAM efectiva:** **`3998 MiB`** en **`4 vCPUs`** (`memory_ok = True`)
- **Identidad y módulo:** `identity_applied = True`, `module_state = active`, **`Magisk 31.1:MAGISK:R`**, reinicio limpio sin bootloop
- **Seguridad y HALs intactos:** `SELinux Enforcing`, `ro.hardware = cutf_cvm`, `ro.hardware.egl = kernarium`, `ro.hardware.vulkan = virtio`
- **3 fallos físicos cazados en Fase 3 (corregidos en Bloque 4A de Fase 4):**
  1. Cartel flotante `ADB LAN` solapando estadísticas en `SessionView.swift`.
  2. `ADB LAN` colgado en `device offline` tras reinicio en caliente de Android (`svc power reboot`).
  3. Fallo de separador de rutas `\` vs `/` en `tests/tooling/andarium/test_localization.py` en Windows.

## Cierre oficial de la Fase 2 (verificado en dispositivo físico real)

- **Dispositivo:** iPhone 17 Pro Max (`A3526`), `iOS 27.3 RC`, SideStore (cuenta Apple gratuita)
- **Instalación y arranque:** **PASS** (con y sin JIT)
- **JIT:** **PASS** (**58 FPS**) usando el activador externo **BariStore** sin depender de la multitarea de LiveContainer (elimina solapamiento de barras de estado y pérdida de estadísticas de RAM)
- **RAM efectiva:** **PASS** (**4 GiB** reales confirmados)
- **Root (Magisk 31.1):** **PASS** (verificado en Termux)
- **Perfiles múltiples y aislamiento básico:** **PASS**
- **ADB por red local desde Windows:** **PASS**

## Resumen de estado

| Área | Estado | Evidencia / Notas |
| --- | --- | --- |
| Fases 0–1 — Inicialización, gobernanza (`ADR-006`, `ADR-010`) y auditoría técnica | **Completado y aprobado** | 16 docs base + 12 docs de auditoría en `docs/andariumx/`. |
| Fase 2 — Identidad `com.andariumx.app`, fundamentos multisistema y prueba física | **Aprobada y cerrada** | 4 GiB RAM, JIT 58 FPS (BariStore), Magisk 31.1, perfiles y ADB LAN en `A3526`. |
| Fase 3 / Track 1 & 6 (iOS/Core/UI) — Marca `AndariumX`, `SystemRepository`, política AOT, selector y vistas | **Completado y verde en CI** | Commit `8817472e8`: `InfoPlist.xcstrings` + `Localizable.xcstrings` (6 idiomas), `AndariumXSystemsView`, `HardwareProfileView`, indicador `ADB LAN`, `SystemsTests` + `SystemRepositoryTests`. |
| Fase 3 / Track 2 — `Pixel Edition v0.1` blindado (`profiles/`, `pixel-edition/`) | **Completado y verde en CI** | Commit `793a1efdb`: `pixel-10-pro.json`, módulo Magisk con guardia anti-bootloop, `andariumx-diag` y validador determinista. |
| Fase 3 / Track 3 — CLI Windows (`tools/pixel-dev/andariumx_dev.py`) | **Completado y verde en CI** | Commit `fe20fadcc`: `build-module`, `deploy`, `doctor`, `rollback`, `logcat`, `inspect-gapps` + 22 tests. |
| Fase 3 / Track 5 — Auditoría EROFS solo lectura (`CP2A.260605.016`) | **Completado** | Commit `339a8b9db`: [`GAPPS_INTEGRATION_BLUEPRINT.md`](GAPPS_INTEGRATION_BLUEPRINT.md); cero colisiones de propiedades; limpieza WSL2 verificada. |
| Fase 3 / Track 6 parte 3 — Blueprint de Hardware Virtual | **Completado** | Commit `65edc47f9`: [`VIRTUAL_HARDWARE_BLUEPRINT.md`](VIRTUAL_HARDWARE_BLUEPRINT.md) (`vsock 703` / `KNKS` v1 + 15 HALs). |
| Fase 3 / Track 4 — CI `fast`/`full`, docs, ADRs y solicitud GApps Fase 4 | **Aprobada y cerrada** | Run [`51367401090`](https://github.com/asclepiotwo/AndariumX/actions/runs/51367401090) (`65edc47f9`) y prueba física `Doctor overall: PASS` (`A3526`). |
| Fase 4 / Bloque 4A — Fixes físicos de Fase 3 + atribución upstream + fix Windows | **Implementado** | Commit `59c1278b4`: eliminado cartel flotante `ADB LAN` (`SessionView.swift`), indicador solo en `Settings.swift`, reset/disconnect en `AdbNetworkBridge`/`LiveRuntime`/`Model` + 2 tests Swift, crédito a `imxieyi/Kernarium` en `Acknowledgements.swift` (`Localizable.xcstrings`, 6 idiomas) y `.as_posix()` en `localization.py`. |
| Fase 4 / Bloque 4B — Pipeline GApps Etapa 1 (`build-gapps-module`), `gapps_status` y `device offline` | **Implementado y validado localmente** | Commit `8a5cd5015`: `andariumx-diag` con `gapps_status`, `andariumx_dev.py` con reconexión `device offline`, `doctor` ampliado, `build-gapps-module` (soporta APEX EROFS de Android 17 + `privapp-permissions` estricto + anti-bootloop independiente de 3 intentos), `deploy`/`rollback --module pixel\|gapps`; 32/32 tests Python (Windows y WSL2), 8/8 `pixel-edition` y módulo local `dist/andariumx-pixel-gapps-v0.1.0.zip` (ignorado en Git) generado desde el paquete real `MindTheGapps-17.0.0-arm64`. |

## Pruebas automatizadas verificadas (run `51367401090`, commit `65edc47f9`, `test_scope=full`, `Release`)

- **`localization.py check`:** **PASS** (`the String Catalogs are complete`, 6 idiomas).
- **`validate_pixel_edition.py`:** **PASS**.
- **`pixel-edition/tests`:** **8 / 8 PASS** (macOS `/bin/sh` en CI + verificación previa en WSL2 `/bin/sh`).
- **`tools/pixel-dev/tests`:** **22 / 22 PASS**.
- **`GuestHostCore` (`swift test` en `xcode-27`):** **820 / 820 PASS** (`785` en 72 suites + `35` de `UpdateNoticeTests` con `--no-parallel`).
- **`AndariumCore` (`swift test` en `xcode-27`):** **4619 / 4619 PASS** en `350` suites (`593.569 s`, `2` known issues esperados), incluyendo `SystemsTests`, `SystemRepositoryTests` y `SendFeedbackFilesTests`.
- **`Build iOS IPA (Release)` (`6m 38s`, caché `DerivedData` restaurada):** **PASS** — `CFBundleIdentifier=com.andariumx.app`, `CFBundleDisplayName=AndariumX`, 5 frameworks + `andarium-system/`, `check-no-fexcore.py` / `check-no-x86-engine.py` / `check-no-aot-diagnostics.py` limpios en 6 binarios.
- **IPA candidato único de Fase 3 (retención 7 días):** `AndariumX-Release-1.3-20-65edc47f9-unsigned.ipa` (`1276138628` B, SHA-256 `4f285038e42693a3d7e15b5459ca9e44015a25ca2d2f948ee55f7fb2b37a233e`), zip artefacto `andariumx-ipa-Release-10` (ID `17676633380`, `1275770663` B, SHA-256 `8eb34ee3e56d6e5ad36c8afc4db76c40b74b4a115af743b1a598fae17c9fa62a`).
- **Pendiente de ejecución real:** prueba física agrupada del IPA de Fase 3 en el iPhone 17 Pro Max (`A3526`) y despliegue en vivo de `Pixel Edition v0.1` vía `andariumx_dev.py`.
