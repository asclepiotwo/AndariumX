# Auditoría de compilación, Bundle ID y GitHub Actions (`BUILD_AUDIT.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Requisitos técnicos de compilación verificados

| Componente | Especificación verificada | Fuente |
| --- | --- | --- |
| **Xcode y SDK** | **Xcode 27** (`project.xcproj` formato JSON de Xcode 27; `LSMinimumSystemVersion = 27.0`; target de despliegue `iOS 26.0+` y `macOS 27.0`). | `Andarium/README.md`, `Andarium/Config/Info.plist`, `AndariumCore/Package.swift` |
| **Runner GitHub Actions** | **`runs-on: xcode-27`** (Apple Silicon `arm64`, macOS 27 + Xcode 27, GA y gratuito en repositorios públicos estándar). | Consulta técnica web + requerimientos del proyecto |
| **Herramientas de compilación** | `CMake >= 3.27`, `Ninja`, `Python 3`, `xcodebuild`, `swift`, `otool`, `nm`, `strip`, `dsymutil`, `codesign`, `xcprojformatter`. | `AGENTS.md`, `Kernarium/scripts/package-ios-frameworks.sh` |
| **Arquitecturas** | `arm64` (dispositivo iOS físico, iPhone 17 Pro Max A3526). | `Andarium/Config/Info.plist` (`UIRequiredDeviceCapabilities`) |
| **Submódulos Git** | **Ninguno** (no hay `.gitmodules`); las dependencias externas se descargan o materializan mediante `dependencies/prepare.sh` (`manifest.tsv`). | `dependencies/prepare.sh`, raíz del repo |
| **Dependencias externas (`dependencies/`)** | Para dispositivo iOS Android: `apple-gpu-vulkan-experiment` (`MesaEGL`, `MesaGallium`, `KosmicKrisp`) y dependencias C++ del runtime (`dependencies/prepare.sh`). | `Kernarium/scripts/package-ios-frameworks.sh` |
| **Scripts de compilación** | 1) `cmake --preset kernarium-ios-device-android && cmake --build --preset kernarium-ios-device-android`<br>2) `Kernarium/scripts/package-ios-frameworks.sh --runtimes android`<br>3) `Andarium/scripts/stage-system-image.py`<br>4) `xcodebuild -project Andarium/Andarium.xcodeproj -scheme Andarium -destination 'generic/platform=iOS' ...` | `Andarium/README.md#build`, `CMakePresets.json` |
| **Binarios precompilados necesarios (ausentes en Git)** | Kernel `android-6.18` (`accepted-android-4k.env`), rootfs Android (`20261214-los24-r39`), blob AOT (`UmlArm64Aot.framework`) y frameworks Mesa/KosmicKrisp. | `android/lineage-24/metadata/*.env`, `kernel/mainline-6.18/artifacts/` |
| **Herramientas para generar IPA** | `xcodebuild` (`CODE_SIGNING_ALLOWED=NO` o archive) + empaquetado estándar ZIP (`Payload/AndariumX.app` -> `.ipa`) para SideStore. | `[PROPOSED]` / estándar iOS sideloading |
| **Entitlements requeridos** | `com.apple.developer.kernel.extended-virtual-addressing` y `com.apple.developer.kernel.increased-memory-limit` (`Andarium/Config/Andarium.entitlements`). | `Andarium/Config/Andarium.entitlements` |

## 2. Cambio de Bundle Identifier (`com.andariumx.app`) y SideStore con cuenta gratuita

### Auditoría completa de identificadores en el código `[VERIFIED]`
1. **`Andarium/Andarium.xcodeproj/project.xcproj`:**
   - Target `Andarium`: `PRODUCT_BUNDLE_IDENTIFIER = "com.imxieyi.andarium$(BUNDLE_IDENTIFIER_SUFFIX)"`, `INFOPLIST_KEY_CFBundleDisplayName = "Andarium"`.
   - Targets de test/preview: `com.imxieyi.AndariumTests`, `com.imxieyi.AndariumUITests`, `com.imxieyi.AndariumPreview`, `com.imxieyi.AndariumPreviewUITests`.
