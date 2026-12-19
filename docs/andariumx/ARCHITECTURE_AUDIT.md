# Auditoría de arquitectura — Andarium / Kernarium (`ARCHITECTURE_AUDIT.md`)

**Leyenda de evidencias:** `[VERIFIED]` (verificado en archivos/código), `[INFERRED]` (deducido de evidencias), `[PROPOSED]` (propuesta no implementada), `[UNKNOWN]` (desconocido), `[BLOCKED]` (requiere recurso externo).

---

## 1. Ejecución de Android sobre iOS

- **`[VERIFIED]` Kernel nativo dentro del proceso iOS:** Kernarium compila e incrusta un kernel Linux ARM64 (`6.18.67`) dentro de una sección Mach-O alineada a página host (`__TEXT,__uml_elf`) en `KRuntime_Android_6_18_4K.framework` ([`docs/architecture.md`](../../docs/architecture.md), [`Kernarium/scripts/package-ios-frameworks.sh`](../../Kernarium/scripts/package-ios-frameworks.sh)).
- **`[VERIFIED]` Modelo de proceso único y memoria virtual:** Solo se ejecuta **un invitado por proceso** (`AndariumProcess`). Todo guest usa un rango software-MMU disperso de 128 TiB y páginas invitadas de **4 KiB** sobre páginas Apple de **16 KiB**. La ventana del kernel (`runtime/native_kernel_layout.hpp`) se reserva una vez por vida del proceso y mapea páginas mediante `MAP_FIXED`.
- **`[VERIFIED]` Hilos portadores (`carriers`):** Darwin crea un `pthread` persistente por vCPU configurada (`uml-vcpu-N-carrier`, límite de aplicación ≤ 8 según `emulator/src/options.hpp`); las tareas de Linux migran internamente sin crear hilos iOS nuevos.
- **`[VERIFIED]` Ciclo de vida y apagado:** Un apagado limpio de Android invoca `uml_emulator_release_guest` y devuelve el control a `Home` para iniciar otra sesión en el mismo proceso; un fallo o parada forzada exige reiniciar el proceso iOS ([`Andarium/README.md`](../../Andarium/README.md), [`docs/architecture.md`](../../docs/architecture.md)).

## 2. Mapa de componentes y procedencia

| Capa | Propietario / Procedencia | Responsabilidad y archivos clave |
| --- | --- | --- |
| **App iOS / UI / Estado** | First-party (`Andarium` / `AndariumCore`) | Interfaz SwiftUI, perfiles, snapshots, ADB client, BLE central, portapapeles, voz, descargas/instalación APK. [`Andarium/Andarium/Live/AppEntry.swift`](../../Andarium/Andarium/Live/AppEntry.swift), [`LiveRuntime.swift`](../../Andarium/Andarium/Live/LiveRuntime.swift), [`AndariumCore/`](../../Andarium/AndariumCore/). |
| **Capa compartida iOS** | First-party (`GuestHost` / `GuestHostCore`) | Carga de frameworks (`KernariumRuntimeLoader.mm`), vista Metal/input (`GuestDisplay.swift`), caché de shaders, `StikDebugLive.swift`, PiP, vistas compartidas. [`GuestHost/Sources/`](../../GuestHost/Sources/). |
| **Runtime empaquetado** | First-party (`Kernarium/`) | Envoltorio ObjC/C++ de runtime (`KernariumRuntime.h`, `KernariumRestartLoop.hpp`) compilado en `KRuntime_Android_6_18_4K.xcframework`. |
| **Motor UML / Emulación / Dispositivos** | First-party (`darwin/`) | `api/` (API C `uml_emulator_*`), `emulator/`, `runtime/`, `cpu/arm64/` (gadgets, JIT v2, AOT, AArch32), `memory/`, `device/` (`virtio` GPU, audio, video, cámara, vsock, gnss, block, input), `platform/`. |
| **Kernel Linux** | Upstream Linux `6.18` + parches Kernarium (`kernel/mainline-6.18/`) | Kernel compilado fuera de Xcode como artefacto aceptado (`accepted-android-4k.env`), ABI puente v30 (`kernel/common/abi/`). |
| **Guest Android** | LineageOS 24 (`android-17.0.0_r1`) + Cuttlefish + parches propios (`android/lineage-24/`) | Product `lineage_andarium`, HALs `overlay/*`, 35 series de parches (`p0001`–`p0037`). |
| **Gráficos Host** | Terceros parcheados (`dependencies/`) | `MesaEGL.xcframework`, `MesaGallium.xcframework` (Mesa Zink), `KosmicKrisp.xcframework` (Vulkan sobre Metal 4), y `Lavapipe.xcframework` (CPU, solo Simulador). |
| **Root (Opcional)** | Tercero oficial (`Magisk v31.1`) | APK oficial + `init_boot-magisk.img` parcheado fuera del repo ([`magisk.env`](../../android/lineage-24/metadata/magisk.env)). |

