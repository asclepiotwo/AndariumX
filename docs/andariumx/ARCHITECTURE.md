# Arquitectura — AndariumX

Este documento separa explícitamente los **hechos verificados** en el código fuente del repositorio (base Andarium 1.3 build 20 / commit `44ad76c2b`) de la **arquitectura propuesta** para AndariumX, todavía pendiente de diseño detallado e implementación.

---

## Parte I: Hechos verificados de Andarium y Kernarium

### 1. Capas de dependencia del motor (Darwin / CMake / Xcode)

Según [`docs/architecture.md`](../../docs/architecture.md) y [`Andarium/README.md`](../../Andarium/README.md):

```text
app (Andarium / Kernarium / GuestHost)
  -> emulator / device
emulator -> runtime / device / api
runtime -> cpu / memory / device contracts / platform
cpu -> memory / platform
memory -> platform
device -> memory / platform
```

- **Motor de ejecución CPU:** Kernarium ejecuta el kernel Linux ARM64 (`6.18`, páginas de 4 KiB sobre páginas de 16 KiB de Apple) de forma nativa en un único proceso iOS (sección `__TEXT,__uml_elf`), emulando el espacio de usuario ARM64/AArch32 con dos motores seleccionables: **gadgets** (solo datos, permitido sin debugger) o **JIT nativo** (en iOS físico requiere `UML_IOS_DEBUGGER_JIT` y región RX preparada mediante debugger externo como StikDebug hasta 400 MiB).
- **AOT (`UmlArm64Aot.framework`):** Reescribe bibliotecas arm64 y `boot*.oat` de Android en un blob de solo lectura verificado por SHA-256 contra cada página inmutable mapeada. Si se modifica `system.img`, los hashes AOT dejan de coincidir salvo que se regenere el artefacto AOT o se desactive (`ANDARIUM_AOT=0` / `android_aot_disabled`).
- **Límite de proceso:** Un proceso iOS ejecuta **un único invitado a la vez** (`AndariumProcess`). Cambiar de VM/perfil o salir tras un fallo requiere cerrar y reabrir la app (el apagado limpio libera la RAM invitada y permite volver a Home).

### 2. Contrato del sistema Android (LineageOS 24 / Android 17)

Según [`android/lineage-24/README.md`](../../android/lineage-24/README.md):

- **Dos discos exactos (`ubd0r` y `ubd1`):**
  - `guest/system.img` (solo lectura, GPT estático): `init_boot`, `recovery` (ramdisks boot-image-v4 sin kernel) y 5 particiones EROFS comprimidas con Zstandard (`system`, `system_ext`, `product`, `vendor`, `odm`), más `partition-layout.json`.
  - `data.img` (escritura, GPT disperso `misc`, `metadata`, hueco reservado, `userdata` en ext4 sin cifrar en el invitado).
  - **Sin `super`, sin particiones dinámicas, sin A/B ni AVB.** Un tercer disco detiene el init de primera etapa.
- **Kernel separado:** Empaquetado como binario dentro del framework del runtime (`accepted-android-4k.env`, release `6.18.67`, ABI v30).
- **Root (Magisk):** Cuando el release incluye `root/`, consta de `root/init_boot-magisk.img` y el APK original `Magisk-v31.1.apk` (verificado por tamaño/SHA-256 en `metadata/magisk.env`). Soporta `androidboot.kernarium.safe_mode=1` para desactivar módulos y Zygisk.
- **Puentes Host–Guest por `vsock` (CID 2):**
  - `5555`: `adbd` (con puente TCP 5555 opcional para ADB en red local, clave RSA-2048 en Keychain).
  - `5556`: Sensores de movimiento (acelerómetro, giroscopio, brújula opcional).
  - `5557`: Háptica (Taptic Engine).
  - `5558`: Mandos de juego (`/dev/uhid`).
  - `5559`: Estado térmico y limitación de FPS.
  - `5560`: Inyección de SMS (`KernariumSms`).
  - `5561`: Bluetooth LE (solo modo central GATT, detrás de `ANDARIUM_BLUETOOTH_LE=on`).
  - `5562`: Portapapeles.
  - `5564`: Síntesis de voz con voces de iOS.
  - `700–704`: Protocolo KeyStore / Weaver / Bootstrap (`GuestKeyStoreProtocol`).

