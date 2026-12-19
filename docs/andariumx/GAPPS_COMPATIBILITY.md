# Auditoría de compatibilidad con Google Apps (`GAPPS_COMPATIBILITY.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Situación verificada de partida en Andarium 1.3

- **`[VERIFIED]` Sin GApps ni microG:** `lineage_andarium` excluye por defecto Google Apps y Google Play Services ([`android/lineage-24/README.md`](../../android/lineage-24/README.md#android-product)).
- **`[VERIFIED]` Signature spoofing restringido (`p0007`):** El parche `p0007` en `frameworks/base` habilita signature spoofing **únicamente** para `com.google.android.gms` y `com.android.vending` firmados con la clave de **microG** (útil solo para microG, **no** aplica a paquetes oficiales de Google firmados con la clave real de Google, que en realidad llevan la firma original de Google).
- **`[VERIFIED]` EROFS de solo lectura + SELinux `enforcing`:** Las particiones `/system`, `/system_ext`, `/product`, `/vendor` y `/odm` son de solo lectura. Instalar GApps reales como aplicaciones privilegiadas del sistema requiere o bien **inyección systemless mediante módulo Magisk** en arranque (`init_boot-magisk.img` + overlay en `/product`/`/system_ext`/`/system`), o bien **reconstrucción de las particiones EROFS** en Linux.

## 2. Componentes prioritarios (Etapa 1 — GApps básicas)

| Componente | Requisitos técnicos y dependencias | Riesgos / Incompatibilidades previsibles |
| --- | --- | --- |
| **Google Services Framework (GSF)** (`com.google.android.gsf`) | APK privilegiado en `/system_ext/priv-app` o `/product/priv-app`, lista `privapp-permissions` explícita en `/etc/permissions/`, políticas SELinux compatibles (`priv_app`). | `[INFERRED]` Sin `privapp-permissions` XML y ubicación privilegiada, `PackageManager` provoca crash en `system_server` o deniega permisos en variante `user` (`ro.debuggable=0`). |
| **Google Play Services (GMS)** (`com.google.android.gms`) | Versión `arm64-v8a` para Android 17 (API 37, páginas 4 KiB), privilegios elevados, acceso a almacenamiento/red, WebView (`com.android.webview` o Google WebView), **alto consumo de RAM** en segundo plano (~250–450 MiB). | `[INFERRED]` Riesgo de presión de memoria/LMK si la RAM del invitado queda capada a **1536 MiB** por falta de `Extended Virtual Addressing` en cuenta gratuita SideStore. Posibles rechazos de Play Integrity / SafetyNet. |
| **Google Play Store** (`com.android.vending`) | APK privilegiado en `/product/priv-app/Phonesky`, `privapp-permissions`, firma original de Google intacta, dependencia de GMS y GSF. | `[INFERRED]` Descarga e instalación de apps ARM64/32-bit debería funcionar sobre `virt_wifi`, salvo comprobaciones de dispositivo certificado por Google. |
| **Servicios de cuentas Google** (`GoogleLoginService` / GMS auth) | Dependiente de GMS + GSF + WebView actualizado + reloj/zona horaria válidos (`kernarium_time_zone.sh` pasa zona del host). | `[UNKNOWN]` Si Google exige verificación de certificación CTS/Play Protect en dispositivos no registrados, el inicio de sesión podría bloquearse o mostrar aviso de "dispositivo no certificado" (solucionable con registro de GSF ID en dispositivos de pruebas o verificación en Fase 4). |
| **Asistente de configuración inicial** (`GoogleSetupWizard`) | En LineageOS 24 existe `SetupWizard` propio (`p0026`). Sustituirlo exige desactivar el de LineageOS y resolver dependencias de red/cuentas antes de completar el arranque. | `[INFERRED]` **Alto riesgo en primer arranque:** es preferible diferir `GoogleSetupWizard` hasta tener GSF/GMS/Play Store estables vía ADB/Magisk, manteniendo `SetupWizard` de 4 pasos en los primeros arranques. |
| **Permisos privilegiados y `sysconfig`** | Archivos XML en `/etc/permissions/` y `/etc/sysconfig/` (whitelists de ahorro de batería, permisos de ubicación/teléfono/contactos). | `[VERIFIED]` En builds `user` con SELinux `enforcing`, cualquier permiso privilegiado no listado impide arrancar `system_server` o rompe el servicio. |

## 3. Componentes futuros (Suite Google / Pixel — Etapas 2+)

| Componente | Requisitos y compatibilidad prevista | Obstáculos previsibles |
| --- | --- | --- |
| **Pixel Launcher** | Privilegiado (`priv-app`), requiere `recents` / `Quickstep` integrado con `SystemUI` y overlay de `config_recentsComponentName` (`p0010` personaliza `Launcher3`). | `[INFERRED]` Sustituir `Launcher3` por `Pixel Launcher` requiere alinear firmas/permisos de `Quickstep` y adaptar las extensiones de insets/taskbar que `p0010` aplicó a `Launcher3`. |
| **Google Search / Gemini** | Dependen de GMS, WebView, micrófono (Virtio audio capture) y opcionalmente asistente por defecto. | `[INFERRED]` Pueden consultar propiedades Pixel o disponibilidad de Tensor/AICore; Gemini en la nube es más viable que modelos locales AICore (que requieren NPU/TPU Tensor). |
| **Google Fotos / Maps / Gmail / YouTube / Chrome** | Mayoría instalables desde Play Store o como APK normales (`arm64-v8a`) una vez GSF/GMS funcionen; Chrome sustituye o convive con WebView. | `[INFERRED]` Alta viabilidad en gráficos gracias a GLES 3.2 + Vulkan 1.4 (`Mesa Venus`) y decodificación hardware H.264/HEVC/VP9 (`v4l2_codec2`). Vigilar memoria RAM disponible con Maps/YouTube/Chrome abiertos. |
| **Google Messages / Contacts / Phone** | `Contacts` es viable con sincronización GMS. `Messages` y `Phone` requieren revisar dependencias de `TelephonyProvider` (`p0034` sin `TeleService`, `android.hardware.telephony` desactivado). | `[VERIFIED]`/`[INFERRED]` Andarium no tiene pila de telefonía celular (`TARGET_NO_TELEPHONY := true`), solo SMS entrantes desde iOS (`KernariumSms`). `Phone` y funciones RCS de `Messages` pueden tener limitaciones o requerir configuración. |
| **Google Camera (Pixel Camera)** | Diseñada para ISP/TPU de Google Tensor (`libgcam`, nivel `FULL`/RAW/computational). | `[VERIFIED]`/`[INFERRED]` El HAL de Andarium (`hardware/google/camera` emulado, `p0030`) declara explícitamente no tener `camera.level.full` (`android/lineage-24/README.md#camera`). Es probable que Pixel Camera crashee o exija parche/alternativa compatible; **Aperture** (`p0031`) funciona garantizado. |
| **Pixel Wallpapers / Android System Intelligence** | `Pixel Wallpapers` (live wallpapers / fondos estáticos) es viable si depende solo de OpenGL/Vulkan estándar. `Android System Intelligence` (ASI) suele requerir firma Google/privilegios profundos y servicios Tensor. | `[UNKNOWN]` A evaluar componente a componente en Fase 5; ASI podría funcionar parcialmente (sin funciones NPU locales). |

## 4. Inicio de sesión Google y certificación / Play Integrity `[INFERRED]`

- **`[VERIFIED]` Estado base:** Bootloader reportado como desbloqueado (`verifiedbootstate=orange`, `vbmeta.device_state=unlocked`, `flash.locked=0`) y KeyMint por software (`vsock 700`).
- **`[INFERRED]` Implicación honesta:**
  - `MEETS_STRONG_INTEGRITY` y `MEETS_DEVICE_INTEGRITY` **no** son alcanzables legítimamente sin atestación de hardware respaldada por Google/OEM (y está prohibido falsificar certificados).
  - La app **Play Store** y el **inicio de sesión Google** en Android sin Play Integrity estricto suelen ser viables si GSF/GMS/Play Store están bien instalados como privilegiados y (cuando sea necesario) el dispositivo queda registrado como dispositivo de pruebas no certificado por Google, o mediante pruebas empíricas en Fase 4.
  - Aplicaciones bancarias o juegos con DRM/Play Integrity estricto (`DEVICE`/`STRONG`) pueden rechazar ejecutarse incluso con GApps funcionales.
