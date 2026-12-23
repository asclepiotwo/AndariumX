# Pixel Edition — Especificación y perfil de referencia

**Pixel Edition** es el sistema Android personalizado de AndariumX orientado a reproducir la experiencia de software y entorno de un **Google Pixel 10 Pro** dentro de los límites técnicos reales de Kernarium en iPhone.

## 1. Base técnica inicial y objetivo definitivo

- **Punto de partida:** el sistema `lineage_andarium` (LineageOS 24 / Android 17) de Andarium modificado progresivamente mediante **Estrategia D (Híbrida)** ([`ADR-009`](DECISIONS.md)).
- **Rol temporal de Magisk systemless:** Magisk systemless es una herramienta inicial para desarrollar, probar y modificar Pixel Edition rápidamente sin recompilar el IPA en cada cambio. **El objetivo definitivo NO es distribuir simplemente Andarium Original con un módulo Magisk o un launcher distinto**, sino evolucionar hacia un sistema **Pixel Edition** diferenciado, con sus propios componentes auténticos de Google, imágenes, configuraciones, servicios y actualizaciones.
- **Independencia futura de root:** En fases posteriores se investigará la posibilidad de que Pixel Edition funcione sin depender obligatoriamente de root, manteniendo root como opción para desarrollo y para el usuario.
- **Criterio de seguridad:** no sustituir componentes críticos (kernel, HALs `virtio`/vsock de cámara, audio, gráficos Mesa/Venus, sensores, input o almacenamiento) sin verificar dependencias y compatibilidad.
- **Alternativas:** si en el futuro se demuestra que otra base compatible con Android 17 + kernel Kernarium ofrece mejor resultado, se evaluará en [`DECISIONS.md`](DECISIONS.md) antes de migrar.

## 2. Perfil de referencia: Google Pixel 10 Pro

Especificaciones consultadas en documentación técnica pública (sujetas a verificación adicional en fases posteriores; **no inventar capacidades no documentadas**):

| Parámetro | Referencia Pixel 10 Pro | Uso en Pixel Edition (separado del host) |
| --- | --- | --- |
| Dispositivo / SoC | Google Pixel 10 Pro / Google Tensor G5 (3 nm, coprocesador Titan M2) | Referencia de identidad de software; el procesador Apple ejecuta el guest vía Kernarium. |
| Topología CPU física | ARM64 Octa-core: 1× Cortex-X4 (3.78 GHz), 5× Cortex-A725 (3.05 GHz), 2× Cortex-A520 (2.25 GHz) | **No** anunciar instrucciones o núcleos físicos inexistentes que rompan ART/ejecución; usar topología virtual estable (`application_vcpu_limit`). |
| GPU física | Imagination DXT-48-1536 | Se mantiene el pipeline real de Kernarium: Virgl (GLES 3.2) + Mesa Venus (Vulkan 1.4) sobre Apple Metal. |
| RAM | 16 GB LPDDR5X | **Solo referencia.** Nunca intentar reservar 16 GB si el iPhone no dispone de memoria; respetar `guest_memory_budget.hpp` y límites de iOS. |
| Pantalla | 6.3" LTPO OLED, 1280 × 2856 (~495 ppi), 1–120 Hz | Usable como perfil visual/resolución de referencia cuando el iPhone y la VRAM disponible lo permitan (`120 Hz` en pantallas ProMotion). |
| Batería | 4870 mAh típica (carga cable/Qi2) | Virtio battery sigue reportando nivel y estado real del iPhone; estudiar reporte de capacidad de diseño solo si es seguro e inocuo. |
| Almacenamiento | UFS 3.1/4.0 (128 GB – 1 TB) | Sigue respaldado por `data.img` ext4 disperso en APFS. |
| Sistema objetivo | Android 17 | Coincide con la base Android 17 de Andarium (`android-17.0.0_r1`). |

### Reglas sobre propiedades y atestación

- No alterar propiedades de hardware (`ro.hardware.*`, `ro.opengles.version`, propiedades de HALs Virtio) si eso rompe controladores o gráficos.
- No anunciar extensiones de CPU/ISA que el motor de Kernarium no implemente.
- **No falsificar atestaciones criptográficas de seguridad**, certificados de hardware, Play Integrity ni identidades Titan M2 frente a servidores externos.