### 3. Sistema de perfiles actual en Andarium 1.3

Verificado en [`Andarium/AndariumCore/Sources/AndariumCore/VirtualMachines.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/VirtualMachines.swift) y [`Andarium/README.md`](../../Andarium/README.md#model-and-storage):

- **Perfil ordinario:** reside en `Library/Guest/` (registros de sesión en `Application Support/`).
- **Perfiles adicionales:** carpetas `Library/Guests/<uuid-v4-minusculas>/`, cada una con su propio `data.img`, `instance.json`, `identity.json*`, directorio `Snapshots/` (clones APFS), registro de apps, clave ADB en Keychain derivada del ID y estado de SMS.
- **Limitación actual observada:** todos los perfiles comparten **una única imagen de sistema empaquetada** dentro del bundle de la app (`.build/andarium-system` en build -> `guest/system.img` en el bundle). No existe todavía selección de múltiples imágenes de sistema por perfil.

### 4. Auditoría del Bundle Identifier y compilación iOS

Hallazgos verificados al inspeccionar `Andarium/Andarium.xcodeproj/project.xcproj`, `Andarium/Config/`, `Andarium/Andarium/Live/`, `GuestHost/` y `Andarium/scripts/`:

1. **Identificadores en `project.xcproj`:**
   - Target `Andarium`: `PRODUCT_BUNDLE_IDENTIFIER = "com.imxieyi.andarium$(BUNDLE_IDENTIFIER_SUFFIX)"`, `INFOPLIST_KEY_CFBundleDisplayName = "Andarium"`, `MARKETING_VERSION = "1.3"`, `CURRENT_PROJECT_VERSION = "20"`.
   - Otros targets: `com.imxieyi.AndariumTests`, `com.imxieyi.AndariumUITests`, `com.imxieyi.AndariumPreview`, `com.imxieyi.AndariumPreviewUITests`.
   - El archivo `project.xcproj` usa el formato JSON de Xcode 27 (que se normaliza con `xcrun xcprojformatter --update`).
2. **Entitlements (`Andarium/Config/Andarium.entitlements`):**
   - Solo declara `com.apple.developer.kernel.extended-virtual-addressing` y `com.apple.developer.kernel.increased-memory-limit`.
   - **No** utiliza App Groups (`com.apple.security.application-groups`), **no** declara Keychain Access Groups explícitos y **no** tiene extensiones de aplicación (ni widgets ni VPN/NetworkExtension).
3. **`Info.plist` (`Andarium/Config/Info.plist`):**
   - `LSMinimumSystemVersion = 27.0`; `ITSAppUsesNonExemptEncryption = false`; `UIBackgroundModes = [audio]`.
   - `LSApplicationQueriesSchemes`: `stikdebug` (salvo en `NO_JIT` / AltStore) y `altstore`, `sidestore` (solo si `UPDATE_NOTICE` está activo).
   - `UpdateAppIdentifier` usa `$(PRODUCT_BUNDLE_IDENTIFIER)` dinámicamente.
4. **Referencias en código Swift:**
   - **Keychain ADB (`Andarium/Andarium/Live/AdbKeyStore.swift`):** `static let defaultTag = "com.imxieyi.andarium.adb-key"`. Aunque el Data Protection Keychain aísla por Application Identifier del equipo firmante, si dos apps se firman con la **misma cuenta de Apple Developer** (por ejemplo, SideStore/AltStore con el mismo Apple ID), comparten grupo implícito o prefijo de acceso si comparten Team ID; por tanto, cambiar `defaultTag` a `com.andariumx.app.adb-key` es **obligatorio** para evitar colisión de claves ADB.
   - **Colas GCD (`DispatchQueue` labels):** `com.imxieyi.andarium.bluetooth` (`BluetoothRun.swift`), `com.imxieyi.andarium.port-forwards` (`LivePortForwarding.swift`), `com.imxieyi.andarium.stats` y `com.imxieyi.andarium.guest-sync` (`LiveRuntime.swift`). Conviene renombrarlas a `com.andariumx.app.*`.
   - **Lecturas dinámicas (ya seguras, verificadas):** `StikDebugLive.swift`, `MesaShaderCache.swift`, `MetalShaderCache.swift`, `Logger(subsystem:)` y `App Intent` usan `Bundle.main.bundleIdentifier`. En concreto, `StikDebugLive.swift` detecta también ejecuciones alojadas (`HostedRun`) y pasa el `bundleIdentifier` real a `stikdebug://enable-jit?bundle-id=...`.
   - **App Intents / Siri / Atajos:** usan el almacenamiento por perfil en `AndariumCore` y el bundle activo; al cambiar el Bundle ID, los accesos directos pertenecen de forma natural a AndariumX.
5. **Comportamiento de sideloading (hipótesis a validar en Fase 1):**
   - Herramientas como **SideStore** y **AltStore** suelen reescribir `CFBundleIdentifier` cuando se firma con una **Apple ID gratuita** (añadiendo o sustituyendo por `com.<team-o-bundle-reemplazado>`) y pueden eliminar entitlements no permitidos en cuentas gratuitas (como `extended-virtual-addressing` o `increased-memory-limit` si no están disponibles para ese perfil, aunque el sideloader moderno intenta preservar los soportados). El uso dinámico de `Bundle.main.bundleIdentifier` en `StikDebugLive` ya tolera sufijos de Team ID (`com.andariumx.app.TEAMID`).

---

## Parte II: Propuesta arquitectónica inicial para AndariumX

### 1. Estrategia de compilación (Vías A–F)

Tras analizar el repositorio, **se prioriza la vía D/E/F controlada (código fuente oficial + GitHub Actions `xcode-27`)** frente al parcheo binario del IPA:

- **Por qué no basta parchear el IPA (Vía A/B):** implementar selector de múltiples sistemas (`Andarium OS` / `Pixel Edition` / futuros sistemas), perfiles asociados a un sistema específico, configuración de hardware virtual y UI en español ampliada requiere modificar `AndariumCore` y la app SwiftUI (`Andarium/Shared`, `Andarium/Live`), además de controlar los frameworks de Kernarium y los scripts de empaquetado.
- **Ventaja del repositorio fuente:** Andarium incluye ya CMake presets, `package-ios-frameworks.sh`, `stage-system-image.py` y `Andarium.xcodeproj`. Además, es posible separar la construcción en tres capas:
  1. **Artefactos del sistema Android** (imágenes `system.img`, `init_boot`, `recovery`, manifiestos) construidos o ensamblados de forma independiente y cacheados/almacenados fuera de Git.
  2. **Frameworks Kernarium (`xcframeworks`)** compilados con `cmake --preset kernarium-ios-device-android` (reutilizables mientras no cambie C++/kernel).
  3. **Aplicación iOS `AndariumX`** compilada con `xcodebuild` en runner `xcode-27` mediante `workflow_dispatch`, generando un IPA sin firmar listo para SideStore/AltStore.

### 2. Propuesta de almacenamiento multi-sistema (Hipótesis de diseño)

En lugar de una única carpeta fija de imagen en el bundle (`guest/system.img`), se propone evolucionar el modelo hacia un **catálogo de sistemas**:

- **Sistemas integrados en el bundle (solo lectura):**
  - `andarium-os`: imagen original de LineageOS 24 (con su `release-manifest.json`, `partition-layout.json`, `root/` y AOT propio si aplica).
  - `pixel-edition`: imagen derivada de Pixel Edition (inicialmente basada en LineageOS 24 modificado progresivamente, con su propio identificador de sistema y manifiesto).
- **Sistemas importados (futuro, en almacenamiento de la app):**
  - Directorio bajo `Library/Systems/<system-id>/` con metadatos de compatibilidad (`release-manifest.json`, `partition-layout.json`, requisitos de arranque y firma/hash).
- **Vinculación perfil → sistema:**
  - Cada perfil (`VirtualMachine`) guardará un `systemID` inmutable en su registro (`instance.json` o metadato propio del perfil).
  - De este modo `Andarium OS` y `Pixel Edition` nunca mezclan discos `data.img`, instantáneas APFS ni identidades de instalación.
  - Si un perfil antiguo o migrado no especifica `systemID`, se asigna por defecto a `andarium-os` para preservar la compatibilidad.