```text
[Andarium (SwiftUI + AndariumCore)]
   ├── lee bundle: andarium-system/ (release-manifest.json, system.img, layout, root/)
   ├── puente Host <-> Guest: vsock CID 2 (5555 ADB, 5556-5564 servicios, 700-704 keystore)
   └── [GuestHost (KernariumRuntimeLoader.mm + Metal/Touch)]
          └── [KRuntime_Android_6_18_4K.xcframework]
                 ├── [darwin/emulator + runtime + device (virtio_*)]
                 ├── [darwin/cpu/arm64: Gadgets | JIT v2 (StikDebug) | AOT (UmlArm64Aot)]
                 ├── [MesaEGL + MesaGallium + KosmicKrisp -> Apple Metal 4]
                 └── [__TEXT,__uml_elf: Linux 6.18.67 4K] ---> ubd0r (system.img EROFS) + ubd1 (data.img ext4)
```

## 3. Modos de ejecución: Gadgets, JIT y AOT

- **`[VERIFIED]` Gadgets (`darwin/cpu/arm64/gadgets/`):** Motor por defecto basado únicamente en datos (sin memoria ejecutable dinámica). Funciona siempre en iOS sin debugger externo ni `MAP_JIT`.
- **`[VERIFIED]` JIT (`darwin/cpu/arm64/jit/` + `darwin/cpu/jit_memory/executable_memory.cpp`):** En iOS físico (`UML_IOS_DEBUGGER_JIT`), dado que `MAP_JIT` está bloqueado para apps sin privilegios, reserva una única región RX cableada (máx. **400 MiB**) mediante protocolo debugger (`brk #0xf00d`, `P_TRACED`, `SIGTRAP`) asistido por **StikDebug** (`stikdebug://enable-jit?bundle-id=...` en [`GuestHost/Sources/StikDebugLive.swift`](../../GuestHost/Sources/StikDebugLive.swift)). No presente en la variante `AltStore` (`NO_JIT`).
- **`[VERIFIED]` AOT (`darwin/cpu/arm64/aot/` + `tools/aot/`):**
  - `tools/aot/rewrite.py` y `release_artifact.py` reescriben las bibliotecas arm64 listadas en [`tools/aot/libraries.txt`](../../tools/aot/libraries.txt) y `boot*.oat` en un blob relocalizable de solo lectura (`blob.bin`, magic `UMLAOT20`, v5) sin segmento de datos ni reserva ejecutable dinámica, empaquetado en `UmlArm64Aot.framework`.
  - **Validación en tiempo de arranque (`release_artifact.py:60-85`, `stage-system-image.py:630-677`):** Al arrancar, el runtime compara la cabecera del blob contra la imagen arrancada en tres campos exactos: `release_id`, `release_manifest_sha256` y `system_partition_sha256`. Además, cada página de texto (4 KiB) autoriza entrada nativa solo si tiene marca inmutable del kernel y su **SHA-256** completo coincide con el hash almacenado en el blob ([`docs/architecture.md`](../../docs/architecture.md#ahead-of-time-code)).

### Cómo mantener o regenerar AOT al modificar Android (Investigación clave)

1. **`[VERIFIED]` Vía 1 — Mantener `system.img` intacto + modificaciones systemless (Magisk):** Si `system.img` y `release-manifest.json` no cambian, los 3 campos de cabecera del blob AOT siguen coincidiendo. Toda página original no reemplazada mantiene su SHA-256 intacto y sigue acelerada por AOT; las bibliotecas sustituidas por overlay en memoria fallan el check de página/inmutabilidad y caen limpiamente al motor (gadgets/JIT).
2. **`[VERIFIED]` Vía 2 — Desactivar AOT para un sistema derivado (`android_aot_disabled`):** `LiveRuntime.swift:1227` pasa `request.android_aot_disabled` al runtime (además existe la preferencia/flag `android_aot_disabled` / `DARWIN_UML_AOT=0`). Permite arrancar imágenes derivadas modificadas en `Pixel Edition` sin recompilar `UmlArm64Aot.framework` mientras `Andarium OS` sigue usando su AOT original.
3. **`[VERIFIED]` Vía 3 — Regenerar AOT para `Pixel Edition`:** Requiere ejecutar `tools/aot/release_artifact.py build` en **macOS** (o entorno compatible con `fsck.erofs` compilado con `libzstd` — [`tools/aot/README.md`](../../tools/aot/README.md) advierte que el `erofs-utils` de Homebrew sin `libzstd` es rechazado en CMake) y reconstruir/reempaquetar `UmlArm64Aot.xcframework` en el IPA. Nota: un único `UmlArm64Aot.framework` compilado solo guarda **un** `release_id`/`system_partition_sha256`, por lo que soportar AOT simultáneo para dos `system.img` distintos en una sola app exigiría adaptar `darwin/cpu/arm64/aot` en Fase 3+ (`[INFERRED]`).

## 4. Gestión de CPU, memoria, almacenamiento y gráficos

- **`[VERIFIED]` Memoria (`runtime/guest_memory_budget.hpp`, `memory/guest_ram_commitment.cpp`):** `mem=` es un techo, no una reserva inmediata. El presupuesto de GPU `B` sale de `max(L - A - G - E - S, 352 MiB)`. Sin el entitlement `Extended Virtual Addressing`, el cargador limita la RAM invitada máxima a **`1536 MiB`** (`limited_address_space_guest_memory_maximum_mib`). En iOS físico, la RAM confirmada está cableada (`wired`), salvo durante hibernación en `$TMPDIR` al suspender en segundo plano.
- **`[VERIFIED]` Almacenamiento:** `ubd0r` (solo lectura, `system.img`) y `ubd1` (lectura/escritura con discard, `data.img` ext4 creado por el host y formateado por init). El flusher sincroniza páginas sucias cada 2 segundos (`guest_writeback.hpp`).
- **`[VERIFIED]` Gráficos ([`docs/graphics.md`](../../docs/graphics.md), `package-ios-frameworks.sh`):** Android renderiza con Virgl Gallium (`ro.hardware.egl=kernarium`, GLES 3.2) y Mesa Venus (`ro.hardware.vulkan=virtio`, Vulkan 1.4). En el host iOS, Mesa Zink traduce sobre **KosmicKrisp** (Vulkan → Metal 4, requiere chip A14+). El Simulador usa `llvmpipe`/`lavapipe` por CPU.

## 5. Hardware virtualizado, abstraído o directo y límites de iOS

- **`[VERIFIED]`** CPU (emulada/virtualizada sobre carriers Apple ARM64), GPU (abstraída por Virtio-GPU → Metal 4), Audio/Micrófono (Virtio-Sound → AVAudioEngine), Cámara (Virtio-Camera ID 65533 → AVCaptureSession), Ubicación (`virtio` GNSS `/dev/gnss0` → `CLLocationManager`), Sensores/Brújula (`vsock 5556` → `CMMotionManager`), Háptica (`vsock 5557` → Taptic Engine), Bluetooth LE (`vsock 5561` → `CoreBluetooth` solo rol central), Red (`eth0` SLiRP 10.0.2.0/24 + `virt_wifi` `wlan0`, sin capa física Wi-Fi).
- **`[VERIFIED]` Limitaciones impuestas por iOS:**
  1. Prohibido `MAP_JIT` sin debugger externo adjunto (StikDebug).
  2. Límite estricto de memoria Jetsam y dependencia crítica de los entitlements `increased-memory-limit` y `extended-virtual-addressing` (afectados en sideloading con **Apple ID gratuita**).
  3. Suspensión agresiva de sockets y acceso Metal en segundo plano (obliga a `RequestGate` GPU, `PauseController` e hibernación en `$TMPDIR`, salvo modos explícitos de audio en segundo plano o PiP).
  4. Sin acceso a hardware NFC, módem celular, UWB, Secure Enclave directo para KeyMint Android ni atestación de hardware Apple expuesta al guest.
