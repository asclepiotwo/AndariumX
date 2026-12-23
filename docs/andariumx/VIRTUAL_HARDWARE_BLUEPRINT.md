# Blueprint profundo de hardware virtual (`VIRTUAL_HARDWARE_BLUEPRINT.md`)

**Proyecto:** AndariumX (`develop`)  
**Alcance:** Track 6 — Parte 3 (Fase 3): auditoría exacta de biometría/KeyStore (`KNKS` v1), inventario exhaustivo de HALs propios en `android/lineage-24/overlay/` y subsistemas host asociados, matriz de viabilidad y hoja de ruta incremental para Fases 5/6.  
**Relación documental:** Complementa y profundiza [`VIRTUAL_HARDWARE.md`](VIRTUAL_HARDWARE.md) sin sustituir los contratos de [`SYSTEM_PROFILE_ARCHITECTURE.md`](SYSTEM_PROFILE_ARCHITECTURE.md), [`PIXEL_EDITION.md`](PIXEL_EDITION.md) ni [`DEVELOPMENT_ACCESS.md`](DEVELOPMENT_ACCESS.md).  
**Restricciones de alcance:** Este documento **no** modifica código, **no** altera `Andarium Original` y excluye explícitamente cualquier falsificación de Play Integrity, StrongBox o atestación Titan M2.

**Leyenda de evidencias:**
- **`[VERIFIED]`** — Comprobado directamente en código fuente, parches, manifiestos o fixtures de este repositorio (con ruta y líneas exactas).
- **`[INFERRED]`** — Deducción técnica directa derivada de los hechos verificados.
- **`[PROPOSED]`** — Diseño, alternativa o recomendación para Fases 5/6 sujeta a aprobación del propietario.
- **`[UNKNOWN]`** — Aspecto que no puede confirmarse solo leyendo el árbol actual (requiere prueba en dispositivo, compilación o imagen externa).
- **`[BLOCKED]`** — Capacidad impedida por límites de iOS, ausencia de hardware físico o restricciones explícitas de seguridad/política.

---

## 1. Biometría (`vsock 703`), KeyStore (`KNKS` v1 `700/702/703/704`) y `LocalAuthentication` en iOS

### 1.1 Qué YA existe en `AndariumCore` y tests `[VERIFIED]`

Aunque la app iOS activa no expone todavía el transporte ni la biometría del guest, el núcleo Swift `AndariumCore` y las pruebas cruzadas C++ ya implementan el **protocolo completo `KNKS` v1**, las reglas de temporización, la persistencia en disco con journal y el contrato de claves Secure Enclave:

