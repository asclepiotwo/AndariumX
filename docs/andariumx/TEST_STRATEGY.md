# Estrategia de pruebas y reducción de instalaciones (`TEST_STRATEGY.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Pirámide de validación previa antes de generar o instalar un IPA

1. **Análisis estático y políticas (Windows / Linux / macOS):**
   - Lint y formato (`check-style`), políticas de licencias y portabilidad (`check-tooling` / `repository-environment-portability` / `repository-license-headers`).
   - Verificación de catálogos de localización incluyendo español (`Andarium/scripts/localization.py`).
2. **Pruebas unitarias Swift y C++ sin iPhone (CI `xcode-27`):**
   - `swift test` en [`GuestHost/Core`](../../GuestHost/Core/Package.swift) y [`Andarium/AndariumCore`](../../Andarium/AndariumCore/Package.swift) (cubre perfiles `VirtualMachinesTests`, `Instance`, `ApkContainer`, `Adb`, `Root`, `Bluetooth`, `Clipboard`, `Speech`, `GuestKeyStore`).
   - `cmake --workflow --preset check-unit` cuando se modifique C++/runtime.
3. **Validación de imágenes, discos y manifiestos:**
   - `android/lineage-24/tools/ubd-disk.py verify --hash` para integridad GPT/EROFS.
   - `android/lineage-24/tools/verify-magisk-boot.py` para ramdisks `root/`.
   - `Andarium/scripts/stage-system-image.py` para estructura completa de `andarium-system`.
4. **Inspección de binarios e IPA antes de entregar:**
   - Comprobar `Info.plist` (`CFBundleIdentifier = com.andariumx.app`, `CFBundleDisplayName = AndariumX`, `LSApplicationQueriesSchemes = [stikdebug]`).
   - Comprobar `entitlements` embebidos con `codesign -d --entitlements :-` o `plutil`.
   - Verificar ausencia de `FEXCore`, motor x86_64 (`check-no-fexcore.py`, `check-no-x86-engine.py`) y rutas privadas (`check-release-archive.py`).
5. **UI / Flujos sin runtime en Simulador:**
   - Esquema `AndariumPreview` en Simulador para validar pantallas en español, selector de sistemas/perfiles y alertas.

## 2. Qué se actualiza sin reinstalar el IPA vs cuándo hay que recompilar

| Tipo de cambio | Mecanismo sin reinstalar IPA | ¿Requiere recompilar IPA? |
| --- | --- | --- |
| **APKs de Google, launchers, apps normales o de usuario** | `adb install` / `adb install-multiple` vía `AdbNetworkBridge` o importador de la app. | **No** `[VERIFIED]` |
| **Módulos Magisk, GApps systemless, `privapp-permissions`, overlays RRO, `build.prop` systemless** | `adb push` a `/data/adb/modules/` + reinicio in-process de Android (`adb reboot`). | **No** `[VERIFIED]` |
| **Propiedades de runtime Android, flags `settings put`, SELinux en pruebas (`setenforce` si aplica en dev)** | `adb shell` directo. | **No** `[VERIFIED]` |
| **Nueva imagen `system.img` / `partition-layout.json` de `Pixel Edition`** | **Posible tras Fase 2/3:** importar/actualizar carpeta en `Documents/` / Files -> `Library/Systems/pixel-edition/` desde la propia app AndariumX (requiere implementar el gestor de sistemas). | **No** (una vez implementado el soporte `Library/Systems/` en Fase 2/3) `[PROPOSED]` |
| **Cambios en UI SwiftUI, `AndariumCore`, `GuestHost`, Bundle ID, entitlements, `AdbKeyStore`** | — | **Sí** `[VERIFIED]` |
| **Cambios en motor C++ `darwin/`, `KRuntime_Android_6_18_4K`, kernel `6.18` o `UmlArm64Aot.framework`** | — | **Sí** `[VERIFIED]` |

## 3. Resultados verificados (cierre Fase 2 + CI Fase 3) y regla de veracidad

- **`[VERIFIED]` Cierre físico de Fase 2 en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore cuenta gratuita):**
  - Instalación y arranque (con y sin JIT): **PASS**.
  - JIT vía **BariStore** (sin multitarea de LiveContainer): **PASS** (**58 FPS**, sin solapamiento de barras de estado ni pérdida de estadísticas de RAM).
  - RAM efectiva confirmada: **4 GiB reales** (**PASS**).
  - Root (`Magisk 31.1` en Termux), perfiles múltiples/aislamiento básico y ADB por red local desde Windows: **PASS**.