2. **Targets y Extensiones:** No existen App Extensions ni App Groups ni Keychain Access Groups explícitos en `Andarium.entitlements` ni en `project.xcproj`.
3. **Keychain y colas codificadas directamente:**
   - `Andarium/Andarium/Live/AdbKeyStore.swift:15`: `defaultTag = "com.imxieyi.andarium.adb-key"`. **Obligatorio** cambiar a `"com.andariumx.app.adb-key"` para que, si ambas apps se firman con el mismo Apple ID en SideStore, no compartan ni colisionen la clave RSA ADB en Keychain.
   - Colas `DispatchQueue` en `BluetoothRun.swift:24`, `LivePortForwarding.swift:131`, `LiveRuntime.swift:2289` y `:2714` (`com.imxieyi.andarium.*`) → cambiar a `com.andariumx.app.*`.
4. **Rutas de almacenamiento y caches:** `Library/Guest/`, `Library/Guests/`, `Application Support/` están dentro del sandbox de cada app. `MesaShaderCache.swift`, `MetalShaderCache.swift`, `Logger(subsystem:)` e `Info.plist` (`UpdateAppIdentifier`) leen `Bundle.main.bundleIdentifier` dinámicamente.
5. **Esquemas URL y JIT (`StikDebug`):** `Info.plist` declara `LSApplicationQueriesSchemes: [stikdebug]` (sin URL scheme entrante propio). `StikDebugLive.swift` lee `Bundle.main.bundleIdentifier` en tiempo de ejecución para construir `stikdebug://enable-jit?bundle-id=...`.

