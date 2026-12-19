# Identidad y hardware virtual Pixel 10 Pro (`VIRTUAL_HARDWARE.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.  
**Categorías obligatorias:**
1. **Real iPhone:** Funcional mediante el hardware real del iPhone.
2. **Abstracción:** Funcional mediante una abstracción de hardware (Virtio/HAL).
3. **Simulable:** Simulable mediante una implementación virtual (software/pruebas).
4. **Descriptivo:** Representable únicamente como información descriptiva (`build.prop`/sysfs).
5. **Incompatible / Desconocido:** Incompatible con el entorno actual o todavía desconocido.

---

## 1. Matriz de componentes e identidad Pixel 10 Pro

| Elemento | Referencia Pixel 10 Pro | Categoría | Análisis técnico y viabilidad en AndariumX |
| --- | --- | --- | --- |
| **Fabricante** | `Google` | **4. Descriptivo** `[PROPOSED]` | Ajustable vía propiedades (`ro.product.manufacturer` / overlay) en Pixel Edition (`Andarium` usa `Kernarium` en `lineage_andarium.mk`). Vigilar que ningún script/servicio interno `kernarium_*` dependa de `Kernarium`. |
| **Marca** | `google` | **4. Descriptivo** `[PROPOSED]` | Ajustable en Pixel Edition (`Andarium` usa `Andarium`). |
| **Modelo** | `Pixel 10 Pro` | **4. Descriptivo** `[PROPOSED]` | Ajustable (`ro.product.model`) para identidad de interfaz/apps y selector de dispositivo en Google Cuenta. |
| **Identificadores de producto** | `product.name` / `device` / `board` / fingerprint | **4. Descriptivo** `[PROPOSED]` | Modificable selectivamente (`ro.product.model/brand/name/device`). **Precaución `[VERIFIED]`:** `androidboot.hardware=cutf_cvm`, `androidboot.product.hardware.sku=haptics` y `androidboot.product.vendor.sku=<camera_layout>` son usados por `init`/HALs (`lineage_andarium.mk`, `android/lineage-24/README.md`) y **no** deben alterarse para imitar nombres físicos de Pixel. |
| **CPU y topología de núcleos** | ARM64 Octa-core (1×X4 + 5×A725 + 2×A520) | **2. Abstracción** + **4. Descriptivo** `[VERIFIED]` | Los vCPUs reales ejecutan sobre hilos Darwin en el chip Apple (`uml-vcpu-N-carrier`, máx. 8 vCPUs). `BoardConfig.mk` fija `cortex-a53` y ARMv8.2-A+LSE+DotProd. **No** anunciar extensiones de CPU inexistentes (SVE/MTE/PAC si no las soporta la ruta). |
| **Identificación SoC Tensor** | Google Tensor G5 | **4. Descriptivo** `[VERIFIED]` | `Build.SOC_MANUFACTURER` y `SOC_MODEL` (`ro.soc.*`) valen `Kernarium` / `Virtual CPU` en Andarium. Se pueden presentar descriptivamente solo si las apps Google no intentan cargar blobs propietarios de ISP/TPU Tensor incompatibles `[INFERRED]`. |
| **GPU** | Imagination DXT-48-1536 | **2. Abstracción** `[VERIFIED]` | La GPU real del iPhone (Apple Metal 4) se abstrae mediante **Virtio-GPU + Mesa Virgl/Venus + KosmicKrisp** (`ro.hardware.egl=kernarium`, `ro.hardware.vulkan=virtio`). No cambiar identificadores de driver GL/VK porque rompería Mesa. |
| **Memoria RAM** | 16 GB LPDDR5X | **2. Abstracción** + **4. Descriptivo** `[VERIFIED]` | `guest_memory_budget.hpp` gestiona el techo real (`mem=`). Con cuenta Apple gratuita en SideStore sin Extended Virtual Addressing el máximo real será **`1536 MiB`** (y si tiene EVA, limitado por Jetsam del iPhone 17 Pro Max). **Prohibido** intentar reservar 16 GB reales. |
| **Almacenamiento** | UFS 3.1/4.0 (128 GB – 1 TB) | **2. Abstracción** `[VERIFIED]` | Respaldado por `data.img` ext4 disperso sobre APFS (`4–128 GiB`, `disk-policy.json`), reportado con contabilidad exacta (`StorageManager` `p0007`). |
| **Pantalla** | 6.3" LTPO OLED Super Actua | **1. Real iPhone** + **2. Abstracción** `[VERIFIED]` | Usa el panel OLED del iPhone 17 Pro Max (`A3526`) mediante Metal + `KernariumEdges` (notches/Dynamic Island/esquinas). |
| **Densidad y resolución** | 1280 × 2856 (~495 ppi), hasta 120 Hz | **1. Real iPhone** + **2. Abstracción** `[VERIFIED]` | `DisplayOptions` / `ResolutionChoices` permite elegir resolución y `120 Hz` en pantallas ProMotion (`>= 100 Hz`, `androidboot.kernarium.high_refresh=1`). Pixel Edition puede ofrecer un preset `1280 × 2856` (o escalado nativo proporcional) como perfil de referencia. |
| **Batería** | 4870 mAh | **1. Real iPhone** (nivel/estado) + **4. Descriptivo** (capacidad nominal) `[VERIFIED]` | Virtio battery reporta nivel real (pasos de 5% en iOS) y estado de carga del iPhone. |
| **Cámaras** | Triple trasera + frontal Pixel | **1. Real iPhone** + **2. Abstracción** `[VERIFIED]` | Cámaras del iPhone expuestas vía Virtio-Camera (ID 65533, `/dev/video10+`) y Google Emulated Camera HAL (`p0030`, `camera_layouts.py`, hasta nivel `LIMITED`, nunca `FULL`). |
| **Sensores (acel., giro, brújula, luz, prox., térm.)** | Suite completa Pixel | **1. Real iPhone** (acel., giro, mag., térm.) / **5. Desconocido** (luz, prox.) `[VERIFIED]` | Acelerómetro, giroscopio y magnetómetro funcionan vía `CMMotionManager` (`vsock 5556`); térmico vía `IThermal` (`vsock 5559`). Luz ambiental y proximidad (`LOCAL_ENABLE_LIGHT := false` en `lineage_andarium.mk`) no están implementados; `prox`/luz podrían estudiarse como **3. Simulable** si alguna app los exige. |
| **Vibración** | Motor háptico | **1. Real iPhone** + **2. Abstracción** `[VERIFIED]` | Taptic Engine del iPhone vía `IVibrator` v4 (`vsock 5557`, `SKU=haptics`). |
| **Bluetooth** | Bluetooth LE / Clásico / Audio | **1. Real iPhone (BLE GATT)** / **5. Incompatible (Clásico/Audio)** `[VERIFIED]` | `CoreBluetoothRadio` + `vsock 5561` soporta **solo BLE central GATT** (requiere `ANDARIUM_BLUETOOTH_LE=on`). Sin emparejamiento, Bluetooth clásico ni audio BT. |
| **Wi-Fi** | Wi-Fi 7 físico | **2. Abstracción** `[VERIFIED]` | `virt_wifi` (`wlan0`, SSID `VirtWifi`) sobre `eth0` SLiRP que enruta por el Wi-Fi/5G real del iPhone. Sin Wi-Fi Direct, Aware ni RTT. |
| **NFC** | Chip NFC físico | **5. Incompatible** (`LOCAL_ENABLE_NFC := false`) `[VERIFIED]` | Sin acceso a NFC de iOS ni emulación de pagos (Host Card Emulation / Google Wallet). |
| **GPS / GNSS** | GNSS dual-band | **1. Real iPhone** + **2. Abstracción** `[VERIFIED]` | `CLLocationManager` -> `/dev/gnss0` (`IGnss/default` v7). Posiciones reales del iPhone; sin datos raw/satélites/efemérides. |
| **Sensor de huellas** | Huella ultrasónica bajo pantalla | **3. Simulable (pruebas)** + **5. Incompatible (cripto real)** `[VERIFIED]`/`[PROPOSED]` | `TARGET_DISABLE_BIOMETRICS_FACE := true` y sin HAL huella en `lineage_andarium.mk`. En fases futuras puede estudiarse un HAL virtual de pruebas o puente separado con Face ID, **nunca** como atestación criptográfica real. |
| **Reconocimiento facial** | Face Unlock Pixel | **3. Simulable (a estudiar)** / **5. Incompatible (Clase 3 hardware)** `[VERIFIED]` | Deshabilitado en `lineage_andarium.mk`. Face ID de iOS no puede generar claves `StrongBox` / BiometricPrompt Clase 3 verificables por Google. |
| **Features declaradas (`SystemConfig`)** | `PIXEL_*` / Google features | **4. Descriptivo** (software) / **Restringido** (hardware) `[PROPOSED]` | Se pueden añadir XML de features de software Pixel (ej. `com.google.android.feature.PIXEL_EXPERIENCE`, según compatibilidad) **sin** declarar features de hardware ausentes (`nfc`, `telephony`, `camera.level.full`, `strongbox_keystore`) que harían fallar apps o CTS. |

## 2. Frontera estricta de seguridad y atestación

- **`[VERIFIED]`** Andarium usa KeyMint/Gatekeeper por software (`vsock 700–704`) y arranca con `verifiedbootstate=orange`, `vbmeta.device_state=unlocked`, `flash.locked=0`.
- **`[VERIFIED]`** **Prohibición:** Pixel Edition no falsificará atestación de hardware Google/Titan M2, ni certificados StrongBox, ni tokens biométricos ante servicios externos.
