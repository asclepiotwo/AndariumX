# Auditoría de compilación, Bundle ID y GitHub Actions (`BUILD_AUDIT.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Requisitos técnicos de compilación verificados

| Componente | Especificación verificada | Fuente |
| --- | --- | --- |
| **Xcode y SDK** | **Xcode 27.1** (`Build version 27A9275`, `iOS 27.1 SDK` / `iphoneos27.1`, `macOS 27.0 SDK`, `Apple Swift 6.4`) verificado en CI; `project.xcproj` formato JSON de Xcode 27; `LSMinimumSystemVersion = 27.0`; target de despliegue `iOS 26.0+`. | Runner `xcode-27` (run `50552497900`), `Andarium/Config/Info.plist`, `AndariumCore/Package.swift` |
| **Runner GitHub Actions** | **`runs-on: xcode-27`** (`xcode-27-arm64`, macOS `27.0.1`, ~`42 GiB` libres verificados por `df -h`). Actions actualizadas a Node.js 24 (`actions/checkout@v5`, `actions/cache@v5`, `actions/upload-artifact@v6`). | Logs CI (`50550665138`, `50552497900`) |
| **Herramientas de compilación** | `CMake >= 3.27`, `Ninja`, `Python 3`, `xcodebuild`, `swift`, `otool`, `nm`, `strip`, `dsymutil`, `codesign`, `xcprojformatter`. | `AGENTS.md`, `Kernarium/scripts/package-ios-frameworks.sh` |
| **Arquitecturas** | `arm64` (dispositivo iOS físico, iPhone 17 Pro Max A3526). | `Andarium/Config/Info.plist` (`UIRequiredDeviceCapabilities`) |
| **Submódulos Git** | **Ninguno** (no hay `.gitmodules`); las dependencias externas se descargan o materializan mediante `dependencies/prepare.sh` (`manifest.tsv`). | `dependencies/prepare.sh`, raíz del repo |
| **Dependencias externas (`dependencies/`)** | Para dispositivo iOS Android: `apple-gpu-vulkan-experiment` (`MesaEGL`, `MesaGallium`, `KosmicKrisp`) y dependencias C++ del runtime (`dependencies/prepare.sh`). | `Kernarium/scripts/package-ios-frameworks.sh` |
| **Scripts de compilación** | 1) `cmake --preset kernarium-ios-device-android && cmake --build --preset kernarium-ios-device-android`<br>2) `Kernarium/scripts/package-ios-frameworks.sh --runtimes android`<br>3) `Andarium/scripts/stage-system-image.py`<br>4) `xcodebuild -project Andarium/Andarium.xcodeproj -scheme Andarium -destination 'generic/platform=iOS' ...` | `Andarium/README.md#build`, `CMakePresets.json` |
| **Binarios precompilados necesarios (ausentes en Git)** | Kernel `android-6.18` (`accepted-android-4k.env`), rootfs Android (`20261214-los24-r39`), blob AOT (`UmlArm64Aot.framework`) y frameworks Mesa/KosmicKrisp. | `android/lineage-24/metadata/*.env`, `kernel/mainline-6.18/artifacts/` |
| **Herramientas para generar IPA** | `xcodebuild` (`CODE_SIGNING_ALLOWED=NO` o archive) + empaquetado estándar ZIP (`Payload/AndariumX.app` -> `.ipa`) para SideStore. | `[PROPOSED]` / estándar iOS sideloading |
| **Entitlements requeridos** | `com.apple.developer.kernel.extended-virtual-addressing` y `com.apple.developer.kernel.increased-memory-limit` (`Andarium/Config/Andarium.entitlements`). | `Andarium/Config/Andarium.entitlements` |

## 2. Cambio de Bundle Identifier (`com.andariumx.app`) y SideStore con cuenta gratuita

### Auditoría completa de identificadores implementados en Fase 2B `[VERIFIED]`
1. **`Andarium/Andarium.xcodeproj/project.xcproj`:**
   - Target `Andarium`: `PRODUCT_BUNDLE_IDENTIFIER = "com.andariumx.app$(BUNDLE_IDENTIFIER_SUFFIX)"`, `INFOPLIST_KEY_CFBundleDisplayName = "AndariumX"`.
   - Targets de test/preview: `com.andariumx.app.Tests`, `com.andariumx.app.UITests`, `com.andariumx.app.Preview` (`CFBundleDisplayName = "AndariumX"`), `com.andariumx.app.PreviewUITests`.