## 3. Clasificación de hardware virtual y biometría

| Categoría | Componentes |
| --- | --- |
| **1. Hardware real del iPhone accesible vía Andarium** | CPU Apple (vía Kernarium), GPU Metal (vía Virgl/Venus), Pantalla/ProMotion 120 Hz, Cámaras, Micrófono, Altavoces, Acelerómetro, Giroscopio, Magnetómetro (con flag `compass`), GPS/Ubicación, Taptic Engine (háptica), Batería real, Red Wi-Fi/Celular (SLiRP + `virt_wifi`), Bluetooth LE central (experimental), Mandos HID. |
| **2. Hardware virtual por software** | Almacenamiento (`ubd0r`/`ubd1`), Portapapeles (`vsock 5562`), SMS entrantes (`vsock 5560`), KeyMint/Weaver por software (`vsock 700–704`), Síntesis de voz iOS (`vsock 5564`), GPU budget / térmico (`vsock 5559`). |
| **3. Hardware simulado para pruebas (a investigar)** | Sensor de huella virtual para pruebas funcionales en Android; posible puente separado con Face ID / Touch ID del iPhone sin suplantar seguridad criptográfica real. |
| **4. Hardware de referencia no reproducible** | Titan M2 físico, módem Exynos 5400 / telefonía celular nativa, radio Wi-Fi física directa, NFC/UWB físicos, sensor de proximidad/luz real si no hay API iOS utilizable (a verificar), carga rápida USB-C/Qi2 física. |

## 4. Integración progresiva de Google Apps y software Pixel

1. **Etapa 1 (GApps básicas):** Google Services Framework (GSF), Google Play Services, Google Play Store, dependencias y permisos privilegiados (`privapp-permissions`) indispensables, más inicio de sesión con cuenta Google si resulta compatible.
2. **Etapas posteriores (Experiencia Pixel completa):** Pixel Launcher (o equivalente auténtico compatible), Google Fotos, Google Maps, Gboard, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Cámara (si es compatible con el HAL actual), servicios de personalización y asistente de configuración inicial.

**Regla estricta:** instalar de forma incremental para aislar fallos de arranque, SELinux o dependencias. Toda app o paquete debe ser auténtico y proporcionado o autorizado por el usuario (ver [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md)).

## 5. Implementación de `Pixel Edition v0.1` (Fase 3 — Capa 1)

- **Perfil versionado:** [`profiles/pixel-10-pro.json`](../../profiles/pixel-10-pro.json) (`schemaVersion: 1`, `profileVersion: "0.1.0"`) separa estrictamente `referenceHardware`, `effectiveHardware` (4 GiB RAM reales verificados en iPhone 17 Pro Max `A3526`), `virtualHardware`, `unsupportedHardware`, `safeSystemProperties` y la denylist (`protectedPropertyPrefixes`, `protectedPropertyKeys`, `forbiddenValuePatterns`).
- **Módulo Magisk systemless blindado:** [`pixel-edition/magisk-module/`](../../pixel-edition/magisk-module/) (`andariumx_pixel_edition` v0.1.0) aplica únicamente propiedades descriptivas seguras (`ro.product.manufacturer/brand/model/marketname` y `ro.andariumx.*`), incluye guardia anti-bootloop (3 intentos sin `sys.boot_completed=1` crean `disable` y registran en `/data/adb/andariumx/recovery.log`), autodiagnóstico JSON (`bin/andariumx-diag`) y andamiaje vacío `system/product/etc/{permissions,sysconfig}/` para Fase 4.
- **Validador y empaquetador determinista:** [`pixel-edition/validate_pixel_edition.py`](../../pixel-edition/validate_pixel_edition.py) + [`pixel-edition/tests/test_pixel_edition.py`](../../pixel-edition/tests/test_pixel_edition.py).
- **Planos técnicos asociados:** [`GAPPS_INTEGRATION_BLUEPRINT.md`](GAPPS_INTEGRATION_BLUEPRINT.md) (auditoría EROFS solo lectura para Fase 4) y [`VIRTUAL_HARDWARE_BLUEPRINT.md`](VIRTUAL_HARDWARE_BLUEPRINT.md) (biometría `vsock 703` y HALs para Fases 5/6).