### Comportamiento con SideStore y cuenta Apple gratuita `[INFERRED]`
- **Coexistencia:** Con `com.andariumx.app` + `AdbKeyStore.defaultTag` actualizado, **AndariumX coexistirá sin conflictos** con el Andarium oficial (`com.imxieyi.andarium`) en el iPhone 17 Pro Max (`A3526`, iOS 27.3 RC).
- **Reescritura de Bundle ID por SideStore:** Al firmar con cuenta Apple gratuita, SideStore añade el Team ID al Bundle ID (p. ej. `com.andariumx.app.<TEAMID>` o sustituye el prefijo). Como `StikDebugLive.swift` consulta `Bundle.main.bundleIdentifier` dinámicamente (verificado incluso en `JitTests.swift:1148` con sufijos de Team ID), **JIT con StikDebug seguirá sabiendo a qué Bundle ID volver**.
- **Restricción crítica de entitlements en cuenta gratuita:** Las cuentas gratuitas de Apple Developer **no suelen incluir** `extended-virtual-addressing` (y a veces limitan `increased-memory-limit`), por lo que SideStore los elimina al firmar. Como se verificó en [`docs/architecture.md`](../../docs/architecture.md#memory-and-executable-code), sin EVA el cargador de Kernarium limita la RAM invitada a **`1536 MiB`** (`EntitlementNotice` en `AndariumCore` muestra aviso informativo pero permite arrancar).

## 3. Dos rutas de compilación en GitHub Actions (`xcode-27`)

Dado que el usuario autorizó reutilizar los artefactos precompilados de `Andarium-1.3-20.ipa`:

### Ruta A — Compilación rápida con artefactos precompilados de `Andarium-1.3-20.ipa` *(Recomendada para Fase 2)* `[PROPOSED]`
- **Qué hace:** Extrae de `Andarium-1.3-20.ipa` (proporcionado por el usuario mediante URL/almacenamiento privado temporal en `workflow_dispatch`, **nunca en Git**) los 5 `.framework` arm64 (`KRuntime_Android_6_18_4K`, `MesaEGL`, `MesaGallium`, `KosmicKrisp`, `UmlArm64Aot`) y el directorio `andarium-system/`.
- Envuelve los frameworks en estructura `.xcframework` compatible con `project.xcproj` (`.build/kernarium-xcframeworks/`) y coloca `andarium-system` en `.build/andarium-system/`.
- Compila los paquetes Swift (`AndariumCore`, `GuestHostCore`) y el esquema `Andarium` con `xcodebuild` (`CODE_SIGNING_ALLOWED=NO`) y empaqueta `Payload/AndariumX.app` en un `.ipa` sin firmar para SideStore.
- **Ventajas:** No requiere compilar LLVM/Mesa/KosmicKrisp/kernel en cada build, reduce tiempo de ~40–60 min a pocos minutos y evita límites de caché.

### Ruta B — Compilación completa desde fuente (`CMake + dependencies/prepare.sh`) *(Para cuando se modifique C++/runtime)* `[VERIFIED]`/`[PROPOSED]`
- Ejecuta `dependencies/prepare.sh`, `cmake --preset kernarium-ios-device-android`, `package-ios-frameworks.sh --runtimes android`, `stage-system-image.py` y `xcodebuild`.
- Necesitará caché agresiva (`actions/cache@v4`) para `.build/dependency-cache`, `.build/dependencies` y `DerivedData`, además de aportar el artefacto del kernel `android-6.18` y el release Android.

## 4. Tamaño, almacenamiento, cachés y problemas previsibles en GitHub Actions

- **`[VERIFIED]` Tamaños aproximados:** Repositorio Git ~500 MB; IPA final ~1.5 GB (reportado por el usuario; `source.json` lista 1.27 GB para 1.3-20).
- **`[INFERRED]` Espacio en runner y límites de GitHub Actions:**
  - Los runners estándar macOS tienen espacio limitado (habitualmente ~14 GB libres en `/` o `/Users/runner`; comprobar espacio real con `df -h` en el primer `verify-env-and-tests`). En Ruta A se consume poco espacio (~4–5 GB incluyendo IPA temporal y DerivedData); en Ruta B con Mesa/LLVM hay que vigilar el disco libre.
  - **Caché:** El límite total de caché por repositorio público en GitHub Actions es **10 GB**. Para Ruta A basta cachear `DerivedData` / SwiftPM (< 1 GB).
  - **Artefactos públicos y privacidad:** Un repositorio público expone los `actions/upload-artifact` a usuarios autenticados en GitHub. Por ello: (1) nunca incluir componentes propietarios de Google ni certificados en los artefactos de CI, y (2) usar retención mínima (`retention-days: 1` o descarga privada) incluso para los builds base de Fase 2.
  - **Build phases de Release vs Debug:** En `project.xcproj:202-206`, la configuración `Release` ejecuta `scripts/check-embedded-artifacts.py` y `scripts/check-release-archive.py`, que fallarán si falta `accepted-release` o si cambia el hash del commit sin actualizar `.env`; inicialmente conviene validar `Debug` (`CODE_SIGNING_ALLOWED=NO`) o ajustar las puertas de verificación en Fase 2.

- **`[VERIFIED]` Verificación sobre `Andarium-1.3-20.ipa` oficial (`1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`):** Se ha comprobado directamente la estructura interna del IPA, confirmando que `Payload/Andarium.app/Frameworks/` contiene exactamente los 5 frameworks requeridos (`KRuntime_Android_6_18_4K.framework`, `MesaEGL.framework`, `MesaGallium.framework`, `KosmicKrisp.framework`, `UmlArm64Aot.framework`) y que `Payload/Andarium.app/andarium-system/` incluye la imagen completa `20261214-los24-r39` con `root/`, coincidiendo 1:1 con lo que espera el workflow `.github/workflows/build-andariumx-ios.yml`.

## 5. Workflow preparado en `.github/workflows/build-andariumx-ios.yml`

Se ha preparado (sin ejecutar todavía) un workflow con `workflow_dispatch` sobre `runs-on: xcode-27` con dos modos:
- `verify-env-and-tests`: comprueba versiones de Xcode/SDK/CMake/Ninja/Python, espacio libre en disco, ejecuta `swift test` de `GuestHostCore` y `AndariumCore` y valida scripts de política. No requiere IPA ni recursos externos.
- `build-unsigned-ipa-prebuilt`: toma el IPA oficial autorizado desde un parámetro secreto/privado (`PREBUILT_IPA_URL` en Secrets de GitHub, nunca en el YAML), extrae los frameworks y `andarium-system` en `.build/`, compila la app iOS sin firmar y genera el `.ipa` sin firmar para SideStore.