2. **Targets y Extensiones:** No existen App Extensions ni App Groups ni Keychain Access Groups explícitos en `Andarium.entitlements` ni en `project.xcproj`.
3. **Keychain y colas actualizadas (`c3f9224df`):**
   - [`AdbKeyStore.swift:15`](../../Andarium/Andarium/Live/AdbKeyStore.swift#L15): `defaultTag = "com.andariumx.app.adb-key"`, `label = "AndariumX debugging key"`.
   - Colas `DispatchQueue` en `BluetoothRun.swift:24`, `LivePortForwarding.swift:131`, `LiveRuntime.swift:2289` y `:2714` actualizadas a `com.andariumx.app.*`.
   - `Andarium/scripts/capture-screens.py:86` actualizado a `"com.andariumx.app.Preview"`.
4. **Rutas de almacenamiento, caches y actualizaciones:** `Library/Guest/`, `Library/Guests/`, `Application Support/` están dentro del sandbox de cada app. `MesaShaderCache.swift`, `MetalShaderCache.swift`, `Logger(subsystem:)` leen `Bundle.main.bundleIdentifier` dinámicamente. `UPDATE_NOTICE` permanece desactivado en `Release` (sin `Update.local.xcconfig`), y [`SideloadSourceTests.swift`](../../GuestHost/Core/Tests/GuestHostCoreTests/Update/SideloadSourceTests.swift) verifica que `com.andariumx.app` no coincide con `sideload/source.json`.
5. **Esquemas URL y JIT (`StikDebug`):** `Info.plist` declara `LSApplicationQueriesSchemes: [stikdebug]`. `StikDebugLive.swift` lee `Bundle.main.bundleIdentifier` dinámicamente (`stikdebug://enable-jit?bundle-id=...`).

### Comportamiento con SideStore y cuenta Apple gratuita `[INFERRED]`
- **Coexistencia:** Con `com.andariumx.app` + `AdbKeyStore.defaultTag` actualizado, **AndariumX coexistirá sin conflictos** con el Andarium oficial (`com.imxieyi.andarium`) en el iPhone 17 Pro Max (`A3526`, iOS 27.3 RC).
- **Reescritura de Bundle ID por SideStore:** Al firmar con cuenta Apple gratuita, SideStore añade el Team ID al Bundle ID (p. ej. `com.andariumx.app.<TEAMID>` o sustituye el prefijo). Como `StikDebugLive.swift` consulta `Bundle.main.bundleIdentifier` dinámicamente (verificado incluso en `JitTests.swift:1148` con sufijos de Team ID), **JIT con StikDebug seguirá sabiendo a qué Bundle ID volver**.
- **Restricción crítica de entitlements en cuenta gratuita:** Las cuentas gratuitas de Apple Developer **no suelen incluir** `extended-virtual-addressing` (y a veces limitan `increased-memory-limit`), por lo que SideStore los elimina al firmar. Como se verificó en [`docs/architecture.md`](../../docs/architecture.md#memory-and-executable-code), sin EVA el cargador de Kernarium limita la RAM invitada a **`1536 MiB`** (`EntitlementNotice` en `AndariumCore` muestra aviso informativo pero permite arrancar).

## 3. Dos rutas de compilación en GitHub Actions (`xcode-27`)

Dado que el usuario autorizó reutilizar los artefactos precompilados de `Andarium-1.3-20.ipa`:

### Ruta A — Compilación rápida con artefactos precompilados de `Andarium-1.3-20.ipa` *(Recomendada para Fase 2)* `[VERIFIED]`/`[PROPOSED]`
- **Fuente oficial pública verificada:** `https://github.com/imxieyi/Kernarium/releases/download/andarium-1.3/Andarium-1.3-20.ipa` (`1,274,099,672` bytes, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`). `PREBUILT_IPA_URL` queda como override opcional.
- **Qué hace:** Descarga y verifica tamaño + SHA-256 antes de extraer los 5 `.framework` arm64 (`KRuntime_Android_6_18_4K`, `MesaEGL`, `MesaGallium`, `KosmicKrisp`, `UmlArm64Aot`) y el directorio `andarium-system/`.
- **Enlace sin headers ni módulos Swift/Clang `[VERIFIED]`:** Inspeccionado [`KernariumRuntimeLoader.mm`](../../GuestHost/Sources/KernariumRuntimeLoader.mm) y [`Andarium.xcodeproj/project.xcproj`](../../Andarium/Andarium.xcodeproj/project.xcproj): el target `Andarium` no enlaza estáticamente ni importa headers de los 5 `.framework`; los embebe en `Frameworks/` (o vía `embed-device-framework.sh`) y el loader carga `KRuntime_Android_6_18_4K` dinámicamente en tiempo de ejecución mediante `dlopen` (respaldado por `KernariumRuntime.h` en el propio repo). Por tanto, envolver los 5 `.framework` extraídos con `xcodebuild -create-xcframework` es técnicamente compatible con la compilación de Xcode.
- Compila los paquetes Swift (`AndariumCore`, `GuestHostCore`) y el esquema `Andarium` con `xcodebuild` (`CODE_SIGNING_ALLOWED=NO`) y empaqueta `Payload/Andarium*.app` en un `.ipa` sin firmar para SideStore.
- **Ventajas:** No requiere compilar LLVM/Mesa/KosmicKrisp/kernel en cada build, reduce el tiempo a pocos minutos y evita límites de caché.

### Comparativa `Debug` vs `Release` vs `AltStore` (JIT y AOT) `[VERIFIED]`
- **`Debug`:** Según [`JitDebugger.swift`](../../Andarium/Andarium/Live/JitDebugger.swift#L26-L42), bajo `#if DEBUG` `JitDebugger.serves` exige `ANDARIUM_JIT_DEBUGGER=1` en el entorno de lanzamiento; sin esa variable, no ofrece JIT ni llama a StikDebug (pensado para ejecutar bajo Xcode/lldb sin bloquearse en `brk #0xf00d`).
- **`Release`:** Habilita StikDebug/JIT por defecto (`serves` = true salvo `ANDARIUM_JIT_DEBUGGER=0`), mantiene AOT (`UmlArm64Aot`), optimización Swift `wholemodule`, gadgets, GPU, root y ADB. Además, las puertas de verificación de archivo en `project.xcproj:200-206` solo se ejecutan cuando `ACTION == install` (Archive), permitiendo `xcodebuild -configuration Release build` con `CODE_SIGNING_ALLOWED=NO`. Por ello **el workflow usa `Release` por defecto**.
- **`AltStore` (`Config/AltStore.xcconfig`):** Incluye `Release` pero define `ALTSTORE` y `NO_JIT`, eliminando `JitDebugger`, `stikdebug` de `Info.plist`, las notas JIT y añadiendo `.pal` al Bundle ID. No adecuada para AndariumX con SideStore + StikDebug.

### Ruta B — Compilación completa desde fuente (`CMake + dependencies/prepare.sh`) y artefactos `.tar.gz` oficiales `[VERIFIED]`
Cuando en futuras fases sea necesario recompilar C++/kernel/AOT desde fuente, el release oficial de `imxieyi/Kernarium` (`andarium-1.3`) publica también los 3 paquetes de artefactos oficiales:
1. **`android-6.18-arm64-4k-20261213-k61867r2-android-arm64.tar.gz`**: Kernel Android precompilado (`accepted-android-4k.env`). Se instala extrayéndolo bajo `.build/kernel/artifacts/` (`kernel/mainline-6.18/README.md`) antes de ejecutar `cmake --preset kernarium-ios-device-android`.
2. **`lineage24-mainline6.18-4k-20261214-los24-r39.tar.gz`**: Release Android aceptado (`accepted-release.env`). Se valida e instala con `android/lineage-24/tools/install-release.py --source <dir_extraido>` en `.build/android/releases/` y se prepara para la app con `Andarium/scripts/stage-system-image.py`.
3. **`lineage24-mainline6.18-4k-20261214-los24-r39-aot.tar.gz`**: Artefacto AOT aceptado (`accepted-aot.env`, blob v5). Se instala junto al release mediante `install-release.py --source <dir> --aot-artifact <dir_aot>` hacia `.build/android/aot/` y lo empaqueta `Kernarium/scripts/package-ios-frameworks.sh --runtimes android`.
- Ruta B necesitará caché agresiva (`actions/cache@v4`) para `.build/dependency-cache`, `.build/dependencies` y `DerivedData`.

## 4. Tamaño, almacenamiento, cachés y problemas previsibles en GitHub Actions

- **`[VERIFIED]` Tamaños aproximados:** Repositorio Git ~500 MB; IPA final ~1.5 GB (reportado por el usuario; `source.json` lista 1.27 GB para 1.3-20).
- **`[INFERRED]` Espacio en runner y límites de GitHub Actions:**
  - Los runners estándar macOS tienen espacio limitado (habitualmente ~14 GB libres en `/` o `/Users/runner`; comprobar espacio real con `df -h` en el primer `verify-env-and-tests`). En Ruta A se consume poco espacio (~4–5 GB incluyendo IPA temporal y DerivedData); en Ruta B con Mesa/LLVM hay que vigilar el disco libre.
  - **Caché:** El límite total de caché por repositorio público en GitHub Actions es **10 GB**. Para Ruta A basta cachear `DerivedData` / SwiftPM (< 1 GB).
  - **Artefactos públicos y retención:** En este proyecto público está autorizada la publicación de IPAs de desarrollo redistribuibles como artefactos de GitHub Actions con retención de **7 días** (sin secretos, claves privadas ni componentes de distribución restringida).
  - **Build phases de Release vs Debug:** En `project.xcproj:200-206`, `check-embedded-artifacts.py` y `check-release-archive.py` solo corren si `ACTION == install` (Archive). En `build` normal con `Release` se compila sin disparar la puerta de Archive, mientras nuestros pasos explícitos en CI verifican `check-no-fexcore.py`, `check-no-x86-engine.py`, `check-no-aot-diagnostics.py`, `Info.plist`, entitlements, frameworks y `andarium-system/`.

- **`[VERIFIED]` Verificación sobre `Andarium-1.3-20.ipa` oficial (`1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`):** Se ha comprobado directamente la estructura interna del IPA, confirmando que `Payload/Andarium.app/Frameworks/` contiene exactamente los 5 frameworks requeridos (`KRuntime_Android_6_18_4K.framework`, `MesaEGL.framework`, `MesaGallium.framework`, `KosmicKrisp.framework`, `UmlArm64Aot.framework`) y que `Payload/Andarium.app/andarium-system/` incluye la imagen completa `20261214-los24-r39` con `root/`, coincidiendo 1:1 con lo que espera el workflow `.github/workflows/build-andariumx-ios.yml`.

## 5. Workflow operativo en `.github/workflows/build-andariumx-ios.yml` `[VERIFIED]`

Configurado con `workflow_dispatch` sobre `runs-on: xcode-27` en dos jobs paralelos:
- **`Unit tests & static checks`:** ejecuta `localization.py check`, `swift test` de `GuestHostCore` (`UpdateNoticeTests` con `--no-parallel`) y `swift test` de `AndariumCore` (cacheando `.build/swiftpm-cache`).
- **`Build iOS IPA (Release)`** *(cuando `mode == build-unsigned-ipa-prebuilt`, configuración `Release` por defecto)*: descarga `Andarium-1.3-20.ipa` desde la URL oficial pública (o `PREBUILT_IPA_URL` opcional), valida tamaño `1274099672` B y SHA-256, extrae y envuelve los 5 `.xcframework` y `andarium-system/`, compila con `xcodebuild` (cacheando `.build/xcode-out/DerivedData`), exige `CFBundleIdentifier == com.andariumx.app`, `CFBundleDisplayName == AndariumX`, `stikdebug`, 5 frameworks, recursos Android y `check-no-*`, y empaqueta `AndariumX-<config>-<ver>-<build>-<sha>-unsigned.ipa` + `.sha256` + `BUILD_INFO.txt` con retención de 7 días.
- **`[VERIFIED]` Nota SDK 27.1 vs iOS 27.2+:** `xcode-27` incluye Xcode 27.1 (`iphoneos27.1`), mientras `MotionSensors.swift` comprobaba `CMMotionManager.authorizationStatus` (iOS 27.2+); se resolvió con invocación dinámica por selector (`ADR-011`).
