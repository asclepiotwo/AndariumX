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
- **`[VERIFIED]` Límite de cobertura sin dispositivo:** Las pruebas unitarias y de compilación CI de Fase 3 no sustituyen la prueba física en `A3526` del nuevo IPA, del selector visual ni del despliegue real de `Pixel Edition v0.1` vía `andariumx_dev.py`.