| Archivo | Líneas | Contenido verificado |
| --- | ---: | --- |
| [`Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreProtocol.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreProtocol.swift) | 1242 | Roles y puertos (`KeyStoreRole`, L7–L24), 34 tipos de trama (`KeyStoreFrameType`, L33–L90), errores (`KeyStoreWireError`, L93–L121), constantes de framing (`KeyStoreWire`, L124–L132), payloads (L136–L511), `KeyStoreFrame` (L515–L594), `KeyStoreCodec` / `KeyStoreFrameReader` (L598–L712), `KeyStoreProof` (L724–L742), firma/verificación de `KeyStoreMatch` (L745–L765) y serialización binaria (L769–L1242). |
| [`Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreRules.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreRules.swift) | 313 | Tiempos límite (`KeyStoreTiming`, L7–L25), propiedad `keystore.kernarium.ready` (`KeyStoreReadyProperty`, L29–L62), máquina de readiness (`KeyStoreReadiness`, L70–L141), regla de conexión única a `704` (`KeyStoreBootstrapRule`, L147–L181), recuperación/reinicio único (`KeyStoreRecovery`, L185–L221), ventana de crash-loop (`KeyStoreRestartWindow`, L225–L238) y control de respuestas de rekey (`KeyStoreRekeyAnswers`, L247–L313). |
| [`Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStore.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStore.swift) | 910 | Almacén con journal atómico (`lock()`, L298; `lockNewStore`, L316; `lockReused`, L394; `commitLock`, L434 escribiendo `instance.json` schema 3; `reseal()`, L471; `erase()`, L671) sobre las costuras `ChipKeys` y `SnapshotFileOperations`. |
| [`Andarium/AndariumCore/Sources/AndariumCore/ChipKeys.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/ChipKeys.swift) | 64 | Enum `ChipRole` (L7–L14), `ChipKeyError` (L18–L34) y protocolo `ChipKeys` (L38–L64) para claves P-256/ECIES en Secure Enclave. |
| [`Andarium/AndariumCore/Sources/AndariumCore/KeyStoreFormats.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/KeyStoreFormats.swift) | 409 | Nombres y regex de archivos/tags (`KeyStoreName`, L9–L177), cabeceras binarias (`KeyFileKind`, L212–L220; `KeyFileHeader`, L229–L278), archivo de recuperación y clave escrow P-256 (`KeyStoreRecoveryFile`, L282–L386) y derivación HKDF (`KeyStoreGuestKeys`, L390–L409). |
| [`Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreWeaverRecord.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreWeaverRecord.swift) | 130 | Registro Weaver v1 (`"KNKS-WVR"`, versión `1`, cabecera clara `8+1+8+4+16+4 = 41 B`, máximo `4096 B`, MAC HMAC-SHA256 de 32 B). |
| [`Andarium/AndariumCore/Sources/AndariumCore/KeyStoreIndex.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/KeyStoreIndex.swift) | 352 | Índice `keystore.json` (referenciado por `GuestKeyStore.swift` y `KeyStoreFormats.swift:10`). |
| [`Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreCode.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/GuestKeyStoreCode.swift) | 151 | Codificación/validación de código de recuperación (módulo presente en `AndariumCore`). |
| [`Andarium/AndariumCore/Sources/AndariumCore/KeyStoreWords.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/KeyStoreWords.swift) | 144 | Textos localizados del keystore referenciados por `GuestKeyStore.swift`. |
| [`tests/unit/andarium/fixtures/keystore-golden.txt`](../../tests/unit/andarium/fixtures/keystore-golden.txt) | 652 | Contrato binario completo `KNKS` v1 (layouts, rutas, tramas válidas, rechazos, `proof`, `assertion` y `recordlayout weaver_record v1`). |
| [`tests/unit/andarium/keystore_protocol_tests.cpp`](../../tests/unit/andarium/keystore_protocol_tests.cpp) | 1175 | Lector/validador C++ independiente (SHA-256/HMAC propios) que verifica el fixture dorado sin compartir código con Swift. |

Además, existe un doble de pruebas en memoria (`SoftChipKeys`) exclusivamente en [`Andarium/AndariumCore/Tests/AndariumCoreTests/KeyStoreSupport.swift:14`](../../Andarium/AndariumCore/Tests/AndariumCoreTests/KeyStoreSupport.swift#L14) y otro wrapper `KillableChip` en L369. `[VERIFIED]`

### 1.2 Framing exacto, roles, handshake y criptografía (`KNKS` v1) `[VERIFIED]`

#### Cabecera de trama (`16` bytes, little-endian)
Fuente: `GuestKeyStoreProtocol.swift:124-132, 622-635` y `keystore-golden.txt:15-22`.

| Offset | Tamaño | Campo | Regla |
| ---: | ---: | --- | --- |
| `0` | `4` | `magic` | ASCII `"KNKS"` (`4b 4e 4b 53`) |
| `4` | `1` | `version` | `1` |
| `5` | `1` | `type` | `0x01`–`0x22` (`KeyStoreFrameType`) |
| `6` | `2` | `reserved` | `0x0000` obligatorio |
| `8` | `4` | `requestID` | `u32` LE; toda respuesta repite el `requestID` del mensaje respondido (`keystore-golden.txt:10-12`) |
| `12` | `4` | `payloadLength` | `u32` LE, máximo `16_384` bytes |

#### Roles y puertos vsock (el guest escucha, el host conecta)
Fuente: `GuestKeyStoreProtocol.swift:7-24, 129-131` y `keystore-golden.txt:9-10, 146-148`.

| Rol (`KeyStoreRole`) | Valor `u8` | Puerto vsock | Propósito |
| --- | ---: | ---: | --- |
| `keyMint` | `1` | `700` | Entrega de claves (`deliver`), `epoch`, `locked`, `bindings`, `pendingOp`/`opEnd`, `open`, `chipMake`/`chipSign`/`chipAgree`. |
| `weaver` | `2` | `702` | Almacenamiento de secretos con límite de intentos (`weaverWrite`, `weaverRead`, censo, `rekey*`). |
| `fingerprint` | `3` | `703` | Autenticación/enrolamiento biométrico virtual, cancelación, borrado, invalidación y `authenticatorID`. |
| *(bootstrap)* | — | `704` | Único canal sin `nonce`/`hello`/`welcome`: entrega `bootID` + tres tokens de 32 B (`km`, `wv`, `fp`). Máximo **una conexión por arranque** (`KeyStoreBootstrapRule`, `GuestKeyStoreRules.swift:147-181`). |

#### Secuencia de handshake y derivaciones
1. **Bootstrap en `704`** (`GuestKeyStoreProtocol.swift:34-35, 76-77, 156-164`; `keystore-golden.txt:197-198`):
   - `host -> guest`: `bootstrap` (`0x01`): `boot:fixed16 | km:fixed32 | wv:fixed32 | fp:fixed32`.
   - `guest -> host`: `bootstrapAck` (`0x02`, payload vacío). El proceso bootstrap sale tras enviarlo (`keystore-golden.txt:52-53`).
2. **Apertura obligatoria en `700`, `702` y `703`** (`GuestKeyStoreProtocol.swift:36-38, 78-79, 166-191, 724-742`; `keystore-golden.txt:12-14, 199-202`):
   - `host -> guest`: `nonce` (`0x03`): `nonce:fixed16`.
   - `guest -> host`: `hello` (`0x04`): `role:u8{1,2,3} | boot:fixed16 | proof:fixed32`, donde:
     `proof = HMAC-SHA256(token_del_rol, "kernarium ks hello v1" || role_u8 || port_u16_le || boot_16 || nonce_16)`.
     El host verifica en tiempo constante (`verifyHello`, `GuestKeyStoreProtocol.swift:738-742`) y exige que `role.port == port` (L658).
   - `host -> guest`: `welcome` (`0x05`): `tag:fixed8 | generation:u32 | epoch:u32 | flags:u32 | pin:fixed16` (`pin` solo lo lee Weaver; ceros en `700` y `703`, `keystore-golden.txt:63-64`).
3. **Entrega y disponibilidad** (`GuestKeyStoreProtocol.swift:39-42, 80-82`; `keystore-golden.txt:54-57, 203-208`):
   - `deliver` (`0x06`, host→700): `tag`, `generation`, `root` (`K_root`, 32 B), `assert` (`K_assert`, 32 B), `flags` (`u32{0,1}`, bit 0 = `classCBranch`), `bindings` (`list16:0-256`).
   - `ack` (`0x07`): guest→700 confirma `deliver`; host→700/702/703 confirma `ready`.
   - `ready` (`0x08`): selector por rol (`01` KeyMint: `epoch>=1`; `02` Weaver: `records`, `foreign[0..256]`; `03` Fingerprint: `enrolments[0..64]`).
   - `epoch` (`0x09`, guest→700): incrementa época (`>=1`) tras cada cálculo de secreto compartido; el host limpia sesiones y `pendingOp` previas (`keystore-golden.txt:93-95`).
4. **Derivaciones locales en host y formatos de archivo** (`KeyStoreFormats.swift:212-220, 282-409`):
   - Cabeceras de 9 bytes ASCII: `KNKS-SEAL` (clave maestra cifrada), `KNKS-CODE` (código de recuperación de 15 B cifrado con requisito de verificación de propietario), `KNKS-RCVR` (archivo de recuperación AES-GCM-256 derivado por HKDF con info `"kernarium keystore recovery v1"` y clave escrow P-256 con `"kernarium keystore escrow v1"`).
   - Claves para el guest derivadas desde `master` (32 B) vía `HKDF-SHA256` con sal `"kernarium-keystore-v1"` e info `label || generation_u32_le || storeTag_8` (`KeyStoreGuestKeys`, `KeyStoreFormats.swift:390-409`): `keymint-root`, `biometric-assert`, `weaver`.
   - Registro Weaver v1 (`GuestKeyStoreWeaverRecord.swift:11-28`): `"KNKS-WVR"`, versión `1`, `rounds >= 1`, `nonce:16`, `iv:12`, `value:b16(17..271)`, `escrow:b16(1..4096)`, `mac:32`, límite total `4096 B`.

### 1.3 Mensajes biométricos (`vsock 703`), `ChipRole` y `ChipKeys` `[VERIFIED]`

#### Mensajes en `vsock 703` (`GuestKeyStoreProtocol.swift:59-67, 86-88, 407-511`; `keystore-golden.txt:73-77, 224-232`)

| Tipo | Hex | Dirección | Payload exacto | Semántica verificada |
| --- | --- | --- | --- | --- |
| `auth` | `0x1a` | guest → host `703` | `user:u32 \| enrolment:fixed16 \| epoch:u32 \| challenge:u64` | Inicia verificación de huella. `challenge == 0` indica desbloqueo/pantalla sin `PENDING_OP` (nunca abre clave `per-use`). |
| `enroll` | `0x1b` | guest → host `703` | `user:u32 \| secure:u64` | Solicita nuevo enrolamiento biométrico para `user`. |
| `cancel` | `0x1c` | guest → host `703` | `request:u32` | Cancela el `requestID` de un `auth` o `enroll` abierto. |
| `match` | `0x1d` | host → guest `703` | `action:u64 \| boot:fixed16 \| epoch:u32>=1 \| user:u32 \| enrolment:fixed16 \| enrolment_epoch:u32 \| authenticator:u64 \| secure:u64 \| challenge:u64 \| ref:b8(0..32) \| nonce:fixed16 \| assertion:fixed32` | Aserción autenticada con `HMAC-SHA256(K_assert, payload_previo)` para que KeyMint la valide en tiempo constante (`KeyStoreMatch.isAuthentic`, L754–L757). |
| `enrolled` | `0x1e` | host → guest `703` | `enrolment:fixed16 \| epoch:u32 \| authenticator:u64` | Respuesta exitosa a `enroll`. |
| `invalidated` | `0x1f` | host → guest `703` | `user:u32 \| enrolment:fixed16 \| epoch:u32` | Notifica invalidación del registro biométrico. |
| `remove` | `0x20` | **bidireccional** `703` | `user:u32 \| enrolment:fixed16 \| epoch:u32` | Host pide borrar un registro, o guest reporta los que borró. |
| `status` | `0x21` | guest → host `703` | `role:u8{3} \| kind:u8{2} \| user:u32 \| authenticator:u64` | Reporta un nuevo `authenticatorID` para `user`. |
| `result` | `0x22` | host → guest `703` | `status:u8 \| timeout:u32 \| body:b16(0..4096)` | **Restricción estricta en `703`:** `KeyStoreResult.onFingerprintPort` (`GuestKeyStoreProtocol.swift:505`) solo permite `failed (1)` (mantiene `auth` abierto; termina `enroll`), `throttle (3, timeout ms)` (lockout iOS, termina la op) y `temporary (7)` (sensor no usable ahora, termina la op). Cualquier otro estado lanza `KeyStoreWireError.badField("status")` (L639–L643). |

*Otros tipos `result` permitidos en `700`/`702` (`GuestKeyStoreProtocol.swift:476-494`):* `ok (0)`, `failed (1)`, `incorrectKey (2)`, `throttle (3)`, `cap (4)`, `notAuthenticated (5)`, `invalidated (6)`, `temporary (7)`.

#### `ChipRole` y `ChipKeys` (`ChipKeys.swift:7-64`)
- `ChipRole` (L7–L14):
  - `seal`: abre el archivo `.sealed` (clave maestra) en cada arranque.
  - `pin`: abre los slots Weaver mediante acuerdo de claves dentro del chip.
  - `code`: abre el archivo `.code` en cada visualización, exigiendo verificación explícita del propietario en cada llamada.
- `ChipKeyError` (L18–L34): `absent`, `notYetAvailable`, `failed(Int32)`, `exists`, `unavailable` (Face ID denegado, sin biometría, lockout o sin código en iOS), `cancelled`.
- `ChipKeys` (L38–L64): `makeKey(tag:role:)`, `publicKey(tag:)`, `deleteKey(tag:)`, `tags(withPrefix:)`, `encrypt(_:to:)` (ECIES `eciesEncryptionCofactorVariableIVX963SHA256AESGCM`), `decrypt(_:tag:)` (prohibido para `code`) y `decryptAfterOwnerCheck(_:tag:)` (verificación obligatoria sin ventana de gracia). Ningún método puede ejecutarse en el hilo principal.

### 1.4 Reglas temporales y propiedad de arranque (`GuestKeyStoreRules.swift:7-313`) `[VERIFIED]`
- `halDeadline = 60 s` (ACK de `DELIVER` + `READY` de KeyMint y Weaver tras `BOOTSTRAP_ACK`).
- `bootstrapAcknowledgement = 600 s` (sin `BOOTSTRAP_ACK` detiene el arranque con T15 sin reinicio automático).
- `keyMintReady = 30 s` y `property = 30 s` para `keystore.kernarium.ready=<boot_id_32_hex>:<epoch>` (desde `max(deliveredOrEpoch, firstAdbAt)`).
- `rekeyAnswerHold = 5 s`, `rekeyRun = 600 s`.
- `crashLoopRestarts = 3` en `crashLoopWindow = 300 s`.
- `KeyStoreRecovery`: exactamente un reinicio automático del guest por ejecución ante fallo recuperable; el segundo detiene con T15 (L214–L220).

### 1.5 Qué está AUSENTE hoy en iOS `[VERIFIED]`
- **Sin `LocalAuthentication` / `LAContext` / `NSFaceIDUsageDescription`:** la búsqueda en `Andarium/`, `GuestHost/` y `darwin/` (incluidos `*.swift`, `*.plist`, `*.xcconfig`, `*.m`, `*.mm`, `*.cpp`, `*.hpp`) arrojó **0 coincidencias** para `LocalAuthentication`, `LAContext` y `NSFaceIDUsageDescription`. Confirmado leyendo íntegro [`Andarium/Config/Info.plist`](../../Andarium/Config/Info.plist) (75 líneas): no contiene `NSFaceIDUsageDescription`.
- **Sin implementación productiva de `ChipKeys` con Secure Enclave / Keychain:** la búsqueda de conformidades `: ChipKeys` en `Andarium/` solo devuelve los dobles de test en `AndariumCoreTests/KeyStoreSupport.swift:14,365,369`.
- **Sin conectores vsock `700–704` en `Andarium/Andarium/Live/`:** inspeccionado el listado completo de 55 archivos Swift en `Andarium/Andarium/Live/` (`BluetoothConnector.swift`, `ClipboardSync.swift`, `HapticsEngine.swift`, `SpeechStream.swift`, `TextMessageConnector.swift`, `ThermalMonitor.swift`, etc.); solo existe `AdbKeyStore.swift` (claves ADB). No hay conectores para `700`, `702`, `703` ni `704`.

### 1.6 Qué está AUSENTE hoy en el guest Android `[VERIFIED]`
- **Búsqueda en `android/lineage-24/overlay/`:** 0 coincidencias para `KNKS` o `kernarium.ready` en código/config/SELinux del overlay; no existen procesos ni HALs de KeyMint/Weaver/Fingerprint/Bootstrap que escuchen en `700–704`.
- **`android/lineage-24/overlay/lineage_andarium.mk`:**
  - L23: `TRUSTY_SYSTEM_VM := disabled`.
  - L24: `UML_ANDROID_SECURITY_HALS := nonsecure`.
  - L79: `TARGET_DISABLE_BIOMETRICS_FACE := true`.
  - L332–L333, L339–L340: excluye `android.hardware.biometrics.face-service.default`, `android.hardware.biometrics.fingerprint-service.default`, `com.android.hardware.biometrics.face.virtual` y `com.android.hardware.biometrics.fingerprint.virtual`.
  - L434 y L437: excluye `android.hardware.biometrics.face.xml` y `android.hardware.fingerprint.xml`.
- **Parche `p0001` — [`cuttlefish-scope-nonsecure-security-packages.patch:22-50`](../../android/lineage-24/patches/projects/p0001/series/cuttlefish-scope-nonsecure-security-packages.patch#L22-L50):** con `UML_ANDROID_SECURITY_HALS=nonsecure` instala únicamente `com.android.hardware.gatekeeper.nonsecure` y `com.android.hardware.keymint.rust_nonsecure` (sin `cf_remote` ni `cf_guest_trusty_nonsecure`).
- **Parche `p0009` — [`Settings-omit-pages-for-hardware-the-device-lacks.patch:42-56`](../../android/lineage-24/patches/projects/p0009/series/Settings-omit-pages-for-hardware-the-device-lacks.patch#L42-L56):** deshabilita (`android:enabled="false"`) `Settings$FaceSettingsActivity` y `Settings$FingerprintSettingsActivity` para evitar cierres por `FaceManager`/`FingerprintManager` nulos.

### 1.7 Guardarraíl de compatibilidad en macOS (`inspectGuestFolder`) `[VERIFIED]`
- [`darwin/device/block/README.md:90-103`](../../darwin/device/block/README.md#L90-L103), [`darwin/device/block/android_identity.hpp:110`](../../darwin/device/block/android_identity.hpp#L110), [`darwin/device/block/android_identity.cpp:463-482`](../../darwin/device/block/android_identity.cpp#L463-L482) y [`darwin/app/macos/android17_main.cpp:400`](../../darwin/app/macos/android17_main.cpp#L400).
- `inspectGuestFolder` detecta si la carpeta del disco de datos contiene `keystore.json`, algún archivo con prefijo `keystore-` (insensible a mayúsculas) o un `instance.json` que **no** sea de schema 1 o 2 (p. ej. **schema 3**, generado por `GuestKeyStore.commitLock` en `GuestKeyStore.swift:434-439`).
- Tanto el launcher macOS como `tools/boot_android.py` **rechazan** iniciar esas carpetas antes de leer o escribir datos. **Implicación directa `[INFERRED]`:** cualquier perfil que active `KNKS` y migre su `instance.json` a schema 3 dejará de ser arrancable desde herramientas macOS/CLI convencionales; por tanto, debe permanecer **opt-in aislado** en su propio `systemID`/instancia (nunca activado por defecto sobre `Andarium Original`).

### 1.8 Implementable en Fases 5/6 vs permanentemente descartado

| Categoría | Elementos | Justificación |
| --- | --- | --- |
| **Implementable sin romper compatibilidad `[PROPOSED]`** | 1) Implementación `KeychainChipKeys` (Secure Enclave) para `ChipKeys`, sin alterar `Andarium Original` hasta que el usuario active bloqueo en una instancia opt-in.<br>2) Conectores live iOS para `700/702/703/704` reutilizando intacto `GuestKeyStoreProtocol` y `GuestKeyStoreRules`.<br>3) `LocalAuthentication` (`LAContext`) + `NSFaceIDUsageDescription` en `Info.plist` como puente UX opcional (Face ID / Touch ID del iPhone → `match`/`result` en `703` o `decryptAfterOwnerCheck` para `code`).<br>4) HAL virtual de huella de **pruebas** en un perfil/imagen opt-in (sin ocultar `p0009` en `Andarium Original`) que hable `KNKS` v1 por `703` para probar flujos de `BiometricPrompt` local en Android. | Reutiliza el contrato ya congelado y verificado por `keystore-golden.txt` y `keystore_protocol_tests.cpp`, sin romper instancias schema 1/2 ni apps existentes. |
| **Permanentemente descartado `[BLOCKED]`** | 1) **Emulación de Titan M2 / Trusty TEE.**<br>2) **Atestación hardware StrongBox** (cadenas de certificados raíz de Google válidas).<br>3) **Tokens falsos de Play Integrity / SafetyNet** o spoofing de `verifiedbootstate=green` / `flash.locked=1`.<br>4) Presentar Face ID de iOS como biometría Android Clase 3 con atestación verificable externamente. | Prohibido por la política de AndariumX ([`VIRTUAL_HARDWARE.md:40-43`](VIRTUAL_HARDWARE.md#L40-L43), [`PIXEL_EDITION.md:32`](PIXEL_EDITION.md#L32)) e inviable sin claves privadas hardware Google/ARM TrustZone. |

---

## 2. Auditoría exacta de HALs propios en `android/lineage-24/overlay/` y subsistemas host

### 2.1 Tabla resumen verificada `[VERIFIED]`

| Subsistema | Transporte / Puerto | Interfaz / Servicio guest | Archivos clave verificados | Estado actual | Limitaciones clave verificadas |
| --- | --- | --- | --- | --- | --- |
| **Camera** | Virtio-Camera ID `65533` (`/dev/video10+`) | `android.hardware.camera.provider@2.7-service-google-lazy` (`hardware/google/camera`, `p0030`) | `lineage_andarium.mk:779-787`, `overlay/camera/generated/layouts.tsv` (46 L / 39 layouts), `overlay/camera/hal/*.hpp`, `tools/camera_layouts.py` | Operativo (opt-in por SKU) | Máximo **`LIMITED`**, nunca `camera.level.full`; `BURST_CAPTURE` ausente; `tier` host capado a `small` (`1080p`/12 MP/4 buffers). |
| **Sensors** | `vsock 5556` (`ANS1`/`ANC1–3`) | HIDL `ISensorsSubHal` `@2.1` (`android.hardware.sensors@2.1-impl.andarium`) vía `sensors-service.multihal` | `lineage_andarium.mk:50-54`, `overlay/sensors/Android.bp:5-20`, `MotionSubHal.cpp`, `motion_protocol.hpp` | Operativo (acel/giro; orientación/brújula opcionales) | **Sin luz ambiental ni proximidad**; `LOCAL_ENABLE_LIGHT := false` (`lineage_andarium.mk:46`); sin FIFO/wake-up/direct channel. |
| **Battery** | Virtio experimental ID `65535` (vhost-user) | `drivers/power/supply/virtio_kernarium_battery.c` (`battery`, `kernarium-mains`) | `darwin/device/battery/protocol.hpp:10-36`, `virtio_battery_device.cpp`, `darwin/platform/apple/host_battery.mm`, `kernel/common/patches/power-add-Kernarium-host-battery.patch` | Operativo (poll cada 5 s) | En iOS `UIDevice.batteryLevel` llega en **pasos de 5%**; solo `STATUS`/`PRESENT`/`CAPACITY`/`ONLINE`; capacidad mAh no existe (solo descriptiva). |
| **Thermal** | `vsock 5559` (`ATH1`, 8 B) | AIDL `IThermal/default` **v3** | `lineage_andarium.mk:64`, `overlay/thermal/android.hardware.thermal-service.andarium.xml:10-12`, `thermal_protocol.hpp`, `thermal_levels.hpp`, `Thermal.cpp`, `config/displayconfig_default.xml` | Operativo | 1 solo sensor `SKIN`; tope en `CRITICAL` (nunca `EMERGENCY`/`SHUTDOWN`); sin cooling devices ni `forecastSkinTemperature`; throttling 60 Hz (`MODERATE`) / 30 Hz (`SEVERE+`). |
| **Vibrator / Haptics** | `vsock 5557` (`AHV1`) | AIDL `IVibrator/default` **v4** (`SKU=haptics`) | `lineage_andarium.mk:134`, `BoardConfig.mk:118-119`, `overlay/vibrator/manifest_haptics.xml:10-12`, `android.hardware.vibrator-service.andarium.rc`, `haptics_protocol.hpp`, `haptics_effects.hpp`, `Vibrator.cpp` | Operativo si `SKU=haptics` | Solo callbacks, amplitud, 7 efectos y 9 primitivas; sin PWLE/PWLE v2, frecuencia, always-on, audio-coupled ni efectos vendor. |
| **Audio** | Virtio-Sound ID `25` (3 streams 48 kHz) | `com.android.hardware.audio` (`ro.hardware.audio.primary goldfish`, tinyalsa) | `lineage_andarium.mk:67-70, 845-867`, `config/init.vendor.rc:50`, `config/primary_audio_policy_configuration.xml`, `darwin/device/audio/README.md` | Operativo | Sin MMAP ni ruta exclusiva (`aaudio.mmap_policy=1`); sin controles de mezclador ni jacks; `period_count=4`, `period_size_multiplier=4`. |
| **Bluetooth LE** | `vsock 5561` (`KBLE` v1) | AIDL `IBluetoothHci/default` (**V1**) | `lineage_andarium.mk:43,163-171`, `overlay/bluetooth/Android.bp:28`, `android.hardware.bluetooth-service.andarium.xml`, `.rc`, `bluetooth_wire.hpp`, `hal_core.hpp`, `overlay/tools/kernarium_bluetooth.rc` | Operativo si `androidboot.kernarium.bluetooth=1` | **Solo BLE GATT central**; sin clásico, A2DP, HFP, HID, pairing, SCO (`0x03`), ISO (`0x05`) ni comandos vendor. |
| **GNSS** | Virtio experimental ID `65534` (`/dev/gnss0`) | AIDL `IGnss/default` **v7** | `lineage_andarium.mk:60,480`, `overlay/gnss/android.hardware.gnss-service.andarium.xml:10-12`, `Gnss.cpp`, `darwin/device/gnss/README.md` | Operativo | Solo posiciones NMEA (`GGA/RMC/GSA/GST/VTG/$PKRNF`); `gnssSetCapabilitiesCb(0)`; sin satélites, raw, geofencing ni batching; fixes aproximados ≥ 2000 m. |
| **Wi-Fi** | `virt_wifi` (`wlan0`) sobre `eth0` SLiRP (`10.0.2.0/24`) | `kernarium_net_setup` + `KernariumWifiOverlay` + supplicant | `lineage_andarium.mk:275-285,544,554`, `overlay/tools/kernarium_net_setup.cpp`, `darwin/device/network/slirp/provider.hpp`, `p0029`, `p0032`, `p0033` | Operativo | Estación abierta `VirtWifi` única; sin MAC randomization, Wi-Fi Direct, Aware, RTT, SoftAP, Ethernet gestionado ni `wificond`. |
| **SMS** | `vsock 5560` (`SCM_RIGHTS` lazy) | `kernarium_sms_listener` + `KernariumSms` + `messaging` + `TelephonyProvider` | `lineage_andarium.mk:562-572`, `overlay/sms/listener/main.cpp:36`, `android/lineage-24/README.md:295-324`, `p0034` | Operativo (**solo recepción**) | Sin envío SMS, voz ni `android.hardware.telephony`. |
| **Clipboard** | `vsock 5562` (sin magic, cabecera 44 B) | `kernarium_stream_relay` (`kernarium_clipboard`) | `overlay/clipboard/kernarium_clipboard.rc:3-11`, `options.hpp`, `ClipboardProtocol.swift:273-286` | Operativo si `androidboot.kernarium.clipboard=1` | Solo texto plano y HTML UTF-8 (`<= 131 072` UTF-16 / `393 216 B`); sin imágenes ni binarios; solo foreground full user. |
| **Speech / TTS** | `vsock 5564` (`KSPH` v1, cabecera 24 B) | `KernariumSpeech` + `kernarium_speech_relay` (`ro.kernarium.speech=1`) | `lineage_andarium.mk:590-591`, `overlay/speech_relay/kernarium_speech.rc:2`, `SpeechProtocol.swift:5-17` | Operativo (prioridad `-1`) | 22 050 Hz, máx. 4096 B / 300 UTF-16 por petición; solo user 0 (secundarios/perfiles usan eSpeak NG). |
| **Gamepad** | `vsock 5558` (`AGP1` v1) | `kernarium_gamepad` → `/dev/uhid` | `lineage_andarium.mk:549`, `overlay/gamepad/kernarium_gamepad.rc`, `gamepad_protocol.hpp:4-85` | Operativo (siempre activo en no-recovery) | Hasta 8 slots simultáneos; toda semántica/descriptor HID reside en el host. |
| **Display Edges** | Global setting `kernarium_display_edges` + `androidboot.kernarium.edges` | `KernariumEdges` (`system_ext`, overlays fabricados `edges_a`/`edges_b`) | `lineage_andarium.mk:577-587`, `overlay/edges/AndroidManifest.xml`, `android/lineage-24/README.md:191-218` | Operativo (`ro.kernarium.display_edges=1`, `_boot=1`) | Force-stop desactiva actualizaciones hasta el próximo arranque; no usa socket vsock propio. |
| **GPU** | Virtio-GPU / vhost-user | `vulkan.virtio` (Mesa Venus), `libEGL_kernarium` (Virgl/Zink), `gralloc.minigbm` | `lineage_andarium.mk:490-528`, `config/init.vendor.rc:9-26`, `docs/graphics.md:7-89`, `darwin/device/gpu/host_gl_provider.cpp:53-57` | Operativo (Metal 4 en iPhone; CPU en Simulator) | KosmicKrisp exige **Metal 4** (iOS Simulator cae a llvmpipe/lavapipe CPU). Sin calificación Vulkan dEQP; `VN_PERF=no_async_mem_alloc`. |

### 2.2 Detalle verificado por subsistema

1. **Camera `[VERIFIED]`**
   - Transporte: Virtio-Camera ID `65533` (`UML_VIRTIO_VIDEO_CAMERA_DEVICE_ID`), dos nodos por cámara desde `/dev/video10` (`virtio-camera<i>-capture` y `virtio-camera<i>-meta`) ([`kernel/common/video/README.md:62-92`](../../kernel/common/video/README.md#L62-L92)).
   - HAL guest: `hardware/google/camera` con servicio lazy `android.hardware.camera.provider@2.7-service-google-lazy` (`ro.camera.enableLazyHal=true`, `ro.vendor.camera.config=v4l2`, `lineage_andarium.mk:777-787`) y 9 parches en [`p0030/series/series.tsv`](../../android/lineage-24/patches/projects/p0030/series/series.tsv). Aperture lleva parches `p0031` sin Google Lens ni zoom libre (`android/lineage-24/README.md:273-277`).
   - Layouts cerrados: [`overlay/camera/generated/layouts.tsv`](../../android/lineage-24/overlay/camera/generated/layouts.tsv) tiene **46 líneas** (7 de cabecera + **39 layouts**, desde `none` hasta `bf-large-flash-manual-raw-concurrent-front2160`), generados por [`tools/camera_layouts.py`](../../android/lineage-24/tools/camera_layouts.py). Ningún layout declara `android.hardware.camera.level.full` (`camera_layouts.py:97-115`, `android/lineage-24/README.md:283`).
   - Nivel `LIMITED` y brecha con **Pixel Camera**: el parche [`take-cameras-frames-stills-and-RAW-from-V4L2-camera-nodes.patch:9-19`](../../android/lineage-24/patches/projects/p0030/series/take-cameras-frames-stills-and-RAW-from-V4L2-camera-nodes.patch#L9-L19) genera explícitamente metadatos estáticos `LIMITED` sobre `emu_camera_v4l2.json`, añade `MANUAL_SENSOR`, `READ_SENSOR_SETTINGS` y `RAW` solo si el nodo los acredita, y nunca declara `BURST_CAPTURE`. En host, [`darwin/device/camera/README.md:30-35`](../../darwin/device/camera/README.md#L30-L35) limita el tier ofrecido a `small` (1080p, 12 MP, 4 buffers). `[INFERRED]` **Pixel Camera**, diseñada para `FULL`/`LEVEL_3` + ISP/TPU Tensor (`GAPPS_COMPATIBILITY.md:32`), no es viable sin parches externos o fallback a Aperture.

2. **Sensors `[VERIFIED]`**
   - *Matiz técnico detectado:* [`android/lineage-24/README.md:135`](../../android/lineage-24/README.md#L135) lo describe como "AIDL multi-HAL motion sub-HAL", pero [`overlay/sensors/Android.bp:5-20`](../../android/lineage-24/overlay/sensors/Android.bp#L5-L20) y [`MotionSubHal.cpp:5,62`](../../android/lineage-24/overlay/sensors/MotionSubHal.cpp#L5) implementan en realidad un **sub-HAL HIDL `ISensorsSubHal` `@2.1`** (`android.hardware.sensors@2.1-impl.andarium.so`, [`hals.conf:1`](../../android/lineage-24/overlay/sensors/hals.conf)) cargado por `android.hardware.sensors-service.multihal` (`lineage_andarium.mk:50-54`).
   - Protocolo `vsock 5556` ([`motion_protocol.hpp:13-196`](../../android/lineage-24/overlay/sensors/motion_protocol.hpp#L13-L196)): registros host→guest `"ANS1"` (20 B) y control guest→host `"ANC1"` (16 B), `"ANC2"` (16 B, con orientación) y `"ANC3"` (20 B, con brújula).
   - Handles fijos (L91–L94): `1` acelerómetro (mín. 10 ms), `2` giroscopio (mín. 10 ms), `3` `DEVICE_ORIENTATION` on-change (`androidboot.kernarium.orientation=1`, [`device_orientation.hpp`](../../android/lineage-24/overlay/sensors/device_orientation.hpp)), `4` magnetómetro (mín. 20 ms, `androidboot.kernarium.compass=1`).
   - **Luz ambiental y proximidad ausentes:** no existen handles para `TYPE_LIGHT` ni `TYPE_PROXIMITY` en `motion_protocol.hpp` / `MotionSubHal.cpp`, ni permisos XML en `overlay/`. Además, `LOCAL_ENABLE_LIGHT := false` (`lineage_andarium.mk:46`) desactiva el HAL Cuttlefish de luces (no confundir con sensor `TYPE_LIGHT`).

3. **Battery `[VERIFIED]`**
   - Dispositivo host: [`darwin/device/battery/protocol.hpp:10-36`](../../darwin/device/battery/protocol.hpp#L10-L36) (Virtio ID `65535`, cola `0`, `Request` 4 B, `State` 8 B con `version/percentage/status/present/externalPower`) y [`virtio_battery_device.cpp:67-95`](../../darwin/device/battery/virtio_battery_device.cpp#L67-L95).
   - Driver kernel: [`kernel/common/patches/power-add-Kernarium-host-battery.patch:17-340`](../../kernel/common/patches/power-add-Kernarium-host-battery.patch#L17-L340) (`drivers/power/supply/virtio_kernarium_battery.c`), sondeo cada `5000 ms`, expone `POWER_SUPPLY_PROP_STATUS`, `PRESENT` y `CAPACITY` (`battery`) más `ONLINE` (`kernarium-mains`).
   - Host iOS: [`darwin/platform/apple/host_battery.mm:31-85`](../../darwin/platform/apple/host_battery.mm#L31-L85) cachea en un `std::atomic` lock-free las notificaciones de `UIDevice` en el hilo principal (evitando deadlocks con el hilo de servicio). UIKit entrega `batteryLevel` en **pasos de 5%** en iOS (`android/lineage-24/README.md:371`). La capacidad nominal en mAh (p. ej. 4870 mAh en Pixel 10 Pro) no existe en el wire: solo puede ser descriptiva.

4. **Thermal `[VERIFIED]`**
   - Servicio AIDL `IThermal/default` **v3** ([`android.hardware.thermal-service.andarium.xml:7-13`](../../android/lineage-24/overlay/thermal/android.hardware.thermal-service.andarium.xml), [`.rc:5-9`](../../android/lineage-24/overlay/thermal/android.hardware.thermal-service.andarium.rc)).
   - Wire `vsock 5559` ([`thermal_protocol.hpp:29-35`](../../android/lineage-24/overlay/thermal/thermal_protocol.hpp)): trama unidireccional `"ATH1"` de 8 B (`0 NONE`, `1 LIGHT`, `2 MODERATE`, `3 SEVERE`, `4 CRITICAL`).
   - Sensor único `"skin"` (`TemperatureType::SKIN`, [`thermal_levels.hpp:24-62`](../../android/lineage-24/overlay/thermal/thermal_levels.hpp)): umbrales calientes `{NaN, 34, 37, 40, 43, 46, 49} °C`, valores reportados `{31.0, 35.5, 38.5, 41.5, 44.5} °C`, sin umbrales fríos ni cooling devices ([`Thermal.cpp:94-100,184-186`](../../android/lineage-24/overlay/thermal/Thermal.cpp)). Nunca reporta `EMERGENCY` ni `SHUTDOWN` (evita cierre forzado de apps o apagado).
   - Mapa de tasa de refresco ([`config/displayconfig_default.xml:16-36`](../../android/lineage-24/overlay/config/displayconfig_default.xml)): limita el render a **60 Hz** en `MODERATE` y **30 Hz** en `SEVERE` (y superior) sin cambiar el modo del panel.

5. **Vibrator / Haptics `[VERIFIED]`**
   - Declarado exclusivamente por el manifiesto ODM del SKU `haptics` (`BoardConfig.mk:118-119`, [`manifest_haptics.xml:7-14`](../../android/lineage-24/overlay/vibrator/manifest_haptics.xml), AIDL `IVibrator/default` **v4**) e iniciado solo con `ro.boot.product.hardware.sku=haptics` ([`.rc:13-15`](../../android/lineage-24/overlay/vibrator/android.hardware.vibrator-service.andarium.rc)).
   - Wire `vsock 5557` ([`haptics_protocol.hpp:36-62`](../../android/lineage-24/overlay/vibrator/haptics_protocol.hpp)): `"AHV1"` con `PLAY (1)` (1–128 eventos de 20 B), `INTENSITY (2)`, `STOP (3)` y `ACK (16)`.
   - Capacidades ([`Vibrator.cpp:44-53`](../../android/lineage-24/overlay/vibrator/Vibrator.cpp)): `CAP_ON_CALLBACK | CAP_PERFORM_CALLBACK | CAP_AMPLITUDE_CONTROL | CAP_COMPOSE_EFFECTS`. 9 primitivas (`noop`..`low_tick`) y 7 efectos (`click`, `double_click`, `tick`, `thud`, `pop`, `heavy_click`, `texture_tick`, [`haptics_effects.hpp:44-63`](../../android/lineage-24/overlay/vibrator/haptics_effects.hpp)). Todo PWLE/PWLE v2, frecuencia, `setExternalControl`, `alwaysOn` y `performVendorEffect` devuelve `EX_UNSUPPORTED_OPERATION` (`Vibrator.cpp:85,127-187`).

6. **Audio `[VERIFIED]`**
   - Virtio-Sound ID `25` ([`darwin/device/audio/README.md:3-18`](../../darwin/device/audio/README.md#L3-L18)): 3 streams PCM 16-bit 48 kHz (`0` playback primario, `1` captura mono/estéreo, `2` playback secundario). Sin mezclador ni jacks.
   - Guest: `ro.hardware.audio.primary goldfish` ([`init.vendor.rc:50`](../../android/lineage-24/overlay/config/init.vendor.rc#L50)), `primary_audio_policy_configuration.xml:18-49` (Speaker + Built-In Mic, `primary output` y `deep_buffer`), `lineage_andarium.mk:845-867` (`aaudio.mmap_policy=1`, `aaudio.mmap_exclusive_policy=1`, `tinyalsa.period_count=4`, `tinyalsa.period_size_multiplier=4`).

7. **Bluetooth LE `[VERIFIED]`**
   - `BOARD_HAVE_BLUETOOTH := false` (`lineage_andarium.mk:43`) evita el HAL Cuttlefish, mientras `android.hardware.bluetooth-service.andarium` declara `IBluetoothHci/default` (`V1`, [`overlay/bluetooth/Android.bp:28`](../../android/lineage-24/overlay/bluetooth/Android.bp)) y solo arranca con `ro.boot.kernarium.bluetooth=1` ([`.rc:16-18`](../../android/lineage-24/overlay/bluetooth/android.hardware.bluetooth-service.andarium.rc)).
   - Wire `vsock 5561` ([`bluetooth_wire.hpp:42-60`](../../android/lineage-24/overlay/bluetooth/bluetooth_wire.hpp)): hello `"KBLE"` v1 (8 B), tramas H4 `command (0x01)`, `acl (0x02, <=251 B)`, `event (0x04)` y `control (0x80: OPEN/READY/CLOSED)`. SCO (`0x03`) e ISO (`0x05`) se rechazan cerrando el stream. Timeouts (`hal_core.hpp:72-86`): `hello=5 s`, `ready=16 s`, `write=1 s`.
   - [`kernarium_bluetooth.rc:10-32`](../../android/lineage-24/overlay/tools/kernarium_bluetooth.rc) habilita **únicamente** `bluetooth.profile.gatt.enabled=true` y deshabilita A2DP, ASHA, AVRCP, BAP, BAS, CCP, CSIP, HAP, HFP, HID, MAP, MCP, OPP, PAN, PBAP, VCP y extensiones vendor LE.

8. **GNSS `[VERIFIED]`**
   - Virtio ID `65534` → `/dev/gnss0` ([`darwin/device/gnss/README.md:3-53`](../../darwin/device/gnss/README.md#L3-L53)): cola 0 NMEA (`GGA/RMC/GSA/GST/VTG/$PKRNF` cada 1 s), cola 1 control (`version=1, power`).
   - HAL AIDL `IGnss/default` **v7** ([`android.hardware.gnss-service.andarium.xml:10-12`](../../android/lineage-24/overlay/gnss/android.hardware.gnss-service.andarium.xml), [`Gnss.cpp:113-131`](../../android/lineage-24/overlay/gnss/Gnss.cpp)): `gnssSetCapabilitiesCb(0)`, año `2026`, nombre `"Andarium virtual GNSS"`. Las ubicaciones aproximadas de iOS se degradan a ≥ 2000 m sin altitud/velocidad/rumbo (`android/lineage-24/README.md:169-171`).

9. **Wi-Fi `[VERIFIED]`**
   - `eth0` conecta por SLiRP (`10.0.2.0/24`, IP guest `10.0.2.15`, DNS `10.0.2.3`, gateway `10.0.2.2`, [`darwin/device/network/slirp/provider.hpp:51-56`](../../darwin/device/network/slirp/provider.hpp#L51-L56)).
   - `kernarium_net_setup` ([`overlay/tools/kernarium_net_setup.cpp:33,365`](../../android/lineage-24/overlay/tools/kernarium_net_setup.cpp)) apila `macvlan` + `virt_wifi` (`wlan0`) y desactiva IPv6 en `eth0`/`buried_eth0` (`android/lineage-24/README.md:346-354`). `KernariumWifiOverlay` desactiva randomización MAC; `p0029`/`p0033` ajustan validación y avisos de conectividad; `p0032` ordena reglas VPN bypassables. Sin `wificond`, Wi-Fi Direct, Aware, RTT ni Ethernet gestionado (`lineage_andarium.mk:275-285, 444, 448`).

10. **SMS `[VERIFIED]`**
    - Solo recepción: `kernarium_sms_listener` mantiene abierto `vsock 5560` (`overlay/sms/listener/main.cpp:36`) sin aceptar datos y despierta bajo demanda a `KernariumSms`, pasándole el descriptor por `SCM_RIGHTS` (`/dev/socket/kernarium_sms`). Protocolo v2 incluye consulta de capacidad para nombres de remitente GSM 7-bit (`<= 11` septetos) y deduplicación en almacenamiento cifrado por dispositivo (`android/lineage-24/README.md:295-324`). `p0034` otorga `MANAGE_APP_OPS_MODES` a `TelephonyProvider` sin `TeleService`. No declara `android.hardware.telephony`.

11. **Clipboard `[VERIFIED]`**
    - Activado con `androidboot.kernarium.clipboard=1`: `kernarium_stream_relay 5562 kernarium_clipboard - 1 44 393264` ([`kernarium_clipboard.rc:3-11`](../../android/lineage-24/overlay/clipboard/kernarium_clipboard.rc)).
    - Protocolo ([`ClipboardProtocol.swift:273-286`](../../Andarium/AndariumCore/Sources/AndariumCore/Clipboard/ClipboardProtocol.swift)): sin magic, cabecera 44 B, versión `1`, máx. `131 072` unidades UTF-16 (`393 216 B` texto plano + HTML). Solo `system_server` ↔ CID 2.

12. **Speech / TTS `[VERIFIED]`**
    - `kernarium_speech_relay 5564 kernarium_speech KSPH 1 24 16384 --peer-type=kernarium_speech --peer-app --peer-user-zero --hold-host` ([`kernarium_speech.rc:2`](../../android/lineage-24/overlay/speech_relay/kernarium_speech.rc)).
    - Protocolo ([`SpeechProtocol.swift:5-17`](../../Andarium/AndariumCore/Sources/AndariumCore/Speech/SpeechProtocol.swift)): magic `"KSPH"`, cabecera 24 B, trama máx. `16 384 B`, PCM máx. `8192 B` a `22 050 Hz`, texto máx. `4096 B` / `300` UTF-16. `ro.kernarium.speech=1` (`lineage_andarium.mk:591`), prioridad `-1` debajo de eSpeak NG, fallback automático en usuarios secundarios o sin host (`android/lineage-24/README.md:222-236`).

13. **Gamepad `[VERIFIED]`**
    - `kernarium_gamepad` (`vsock 5558`, [`kernarium_gamepad.rc`](../../android/lineage-24/overlay/gamepad/kernarium_gamepad.rc), [`gamepad_protocol.hpp:4-85`](../../android/lineage-24/overlay/gamepad/gamepad_protocol.hpp)): magic `"AGP1"`, cabecera 8 B, máx. `4400 B` payload, `8` slots `/dev/uhid`, descriptor HID hasta `4096 B`. Arranca siempre fuera de recovery.

14. **Display Edges `[VERIFIED]`**
    - `KernariumEdges` (`system_ext`, sin componentes exportados, [`overlay/edges/AndroidManifest.xml`](../../android/lineage-24/overlay/edges/AndroidManifest.xml)): lee `kernarium_display_edges` y `androidboot.kernarium.edges`, registra overlays fabricados `edges_a`/`edges_b`, verifica geometría y reporta `sys.kernarium.edges.state` (`ro.kernarium.display_edges=1`, `ro.kernarium.display_edges_boot=1`, `lineage_andarium.mk:581-587`; `android/lineage-24/README.md:191-218`).

15. **GPU `[VERIFIED]`**
    - Ruta en dispositivo físico: `guest Mesa -> Virtio-GPU/Virgl o Venus -> vhost-user -> virglrenderer -> Mesa Zink/KosmicKrisp -> Metal 4 -> MTLTexture` ([`docs/graphics.md:9-28`](../../docs/graphics.md#L9-L28), [`host_gl_provider.cpp:53-57`](../../darwin/device/gpu/host_gl_provider.cpp)).
    - Paquetes guest (`lineage_andarium.mk:490-528`): `vulkan.virtio` (Mesa Venus, Vulkan 1.4 / level-1 / compute-0, sin dEQP declarado), `libEGL_kernarium` / `libGLESv1_CM_kernarium` / `libGLESv2_kernarium` (ES 3.2 + AEP + dEQP latest) y `gralloc.minigbm`. `init.vendor.rc:26` fija `debug.mesa.vn.perf no_async_mem_alloc`.
    - iOS Simulator carece de Metal 4 y usa `llvmpipe`/`lavapipe` en CPU solo para UI tests (`docs/graphics.md:54-79`).

---

## 3. Matriz de viabilidad Fase 5/6

| Componente | Estado actual | Implementable sin romper compatibilidad | Simulable para pruebas | Descartado / No reproducible | Impacto y esfuerzo estimado |
| --- | --- | --- | --- | --- | --- |
| **KeyStore `KNKS` v1 (`700/702/704`)** | `[VERIFIED]` Protocolo, reglas, journal y golden tests completos en `AndariumCore`; ausente en `Live/` y en el guest. | `[PROPOSED]` Sí, como modo **opt-in aislado** por instancia (`systemID` distinto a `Andarium Original`), implementando `KeychainChipKeys` (Secure Enclave) y conectores `700/702/704`. | `[VERIFIED]` Ya simulable en unit tests (`SoftChipKeys`, `keystore-golden.txt`). | `[BLOCKED]` Emulación Titan M2, Trusty TEE y StrongBox real. | Impacto: Alto (seguridad/cifrado de credenciales locales). Esfuerzo: Alto (requiere HALs guest + app iOS + migración cuidada). |
| **Biometría `vsock 703` + `LocalAuthentication`** | `[VERIFIED]` Wire `703` listo en `AndariumCore`; sin `LAContext`, sin `NSFaceIDUsageDescription`, sin HAL guest (`p0009` oculta ajustes). | `[PROPOSED]` Sí, mediante `NSFaceIDUsageDescription` + puente `LAContext` en iOS y HAL virtual opt-in en perfil de pruebas/Pixel. | `[PROPOSED]` Sí, emulación `BiometricPrompt` local en `userdebug`/perfil de pruebas (`auth`/`match`/`result`). | `[BLOCKED]` Atestación biométrica Clase 3 verificable por servidores Google o reemplazo de StrongBox. | Impacto: Medio (UX + pruebas de apps con bloqueo local). Esfuerzo: Medio-Alto. |
| **Camera (`Virtio 65533` / `p0030`)** | `[VERIFIED]` Operativa hasta `LIMITED` (`tier=small`, 39 layouts, Aperture `p0031`). | `[PROPOSED]` Ampliaciones de `tier` (`large` 4K/48 MP en hosts con memoria suficiente vía `EVA`) y correcciones `camera_plan.hpp` sin declarar `camera.level.full`. | `[VERIFIED]` Sí, ya existe cámara sintética en `darwin/device/camera/README.md:9`. | `[BLOCKED]` ISP/TPU Tensor, `libgcam` propietario, `BURST_CAPTURE` y nivel `FULL`/`LEVEL_3` nativo garantizado para Pixel Camera. | Impacto: Medio (calidad/4K). Esfuerzo: Medio (dependiente de jetsam/memoria). |
| **Sensores luz ambiental y proximidad** | `[VERIFIED]` Solo acel/giro/orientación/brújula (`vsock 5556`). Luz y proximidad ausentes. | `[PROPOSED]` Ampliar protocolo a `"ANC4"` (o paralelo) para valores opcionales solo en perfiles opt-in, manteniendo `"ANC1–3"` retrocompatibles. | `[PROPOSED]` Sí, valores configurables (`lux` / `0` o `5 cm`) para brillo automático o pruebas de llamadas/bolsillo. | `[BLOCKED]` Lectura directa de sensores hardware restringidos por sandbox iOS (proximidad fuera de llamada/UIKit o lux bruto). | Impacto: Bajo-Medio. Esfuerzo: Bajo-Medio. |
| **Battery (`Virtio 65535`)** | `[VERIFIED]` Nivel real (pasos 5% iOS) y estado de carga cada 5 s. | `[PROPOSED]` Propiedades descriptivas (ej. tecnología/capacidad nominal) si una app consulta `BatteryManager` sin falsear temperatura/salud real. | `[PROPOSED]` Sí, mock `HostBatteryProvider` para pruebas de batería baja / ahorro. | `[UNKNOWN]` Precisión de 1% en iOS público (`UIDevice.batteryLevel` cuantiza a 5%). | Impacto: Bajo. Esfuerzo: Bajo. |
| **Thermal (`vsock 5559`, `IThermal` v3)** | `[VERIFIED]` 1 sensor `SKIN` con throttling 60/30 Hz y tope `CRITICAL`. | `[PROPOSED]` Solo ajustes finos de curva host→guest o desactivar throttling en perfiles de benchmark si se autoriza. | `[VERIFIED]` Sí, mediante `ThermalProbe.swift` / fixtures `thermal-golden-frames.txt`. | `[BLOCKED]` Lecturas reales de múltiples zonas térmicas físicas del SoC desde iOS sandbox. | Impacto: Bajo. Esfuerzo: Bajo. |
| **Vibrator / Haptics (`vsock 5557`, `IVibrator` v4)** | `[VERIFIED]` Operativo en `SKU=haptics` con 7 efectos y 9 primitivas. | `[PROPOSED]` Afinado de curvas Core Haptics en el host sin cambiar la imagen Android (`haptics_effects.hpp:10-12`). | `[VERIFIED]` Sí, vía golden frames (`haptics-golden-frames.txt`). | `[BLOCKED]` PWLE / control de frecuencia / `audio-coupled` sin soporte equivalente público en Core Haptics. | Impacto: Bajo (UX). Esfuerzo: Bajo. |
| **Audio (Virtio-Sound 25 / goldfish)** | `[VERIFIED]` Operativo (48 kHz PCM, 2 playback + 1 captura). | `[PROPOSED]` Ajuste de buffers/latencia (`aaudio` / `tinyalsa`) si se detectan underruns en iPhone 17 Pro Max. | `[VERIFIED]` Sí, `PeriodClock` / sinks de prueba (`darwin/device/audio/README.md`). | `[BLOCKED]` MMAP exclusivo hardware / offload DSP. | Impacto: Medio (si aparecen cortes). Esfuerzo: Medio. |
| **Bluetooth LE (`vsock 5561`, GATT)** | `[VERIFIED]` Operativo opt-in solo como central GATT. | `[PROPOSED]` Mejoras de estabilidad de reconexión o escaneo dentro de CoreBluetooth. | `[VERIFIED]` Sí, `andarium-bluetooth-probe` (`ScriptedRadio`). | `[BLOCKED]` Bluetooth clásico, A2DP, HFP, SCO, ISO, emparejamiento de sistema desde iOS app sandbox. | Impacto: Medio-Alto (si se usan wearables BLE). Esfuerzo: Medio. |
| **GNSS (`Virtio 65534` / `IGnss` v7)** | `[VERIFIED]` Operativo (solo fixes NMEA, `capabilities=0`). | `[PROPOSED]` Mejora de políticas de hold/caching y UI de ubicación simulada (`GnssSyntheticSource`). | `[VERIFIED]` Sí (`fixed:`, `approximate:`, `route:`, `silent:`, `interrupted:`). | `[BLOCKED]` Raw GNSS measurements, constelaciones/satélites reales y efemérides desde `CLLocationManager`. | Impacto: Bajo. Esfuerzo: Bajo. |
| **Wi-Fi (`virt_wifi` / SLiRP)** | `[VERIFIED]` Operativo como `VirtWifi` abierto sobre `10.0.2.0/24`. | `[PROPOSED]` Reglas DNS/VPN/IPv6 controladas en host sin romper `eth0`/`adbd`. | `[VERIFIED]` Sí, suites de red/SLiRP. | `[BLOCKED]` Radio Wi-Fi física, SoftAP, Wi-Fi Direct, Aware, RTT, MAC randomization real. | Impacto: Bajo-Medio. Esfuerzo: Medio. |
| **SMS (`vsock 5560`)** | `[VERIFIED]` Solo recepción (`KernariumSms` v2). | `[PROPOSED]` Mantener contrato de recepción (y utilidades OTP host→guest si aplica). | `[VERIFIED]` Sí (`android17-sms-service`). | `[BLOCKED]` Telefonía celular real, envío SMS real, llamadas de voz (sin módem ni entitlements iOS). | Impacto: Bajo. Esfuerzo: Bajo. |
| **Clipboard (`vsock 5562`)** | `[VERIFIED]` Texto/HTML UTF-8 hasta 131 072 UTF-16. | `[PROPOSED]` Mantener activo; valorar imágenes en una revisión `v2` de protocolo si se requiere. | `[VERIFIED]` Sí, tests `ClipboardProtocol`. | — | Impacto: Bajo-Medio. Esfuerzo: Medio (si se amplía a imágenes). |
| **Speech / TTS (`vsock 5564`)** | `[VERIFIED]` Voces iOS en user 0, prioridad `-1`. | `[PROPOSED]` Ampliar soporte a perfiles/usuarios secundarios si se necesita (cambio SELinux + flag relay). | `[VERIFIED]` Sí (`speech-golden-frames.txt`). | — | Impacto: Bajo. Esfuerzo: Bajo-Medio. |
| **Gamepad (`vsock 5558`, `/dev/uhid`)** | `[VERIFIED]` 8 slots HID operativos. | `[PROPOSED]` Nuevos perfiles/descriptores en host sin recompilar imagen Android. | `[VERIFIED]` Sí (`andarium-gamepad-probe`, `gamepad-golden-frames.txt`). | — | Impacto: Bajo. Esfuerzo: Bajo. |
| **Display Edges (`KernariumEdges`)** | `[VERIFIED]` Overlays fabricados + boot arg `edges`. | `[PROPOSED]` Presets específicos para resolución/cutout Pixel 10 Pro (`1280 × 2856`) en perfiles nuevos. | `[VERIFIED]` Sí (`test_edges_helper.py`, `run_android_edges.py`). | — | Impacto: Bajo-Medio (UX). Esfuerzo: Bajo. |
| **GPU (`Venus` / `Virgl` / `KosmicKrisp`)** | `[VERIFIED]` Metal 4 en iPhone; CPU en Simulator. | `[PROPOSED]` Optimización de cachés de shaders y presupuesto VRAM; validación Vulkan/OpenGL por app. | `[VERIFIED]` Sí, en Simulator (`llvmpipe`/`lavapipe`) y tests `kernarium_vk_*`. | `[BLOCKED]` Metal 4 en iOS Simulator; blobs propietarios IMG DXT-48-1536; Vulkan dEQP certificado aún no declarado. | Impacto: Alto. Esfuerzo: Alto. |
| **Identidad / Play Integrity / NFC / UWB** | `[VERIFIED]` `LOCAL_ENABLE_NFC := false`, `CF_VENDOR_NO_UWB := true`, `verifiedbootstate=orange`. | `[PROPOSED]` Solo `ro.product.*` y XML software `PIXEL_*` inocuos en `Pixel Edition` ([`VIRTUAL_HARDWARE.md:17-38`](VIRTUAL_HARDWARE.md#L17-L38)). | `[PROPOSED]` Ningún mock externo; solo pruebas locales de layout/features. | `[BLOCKED]` Play Integrity `STRONG`/`DEVICE` real, Google Wallet/NFC HCE, UWB, Titan M2. | Impacto: Alto (riesgo legal/seguridad si se viola). Esfuerzo: N/A (descartado). |

---

## 4. Hoja de ruta recomendada para Fase 5/6 (de menor riesgo a mayor riesgo)

*Principio rector:* no tocar `Play Integrity`, no falsificar `StrongBox`/Titan M2, no alterar el esquema ni los discos de `Andarium Original` (`instance.json` schema 1/2), y mantener cada cambio tras un *feature flag* o perfil de sistema aislado.

### Oleada 1 — Validación física base y ajustes sin recompilar Android (riesgo mínimo)
1. Completar la prueba física pendiente de Fase 2 en iPhone 17 Pro Max (`A3526`, [`PROJECT_STATUS.md:30-31`](PROJECT_STATUS.md#L30-L31)): confirmar audio (`goldfish`/48 kHz), cámara (`LIMITED`, Aperture), sensores (`5556`), háptica (`5557`), térmico (`5559`), BLE (`5561`), GNSS (`/dev/gnss0`), clipboard (`5562`), speech (`5564`) y GPU (`Metal 4`/`KosmicKrisp`).
2. Ajustar solo parámetros del lado **host** (sin tocar la imagen Android): curvas Core Haptics (`haptics_effects.hpp:10-12`), nuevos descriptores HID en `GameControllers.swift`, mocks de batería/sensores para pruebas automatizadas y presets de pantalla/cutout para `Pixel Edition`.

### Oleada 2 — Sensores simulables y telemetría de compatibilidad (riesgo bajo)
1. Añadir proveedor simulable/opcional para `TYPE_LIGHT` y `TYPE_PROXIMITY` en un nuevo modo de control retrocompatible (sin romper `"ANC1–3"`), únicamente si las pruebas reales de Fase 3–5 muestran una app concreta que los exija.
2. Evaluar exposición descriptiva segura de capacidad nominal de batería o propiedades de software `PIXEL_*` sin declarar hardware ausente (`nfc`, `telephony`, `camera.level.full`, `strongbox_keystore`).

### Oleada 3 — Puente `LocalAuthentication` UX y `KeychainChipKeys` en iOS (riesgo medio)
1. Añadir `NSFaceIDUsageDescription` a [`Andarium/Config/Info.plist`](../../Andarium/Config/Info.plist) y crear una implementación productiva `KeychainChipKeys: ChipKeys` en `Andarium/Andarium/Live/` (Secure Enclave + `LAContext` para `ChipRole.code`), probándola primero de forma aislada en tests unitarios/dispositivo sin activar el bloqueo de discos por defecto.
2. Añadir conectores live `700/702/703/704` reutilizando intactos `GuestKeyStoreProtocol` y `GuestKeyStoreRules`, respetando estrictamente `inspectGuestFolder` (los discos schema 3 nunca deben crearse sobre instancias de `Andarium Original` que se quieran abrir en macOS/`boot_android.py`).

### Oleada 4 — HAL virtual de huella (`vsock 703`) en perfil opt-in de pruebas / `Pixel Edition` (riesgo medio-alto)
1. Construir un servicio guest mínimo opt-in que implemente el lado guest de `KNKS` v1 para el puerto `703` (verificado byte a byte contra `tests/unit/andarium/fixtures/keystore-golden.txt`), sin deshabilitar `p0009` en `Andarium Original` y sin anunciar StrongBox ni atestación de hardware.
2. Integrar `auth`/`enroll`/`cancel`/`match`/`result` (`failed`/`throttle`/`temporary`) con el puente `LocalAuthentication` de la Oleada 3 para probar `BiometricPrompt` local en apps seleccionadas.

### Oleada 5 — KeyMint/Weaver `KNKS` (`700/702/704`) y Camera `large` (riesgo alto)
1. Evaluar si el valor funcional justifica implementar los HALs guest completos de `bootstrap` (`704`), KeyMint (`700`) y Weaver (`702`) + política SELinux + ajuste de `verify-target-files.py` en una imagen independiente de `AndariumX` (fuera de `Andarium Original`). Mantener `nonsecure` como ruta segura por defecto hasta pasar pruebas completas de recuperación (`KeyStoreRecovery`), `rekey` y borrado (`erase`).
2. Evaluar elevación del tier de cámara (`small` → `large` 4K/48 MP) **solo** en dispositivos/perfiles con presupuesto de memoria verificado (sin provocar kills Jetsam bajo `1536 MiB` cuando no exista EVA).

---

## 5. Riesgos abiertos y verificaciones pendientes (`[UNKNOWN]` / `[BLOCKED]`)

- **`[UNKNOWN]`** Comportamiento real en iPhone 17 Pro Max (`iOS 27.3 RC`, `SideStore` gratuita sin EVA, techo `1536 MiB`) de los 3 streams de audio, cámara concurrente y estabilidad térmica bajo `KosmicKrisp`/`Metal 4`.
- **`[UNKNOWN]`** Si `Pixel Camera` o apps de Google específicas requieren `camera.level.full`, sensores `TYPE_LIGHT`/`TYPE_PROXIMITY` o `BiometricPrompt` para abrir sin cierre; pendiente de captura en Fases 3–5.
- **`[UNKNOWN]`** Cobertura exacta de `KeyStoreIndex.swift` y `GuestKeyStoreCode.swift` en el flujo UI final de iOS (existen en `AndariumCore`, pero su integración en vistas/live runtime no existe aún en este snapshot).
- **`[BLOCKED]`** Certificación Play Integrity `DEVICE`/`STRONG`, emulación Titan M2/StrongBox, telefonía/SMS saliente, NFC/pagos, Bluetooth clásico/audio y acceso a `Metal 4` en iOS Simulator.