- **`[VERIFIED]` Ejecución completa de Fase 3 en GitHub Actions (`xcode-27` — [`51367401090`](https://github.com/asclepiotwo/AndariumX/actions/runs/51367401090), commit `65edc47f9`, `test_scope=full`, `Release`):**
  - `python3 -B Andarium/scripts/localization.py check`: **PASS** (`the String Catalogs are complete`).
  - `python3 -B pixel-edition/validate_pixel_edition.py`: **PASS**.
  - `python3 -B -m unittest discover -s pixel-edition/tests -p "test_*.py" -v`: **8 / 8 PASS** (incluyendo subprueba runtime POSIX `sh`, también validada en WSL2).
  - `python3 -B -m unittest discover -s tools/pixel-dev/tests -p "test_*.py" -v`: **22 / 22 PASS**.
  - `GuestHostCore` (`swift test`): **820 / 820 PASS** (`785` en 72 suites + `35` de `UpdateNoticeTests` con `--no-parallel`).
  - `AndariumCore` (`swift test`): **4619 / 4619 PASS** en `350` suites (`593.569 s`, `2` known issues esperados), incluyendo `SystemsTests`, `SystemRepositoryTests` y `SendFeedbackFilesTests`.
  - `Build iOS IPA (Release)` (`6m 38s`): `CFBundleIdentifier=com.andariumx.app`, `CFBundleDisplayName=AndariumX`, 5 frameworks, `andarium-system/`, `check-no-*` limpios en 6 binarios y artefacto `andariumx-ipa-Release-10` (`AndariumX-Release-1.3-20-65edc47f9-unsigned.ipa`, SHA-256 `4f285038e42693a3d7e15b5459ca9e44015a25ca2d2f948ee55f7fb2b37a233e`) — **PASS**.
- **`[VERIFIED]` Cierre físico de Fase 3 en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore cuenta gratuita, BariStore JIT):**
  - `Doctor overall: PASS (source=andariumx-diag)` con `3998 MiB` RAM / `4 vCPUs`, `identity_applied = True`, `module_state = active`, `Magisk 31.1:MAGISK:R`, `SELinux Enforcing` y HALs `cutf_cvm`/`kernarium`/`virtio` intactos.
  - Hallazgos físicos corregidos en Fase 4: cartel flotante `ADB LAN` en `SessionView.swift`, estado `device offline` tras reinicio en caliente y fallo de separador `\` en `test_localization.py` en Windows.
- **`[VERIFIED]` Validación local de Fase 4 (Windows + WSL2, commits `59c1278b4` y `8a5cd5015`):**
  - `python -B Andarium/scripts/localization.py check`: **PASS** (`the String Catalogs are complete`).
  - `python -B tests/tooling/andarium/test_localization.py`: **215 tests -> OK (15 skipped, 0 failures)** en Windows.
  - `pixel-edition/tests`: **8 / 8 PASS** (Windows y WSL2 `/bin/sh`) + `sh -n` y JSON válido verificado en `bin/andariumx-diag`.
  - `tools/pixel-dev/tests`: **32 / 32 PASS** (Windows y WSL2, incluyendo fixtures sintéticos NikGapps Core / MindTheGapps APEX, rechazo por falta de `privapp-permissions`, `SystemUI`/`Launcher3`/`SetupWizard`, reconexión `device offline`, `gapps_status` anonimizado y guardia anti-bootloop POSIX `sh` en vivo).
  - Auditoría real `inspect-gapps` y empaquetado local `build-gapps-module` sobre `MindTheGapps-17.0.0-arm64` (sin subir a Git): `WARNING` (0 `BLOCKER`, API 37 / Android 17, `aligned=63, misaligned=0`, 1 APEX), salida local `dist/andariumx-pixel-gapps-v0.1.0.zip` (`19` archivos, `325219655` B, SHA-256 `05ba71fe77bc11a9a04ce0c765d31262abf144502837813726f4b90023afdd12`).
- **`[VERIFIED]` Ejecución completa de Fase 4 en GitHub Actions (`xcode-27` — [`51398867787`](https://github.com/asclepiotwo/AndariumX/actions/runs/51398867787), commit `1a433bb82`, `test_scope=full`, `Release`):**
  - `localization.py check`: **PASS**; `validate_pixel_edition.py`: **PASS**; `pixel-edition/tests`: **8 / 8 PASS**; `tools/pixel-dev/tests`: **32 / 32 PASS**.
  - `GuestHostCore`: **820 / 820 PASS** (`785` + `35` `UpdateNoticeTests`).
  - `AndariumCore`: **4621 / 4621 PASS** en `350` suites (`628.314 s`, `2` known issues esperados), incluyendo los 2 nuevos tests de `AdbNetworkBridge`.
  - `Build iOS IPA (Release)` (`10m 22s`): `AndariumX-Release-1.3-20-1a433bb82-unsigned.ipa` (`1276150251` B, SHA-256 `23a5bd08b770707aa98d22f8845a2347b62fc0fa6292ad4b58d711bbd7468a7d`), artefacto `andariumx-ipa-Release-11` (ID `17692915901`).
- **`[VERIFIED]` Límite de cobertura sin dispositivo:** Las pruebas unitarias y de compilación CI de Fase 4 no sustituyen la instalación y prueba física de GApps Etapa 1 e inicio de sesión Google en el iPhone `A3526`.
