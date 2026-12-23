# Blueprint de integración de GApps y auditoría EROFS (`GAPPS_INTEGRATION_BLUEPRINT.md`)

**Fecha de auditoría:** 2026-12-23  
**Artefacto auditado (solo lectura):** `Payload/Andarium.app/andarium-system/guest/system.img` y `partition-layout.json` extraídos de `Andarium-1.3-20.ipa` (`CP2A.260605.016`, release `lineage24-mainline6.18-4k-20261214-los24-r39`, Android 17 / SDK 37, `user/release-keys`, `build_number: 72`, `security_patch: 2026-11-01`).  
**Herramientas:** `erofs-utils 1.9` (`dump.erofs` y `fsck.erofs` con soporte `zstd`) y verificación SHA-256 en Python.  
**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`.

> **Nota de alcance:** Este documento recoge exclusivamente hallazgos de solo lectura de la imagen `guest/system.img` oficial y diseña el contrato técnico para la **Fase 4** (integración incremental de GApps / microG y perfil `Pixel 10 Pro`). No se han modificado particiones, imágenes ni código fuente del repositorio.

---

## 1. Resumen exacto de las 5 particiones EROFS (`CP2A.260605.016`) `[VERIFIED]`

El disco de sistema (`guest/system.img`, `1,099,382,784` B, SHA-256 `4d54991a370b8a89841efee31b7a77ec8f51381a20b999696ef6cddcae4171f0`, tabla GPT alineada a `4096` B, `128` entradas) contiene 2 particiones boot-image-v4 sin kernel (`init_boot` en `20480` de `3874816` B; `recovery` en `3895296` de `16269312` B) y **5 particiones EROFS de solo lectura** comprimidas con **`zstd,15`** (`pcluster=16384`, según `android/lineage-24/overlay/lineage_andarium.mk` y cabecera `dump.erofs`).

Todos los SHA-256 calculados tras el corte por offset/tamaño coincidieron exactamente (`match=True`) con `partition-layout.json`:

| Partición | Inicio (bytes) | Tamaño (bytes) | Bloques (4 KiB) | Inodos | UUID EROFS | SHA-256 (`partition-layout.json`, verificado) |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `system` | `20164608` | `541978624` | `132319` | `3367` | `d392d8bb-6c67-58f7-b0b2-091ad46c5bc2` | `cc02b878cf323c8ee22bf6a17e34cf704e55c3ab99bbbd81a55f5d8155c84677` |
| `product` | `562143232` | `266747904` | `65124` | `435` | `453968ff-b43c-54b7-a506-a6a88682c128` | `d335f23e034d8d9e0fb8af4b6552f99e48c5d04a5fa44db1a4ad3fe2ac28ec40` |
| `system_ext` | `828891136` | `170020864` | `41509` | `3609` | `20e30fcd-6874-5b09-b843-55c5aabbaa10` | `2fac5deb5c33eca131136fc129e7f2f89ea61c94b3a0661c3148457d937ae5dd` |
| `vendor` | `998912000` | `100159488` | `24453` | `765` | `2b96c597-1e2f-5ee1-9851-c4a9fa9de36e` | `f1de9c12bfb7da00576d76eadc1719a1c3df9852801eea8cbf416c8d656c3a12` |
| `odm` | `1099071488` | `290816` | `71` | `22` | `4bd71fa4-60a6-5216-9ef1-00258e0f0150` | `a99a5c6a3f807b5e7947f5db8942fda334ed93b74e41a4fad03c2548c5fdfbea` |

**Atributos comunes del sistema de archivos (`dump.erofs`) `[VERIFIED]`:**
- Magic: `0xE0F5E1E2`, `blocksize: 4096`, `sb_size: 128`, `compr_algs: zstd`.
- Compatible features: `sb_csum`, `mtime`, `xattr_filter`.
- Incompatible features: `lz4_0padding`, `compr_cfgs`, `big_pcluster`.
- Versión mínima de kernel upstream requerida: `6.10` (el invitado ejecuta `6.18.67-gc7cdb70f3102`).
- Verificación `fsck.erofs -d9` (solo comprobación): **`No errors found` (`rc=0`)** en las particiones inspeccionadas.
- **Observación técnica de extracción:** `fsck.erofs --extract` sobre `/tmp` (`tmpfs`) completó `system` y `product` (`rc=0`), pero devolvió `I/O error occurred when verifying data chunk` al extraer `system_ext` (`nid 5077632`), `vendor` (`nid 2068480`) y `odm` (`nid 50`); sin embargo, la lectura selectiva con `dump.erofs --path=... --cat` y `--ls` funcionó sin errores en las 5 particiones (y una segunda prueba de `fsck.erofs --extract` sobre `odm.img` finalizó con `rc=0`).
- **Montaje en el invitado (`/vendor/etc/fstab.uml`) `[VERIFIED]`:** las 5 particiones se montan `erofs ro wait,first_stage_mount`; `/data` es `ext4` (`nodev,noatime,nosuid,discard,errors=panic`, con `quota` y `reservedsize=128M`); swap comprimido `zram0` al `50%` de RAM activado tras `sys.boot_completed=1`.

---

## 2. Hallazgos reales en `build.prop` y `kernel-command-line.txt` `[VERIFIED]`

Se leyeron los 5 archivos activos (`system/system/build.prop`, `product/etc/build.prop`, `system_ext/etc/build.prop`, `vendor/build.prop`, `odm/etc/build.prop`) además de `system/system/system_dlkm/etc/build.prop`.

### 2.1 Identidad `ro.product.*`, `ro.build.*` y SoC

| Clave | `system` (`/system/build.prop`) | `product` (`/etc/build.prop`) | `system_ext` (`/etc/build.prop`) | `vendor` (`/build.prop`) | `odm` (`/etc/build.prop`) |
| --- | --- | --- | --- | --- | --- |
| `ro.product.<part>.brand` | `Android` | `Andarium` | `Andarium` | `Andarium` | `Andarium` |
| `ro.product.<part>.device` | `generic` | `andarium` | `andarium` | `andarium` | `andarium` |
| `ro.product.<part>.manufacturer` | `Android` | `Kernarium` | `Kernarium` | `Kernarium` | `Kernarium` |
| `ro.product.<part>.model` | `Generic System` | `Andarium Virtual Device` | `Andarium Virtual Device` | `Andarium Virtual Device` | `Andarium Virtual Device` |
| `ro.product.<part>.name` | `generic_system` | `lineage_andarium` | `lineage_andarium` | `lineage_andarium` | `lineage_andarium` |
| `ro.build.fingerprint` | `Andarium/lineage_andarium/andarium:17/CP2A.260605.016/72:user/release-keys` | *(idéntico)* | *(vía `ro.system_ext.build.fingerprint`)* | *(vía `ro.vendor.build.fingerprint`)* | *(vía `ro.odm.build.fingerprint`)* |
| `ro.soc.manufacturer` / `ro.soc.model` | *(no definido)* | *(no definido)* | *(no definido)* | *(eliminados por blacklist)* | `Kernarium` / `Virtual CPU` |

**Observaciones críticas `[VERIFIED]`:**
- Ninguna de las 5 particiones define claves desnudas `ro.product.manufacturer`, `ro.product.brand`, `ro.product.model`, `ro.product.name`, `ro.product.device`, `ro.product.marketname` ni `ro.product.property_source_order`. Android las sintetiza desde las claves por partición (`ro.product.<part>.*`).
- `ro.product.board=andarium`, `ro.board.platform=vsoc_arm64`, `ro.board.api_level=202604`, `ro.board.api_frozen=true`, `ro.product.first_api_level=37`, `ro.lineage.device=andarium`.
- `ro.build.type=user`, `ro.build.tags=release-keys`, `ro.debuggable=0`, `ro.force.debuggable=0`, `ro.secure=1`, `ro.adb.secure=1` (presente en `system` y `system_ext`).
- `system/system_dlkm/etc/build.prop` también lleva `ro.product.system_dlkm.*` con `Andarium`/`Kernarium`/`lineage_andarium`.
- `ro.build.version.sdk=37`, `ro.build.version.sdk_full=37.0`, `ro.build.version.release=17`, `ro.build.version.security_patch=2026-11-01`, `ro.vendor.build.security_patch=2026-11-01`, `ro.vendor.boot_security_patch=2026-11-01`.
- `ro.product.page_size=4096`, `ro.product.cpu.pagesize.max=16384`, `ro.product.build.16k_page.enabled=false`, `ro.product.build.no_bionic_page_size_macro=true`.

### 2.2 Hardware, gráficos, ART/Zygote, permisos, APEX, LMK, Kernarium y debug

| Categoría | Claves y valores verificados | Partición / Origen |
| --- | --- | --- |
| **Permisos privilegiados** | `ro.control_privapp_permissions=enforce` *(duplicado en ambas)* | `product`, `vendor` |
| **Zygote / ART / Dalvik** | `ro.zygote=zygote64_32`, `ro.bionic.arch=arm64`, `ro.bionic.cpu_variant=cortex-a53`, `ro.bionic.2nd_arch=arm`, `ro.bionic.2nd_cpu_variant=cortex-a53`, `dalvik.vm.isa.arm64.variant=cortex-a53`, `dalvik.vm.isa.arm64.features=lse,dotprod`, `dalvik.vm.isa.arm.variant=cortex-a53`, `dalvik.vm.isa.arm.features=default`, `dalvik.vm.dex2oat64.enabled=true`, `dalvik.vm.heapstartsize=8m`, `dalvik.vm.heapgrowthlimit=192m`, `dalvik.vm.heapsize=512m`, `dalvik.vm.heaptargetutilization=0.75`, `dalvik.vm.heapminfree=512k`, `dalvik.vm.heapmaxfree=8m`, `ro.dalvik.vm.enable_uffd_gc=true`, `dalvik.vm.systemuicompilerfilter=speed`, `dalvik.vm.usejit=true`, `dalvik.vm.usap_pool_enabled=false`, `dalvik.vm.useartservice=true` | `system`, `product`, `vendor` |
| **LMK / Memoria** | `ro.lmk.gpu_reclaim=true`, `persist.sys.zram_enabled=1` | `product`, `vendor` |
| **APEX / Storage** | `ro.apex.updatable=true`, `apexd.config.compressed_apex=false`, `apexd.config.use_fiemap=false`, `ro.boot.dynamic_partitions=false`, `ro.build.ab_update=false`, `external_storage.casefold.enabled=1`, `external_storage.sdcardfs.enabled=0`, `persist.sys.fuse.passthrough.enable=true` | `system`, `product`, `vendor` |
| **Gráficos / Media / Cámara** | `ro.hardware.virtual_device=1`, `vendor.hwc.drm.device=/dev/dri/card0`, `ro.vendor.hwcomposer.pmem=/dev/block/pmem1`, `ro.surface_flinger.supports_background_blur=1`, `ro.surface_flinger.running_without_sync_framework=true`, `service.sf.prime_shader_cache=0`, `ro.hwui.use_vulkan=` *(vacío)*, `ro.vendor.camera.config=v4l2`, `ro.camera.enableLazyHal=true`, `media.c2.hal.selection=aidl`, `ro.vendor.v4l2_codec2.encoder.supported.{h264,hevc}=true`, `ro.vendor.v4l2_codec2.decoder.supported.{h264,hevc,vp9}=true`, `ro.vendor.v4l2_codec2.encode_concurrent_instances=8`, `ro.vendor.v4l2_codec2.decode_concurrent_instances=4`, `ro.vendor.v4l2_codec2.video_pixel_rate=108000000`, `ro.vendor.v4l2_codec2.video_decode_pixel_rate=456192000` | `product`, `system_ext`, `vendor` |
| **Audio / Red / Wi-Fi / BT** | `ro.hardware.audio.tinyalsa.period_count=4`, `ro.hardware.audio.tinyalsa.period_size_multiplier=4`, `ro.audio.ihaladaptervendorextension_enabled=true`, `sys.use_memfd=true`, `aaudio.mmap_policy=1`, `aaudio.mmap_exclusive_policy=1`, `wifi.interface=wlan0`, `wifi.direct.interface=p2p-dev-wlan0`, `ro.vendor.virtwifi.port=eth2`, `wlan.driver.status=ok`, `bluetooth.hci.timeout_milliseconds=5000`, `bluetooth.profile.*` *(deshabilitados salvo GATT cuando `ro.boot.kernarium.bluetooth=1`)* | `product`, `system_ext`, `vendor` |
| **Kernarium / Google / SUW** | `ro.kernarium.display_edges=1`, `ro.kernarium.display_edges_boot=1`, `ro.kernarium.speech=1`, `ro.kernarium.media_bridge=1`, `ro.com.google.clientidbase=android-google`, `ro.com.google.locationfeatures=1`, `remote_provisioning.hostname=preprod-remoteprovisioning.googleapis.com`, `remote_provisioning.tee.rkp_only=1`, `setupwizard.theme=glif_expressive`, `setupwizard.feature.day_night_mode_enabled=true`, `ro.config.ignore_use32bitabi=true`, `ro.lockscreen.disable.default=true`, `ro.launcher.depth.widget=0` | `product`, `system_ext` |
| **Debug / ADB** | `persist.adb.tcp.port=5555`, `debug.atrace.tags.enableflags=0`, `debug.c2.use_dmabufheaps=1`, `debug.stagefright.c2inputsurface=-1`, `persist.debug.dalvik.vm.core_platform_api_policy=just-warn`, `persist.sys.strictmode.disable=true` | `system`, `product`, `vendor` |

**Propiedades inyectadas en arranque por `/vendor/etc/init/init.kernarium.rc` desde `kernel-command-line.txt` `[VERIFIED]`:**
- `androidboot.hardware=cutf_cvm`, `androidboot.fstab_suffix=uml`, `androidboot.selinux=enforcing`, `androidboot.verifiedbootstate=orange`, `androidboot.vbmeta.device_state=unlocked`, `androidboot.flash.locked=0`.
- `ro.hardware.egl=kernarium`, `ro.hardware.gralloc=minigbm`, `ro.hardware.hwcomposer=drm_hwcomposer`, `ro.vendor.hwcomposer.display_finder_mode=drm`, `ro.vendor.hwcomposer.display_framebuffer_format=rgba`, `ro.hardware.vulkan=virtio`, `ro.opengles.version=196610`, `ro.cpuvulkan.version=0`, `debug.hwui.renderer=skiagl`, `ro.zygote.disable_gl_preload=false`, `debug.mesa.vn.perf=no_async_mem_alloc`, `ro.hardware.audio.primary=goldfish`, `ro.setupwizard.mode=OPTIONAL`, `debug.sf.vsync_reactor_ignore_present_fences=true`, `debug.sf.nobootanimation=1`.
- `init.kernarium.rc` registra en `kmsg`: `GUEST_BUILD_FINGERPRINT: ${ro.build.fingerprint}`.

---

## 3. Matriz de cruce: `profiles/pixel-10-pro.json` / `system.prop` vs. `build.prop` real

**Nota `[VERIFIED]`:** Se cruzaron **las 9 claves exactas** de `safeSystemProperties` en [`profiles/pixel-10-pro.json`](../../profiles/pixel-10-pro.json) y [`pixel-edition/magisk-module/system.prop`](../../pixel-edition/magisk-module/system.prop) (coincidencia `1:1`) contra los 5 `build.prop` reales, `system_dlkm/etc/build.prop`, `init.kernarium.rc` y los 5 `*_property_contexts` de `guest/system.img`.

| Propiedad en `system.prop` / `profiles/pixel-10-pro.json` | Estado en imagen base (`guest/system.img`) | Colisión con `cutf_cvm` / Mesa / `v4l2_codec2` / Audio / ART / `kernarium_*` | Contexto SELinux real (`plat_property_contexts`) | Dictamen `[VERIFIED]` / `[PROPOSED]` |
| --- | --- | --- | --- | --- |
| `ro.product.manufacturer=Google` | No existe la clave desnuda; las variantes por partición valen `Kernarium` (`Android` en `system`) | **CERO colisiones.** Ningún script `init` (`init.kernarium.rc`, `kernarium_*.rc`) ni HAL gráfico/audio/vídeo consulta `ro.product.*manufacturer`. | `build_prop` | `[VERIFIED]`/`[PROPOSED]` Segura vía Magisk `system.prop` (`resetprop`). Verificar en primer arranque que `Build.MANUFACTURER` refleje `Google` frente a `ro.product.<part>.manufacturer`. |
| `ro.product.brand=google` | No existe la clave desnuda; particiones valen `Andarium` (`Android` en `system`) | **CERO colisiones.** | `build_prop` | `[VERIFIED]`/`[PROPOSED]` Segura para identidad descriptiva. |
| `ro.product.model=Pixel 10 Pro` | No existe la clave desnuda; particiones valen `Andarium Virtual Device` (`Generic System` en `system`) | **CERO colisiones.** | `build_prop` | `[VERIFIED]`/`[PROPOSED]` Segura para identidad descriptiva (UI de Android y selector de cuenta Google). |
| `ro.product.marketname=Pixel 10 Pro` | **Ausente** en los 5 `build.prop` | **CERO colisiones.** | **NO declarada explícitamente** -> cae en `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Advertencia SELinux: al heredar `default_prop`, procesos `untrusted_app` pueden recibir denegación AVC al leerla bajo `SELinux enforcing`; legible por `system_server`/root/shell o añadiendo regla en `property_contexts` en Capa 2. |
| `ro.andariumx.edition=pixel` | **Ausente** en los 5 `build.prop` y `*_property_contexts` | **CERO colisiones.** | `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Segura; misma nota de visibilidad SELinux para `untrusted_app`. |
| `ro.andariumx.version=0.1.0` | **Ausente** en los 5 `build.prop` y `*_property_contexts` | **CERO colisiones.** | `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Segura; misma nota de visibilidad SELinux para `untrusted_app`. |
| `ro.andariumx.reference_model=Pixel 10 Pro` | **Ausente** en los 5 `build.prop` y `*_property_contexts` | **CERO colisiones.** | `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Segura; misma nota de visibilidad SELinux para `untrusted_app`. |
| `ro.andariumx.reference_soc=Tensor G5` | **Ausente** en los 5 `build.prop` y `*_property_contexts` | **CERO colisiones.** No afecta `ro.soc.manufacturer`/`ro.soc.model` (`Kernarium` / `Virtual CPU` en `odm`). | `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Segura; misma nota de visibilidad SELinux para `untrusted_app`. |
| `ro.andariumx.virtual=1` | **Ausente** en los 5 `build.prop` y `*_property_contexts` | **CERO colisiones.** | `*` (`u:object_r:default_prop:s0`) | `[VERIFIED]`/`[INFERRED]` Segura; misma nota de visibilidad SELinux para `untrusted_app`. |

**Propiedades protegidas verificadas contra el hardware real `[VERIFIED]`:**
- `profiles/pixel-10-pro.json` ya bloquea correctamente `androidboot.*`, `ro.boot.*`, `ro.hardware*`, `ro.board.*`, `ro.opengles.*`, `ro.cpuvulkan.*`, `ro.vendor.*`, `ro.odm.*`, `vendor.*`, `odm.*`, `debug.{hwui,sf,mesa}.*`, `ro.product.cpu.*`, `ro.bionic.*`, `dalvik.vm.*`, `apexd.*`, `ro.lmk.*`, `ro.kernarium.*`, `sys.kernarium.*`, `persist.sys.kernarium.*`, `ro.adb.*`, `service.adb.*`, `ro.camera.*`, `ro.media.*`, `ro.audio.*`, `aaudio.*`, `bluetooth.*`, `ctl.*`, `ro.soc.*`, `ro.zygote`, `ro.control_privapp_permissions`, `ro.product.page_size`, `ro.build.fingerprint`, `ro.product.{device,name,board}`, `sys.use_memfd`, etc.
- **Sugerencia de endurecimiento menor `[PROPOSED]`:** añadir también `ro.product.first_api_level` (`37` en `vendor`), `ro.product.build.16k_page.enabled` (`false` en `vendor`) y `ro.product.{vendor,odm,system,product,system_ext,system_dlkm}.` a `protectedPropertyKeys`/`protectedPropertyPrefixes` de `profiles/pixel-10-pro.json` si se desea blindarlas explícitamente (hoy `system.prop` no las toca).
- **`ro.soc.manufacturer` / `ro.soc.model`** (`Kernarium` / `Virtual CPU` en `odm/etc/build.prop`, eliminados de `vendor/build.prop` por blacklist) permanecen protegidos por `ro.soc.`, evitando posibles rutas/blobs Tensor incompatibles `[INFERRED]`.
- **`ro.build.fingerprint`** permanece sin cambios (`init.kernarium.rc` la emite a `kmsg` e identifica la release `CP2A.260605.016`).

---

## 4. Inventario existente de apps, `privapp-permissions`, `sysconfig`, features y SELinux `[VERIFIED]`

### 4.1 Apps relevantes y ausencia de microG/GApps

- **No existen stubs ni APKs de GApps ni microG** en ninguna partición (`/system`, `/product`, `/system_ext`, `/vendor`, `/odm`).
- **Rutas `app/` y `priv-app/` reales:**
  - `system`: 14 en `/system/app`, 32 en `/system/priv-app` (incluye `FusedLocation`, `ManagedProvisioning`, `NetworkStack`, `PackageInstaller`, `PermissionController` vía APEX, `SettingsProvider`, `TelephonyProvider`). Ni `vendor` ni `odm` tienen `app/` ni `priv-app/`.
  - `product`: 14 en `/product/app` (incluye **`Aperture`**, `Etar`, `Glimpse`, `LatinIME`, `TalkBack`, `eSpeakNG`, `messaging`, **`webview`**), 1 en `/product/priv-app` (`SettingsIntelligence`).
  - `system_ext`: 5 en `/system_ext/app` (incluye **`KernariumIcons`**, **`KernariumSms`**), 16 en `/system_ext/priv-app` (incluye **`KernariumEdges`**, **`KernariumSpeech`**, **`Launcher3QuickStep`**, **`LineageSetupWizard`**, `LineageParts`, `LineageSettingsProvider`, `Seedvault`, `Settings`, `StatementService`, `StorageManager`, `SystemUI`, `ThemePicker`).

### 4.2 Todos los XML existentes con `<privapp-permissions>` (19 archivos)

| Partición | Archivo | Paquete(s) |
| --- | --- | --- |
| `system` | `/system/etc/permissions/NetworkStack.xml` | `com.android.networkstack` |
| `system` | `/system/etc/permissions/com.android.documentsui.xml` | `com.android.documentsui` |
| `system` | `/system/etc/permissions/com.android.intentresolver.xml` | `com.android.intentresolver` |
| `system` | `/system/etc/permissions/privapp-permissions-platform.xml` | `41` paquetes AOSP (incluye `com.android.launcher3`; **NO** incluye GMS/GSF/Vending/microG) |
| `product` | `/etc/permissions/com.android.settings.intelligence.xml` | `com.android.settings.intelligence` |
| `system_ext` | `/etc/permissions/LineageParts.xml` | `org.lineageos.lineageparts` |
| `system_ext` | `/etc/permissions/LineageSettingsProvider.xml` | `org.lineageos.lineagesettings` |
| `system_ext` | `/etc/permissions/LineageSetupWizard.xml` | `org.lineageos.setupwizard` |
| `system_ext` | `/etc/permissions/android.software.theme_picker.xml` | `com.android.wallpaper` |
| `system_ext` | `/etc/permissions/com.android.launcher3-extra.xml` | `com.android.launcher3` (`ACCESS_CONTEXTUAL_SEARCH`) |
| `system_ext` | `/etc/permissions/com.android.launcher3.xml` | `com.android.launcher3` (`17` permisos incl. Quickstep y `PERSONAL_CONTEXT_*`) |
| `system_ext` | `/etc/permissions/com.android.settings.xml` | `com.android.settings` |
| `system_ext` | `/etc/permissions/com.android.statementservice.xml` | `com.android.statementservice` |
| `system_ext` | `/etc/permissions/com.android.storagemanager.xml` | `com.android.storagemanager` |
| `system_ext` | `/etc/permissions/com.android.systemui.xml` | `com.android.systemui` |
| `system_ext` | `/etc/permissions/permissions_com.stevesoltys.seedvault.xml` | `com.stevesoltys.seedvault` |
| `system_ext` | `/etc/permissions/privapp-permissions-android.kernarium.edges.xml` | `android.kernarium.edges` (`CHANGE_OVERLAY_PACKAGES`) |
| `system_ext` | `/etc/permissions/privapp-permissions_com.android.telephony.qns.xml` | `com.android.telephony.qns` |
| `vendor` | `/etc/permissions/privapp-permissions-cuttlefish.xml` | `com.android.google.gce.gceservice` |

### 4.3 `sysconfig` relevante ya presente `[VERIFIED]`

- **`/product/etc/sysconfig/lineage-component-overrides.xml`:** **ya desactiva** los componentes de actualización OTA para:
  - `com.android.vending`: `.systemupdateactivity.SettingsSecurityEntryPoint`, `.systemupdateactivity.SystemUpdateActivity`, `.systemupdate.SystemUpdateSettingsContentProvider`.
  - `com.google.android.gms`: `.update.control.NotificationControl`, `.update.OtaSuggestionActivity`, `.update.OtaSuggestionSummaryProvider`, `.update.phone.PopupDialog`, `.update.SystemUpdateActivity`, `.update.SystemUpdateGcmTaskService`, `.update.SystemUpdatePersistentListenerService`, `.update.SystemUpdateService`.
  - `com.google.android.setupwizard`: `.update.OtaUpdateActivity`.
- Otros `sysconfig` relevantes:
  - `/system/etc/sysconfig/com.google.android.mainline.patchlevel.2.xml` (feature `com.google.android.mainline.patchlevel.2`).
  - `/system/etc/sysconfig/hiddenapi-package-whitelist.xml` (incluye `com.android.launcher3`).
  - `/product/etc/sysconfig/com.android.messaging.allowlist.xml` y `/system_ext/etc/sysconfig/power-save-android.kernarium.edges.xml` (`allow-in-power-save`).
  - `/system_ext/etc/sysconfig/allowlist_com.stevesoltys.seedvault.xml` (`backup-transport-whitelisted-service`, `hidden-api-whitelisted-app`, `allow-in-power-save`).
  - `/system_ext/etc/sysconfig/preinstalled-packages-{gsi,handheld}-system-ext.xml` (asignan `com.android.launcher3` a `SYSTEM` y `FULL`).
  - `/product/etc/sysconfig/initial-package-stopped-states-org.lineageos.aperture.xml` (`org.lineageos.aperture` `stopped="false"`).

### 4.4 Features `android.software.*` / `android.hardware.*` clave `[VERIFIED]`

- **Presentes:** `android.software.webview`, `android.software.credentials`, `android.software.live_wallpaper`, `android.software.window_magnification`, `android.software.freeform_window_management`, `android.software.sip(.voip)`, `android.software.cts`, `android.software.app_widgets`, `android.software.backup`, `android.software.home_screen`, `android.software.input_methods`, `android.software.autofill`, `android.software.picture_in_picture`, `android.software.activities_on_secondary_displays`, `android.software.companion_device_setup`, `android.software.managed_users`, `android.software.secure_lock_screen`, `android.software.device_admin`, `android.software.device_id_attestation`, `android.software.ipsec_tunnels`, `android.software.voice_recognizers`, `android.hardware.location.gps`, `android.hardware.wifi`, `android.hardware.opengles.aep`, `android.hardware.vulkan.{compute-0,level-1,version-1_4}`, `android.hardware.keystore.app_attest_key`, `android.hardware.security.model.compatible`, `android.hardware.telephony.messaging` *(solo SMS entrante desde host; sin pila celular)*.
- **Condicionales por SKU/flag de arranque:** `android.hardware.sensor.compass` (`kernarium_compass/`), `android.hardware.bluetooth` y `android.hardware.bluetooth_le` (`kernarium_bluetooth/`), y `android.hardware.camera*` (layouts en `sku_*/kernarium_camera.xml`; nunca `camera.level.full`).
- **Excluida explícitamente:** **`android.hardware.location.network`** en `/vendor/etc/permissions/aosp_excluded_hardware.xml` (`<unavailable-feature>`). `[INFERRED]` Esto afecta a proveedores de ubicación de red si GMS intenta anunciarse como proveedor NLP sin revisar la política.
- **Ausentes:** `nfc`, `uwb`, `fingerprint`, `biometrics.face`, `strongbox`, `camera.level.full`, `android.hardware.telephony` (voz/datos).

---

## 5. Blueprint exacto para Fase 4 (Integración de GApps / Pixel Edition)

### 5.1 Ubicación de APKs privilegiados `[PROPOSED]`

Con la base actual (`ro.control_privapp_permissions=enforce` en `product` y `vendor`, y particiones EROFS de solo lectura), en **Capa 1** (módulo Magisk systemless dentro de `data.img`) o **Capa 2** (reconstrucción EROFS en Linux):

| Componente | Ruta recomendada | Motivo / Referencia |
| --- | --- | --- |
| **Google Services Framework** (`com.google.android.gsf`) | `/product/priv-app/GoogleServicesFramework/` *(alt. `/system_ext/priv-app/GoogleServicesFramework/`)* | `[VERIFIED]` `plat_seapp_contexts` ya mapea `com.google.android.gsf` (`isPrivApp=true`) a `domain=gmscore_app`. |
| **Google Play Services** (`com.google.android.gms`) | `/product/priv-app/PrebuiltGmsCore/` *(arm64-v8a, API 37, páginas 4 KiB)* | `[VERIFIED]` `plat_seapp_contexts` ya mapea `com.google.android.gms`, `com.google.android.gms.*` y `com.google.android.gms:*` (`isPrivApp=true`) a `domain=gmscore_app` (`type=privapp_data_file`, `levelFrom=user`). |
| **Google Play Store** (`com.android.vending`) | `/product/priv-app/Phonesky/` | `[VERIFIED]` `lineage-component-overrides.xml` ya apunta a `com.android.vending` y desactiva su actividad OTA. Ejecutará en `domain=priv_app` (`minTargetSdkVersion=37`) o `priv_app_36` (`< 37`). |
| **Dependencias / librerías opcionales** | `/product/etc/permissions/` y `/product/priv-app/` | Evitar tocar `/system/priv-app/` salvo necesidad estricta para mantener mínima la superficie de overlay sobre `system`. |
| **Librerías nativas (si se extraen)** | `<app>/lib/arm64/` *(alineadas a 16 KiB preferible; 4 KiB mínimo)* | `[VERIFIED]` `PRODUCT_MAX_PAGE_SIZE_SUPPORTED := 16384` y kernel de 4 KiB. |

### 5.2 Archivos `privapp-permissions-*.xml` y `sysconfig/*.xml` requeridos `[PROPOSED]`

Bajo **`ro.control_privapp_permissions=enforce`** (`[VERIFIED]` en `product` y `vendor`), **si cualquier APK en `/system/priv-app`, `/system_ext/priv-app` o `/product/priv-app` solicita un permiso privilegiado no listado en la allowlist de su misma partición (o `system`), `PackageManagerService` aborta el arranque de `system_server`**.

1. **`/product/etc/permissions/privapp-permissions-google-product.xml`** (o en `/system_ext/etc/permissions/` si se ubican allí):
   - Debe generarse **a partir de los `uses-permission` reales de cada APK suministrado por el usuario** (usando `aapt2 dump permissions` y cruzando con los permisos `signature|privileged` de la API 37).
   - Bloques separados obligatorios:
     - `<privapp-permissions package="com.google.android.gms">`
     - `<privapp-permissions package="com.google.android.gsf">`
     - `<privapp-permissions package="com.android.vending">`
2. **`/product/etc/sysconfig/google.xml`** (mínimo para arranque y segundo plano estable):
   - `<allow-in-power-save package="com.google.android.gms" />` y `<allow-in-data-usage-save package="com.google.android.gms" />`
   - `<allow-in-power-save-except-idle package="com.google.android.gms" />` (evaluar con el presupuesto de **1536 MiB** RAM).
   - `<initial-package-state package="com.google.android.gms" stopped="false" />`, `<initial-package-state package="com.google.android.gsf" stopped="false" />`, `<initial-package-state package="com.android.vending" stopped="false" />`.
   - `<app-link package="com.google.android.gms" />` / `<hidden-api-whitelisted-app>` solo si la versión de GMS/Phonesky los exige.
   - `<install-in-user-type>` para `SYSTEM` y `FULL` si se requiere alineamiento con usuarios Android 17.
   - **No** sobrescribir `/product/etc/sysconfig/lineage-component-overrides.xml` (`[VERIFIED]`), porque ya neutraliza los servicios OTA de GMS, Vending y SetupWizard.
3. **Ubicación / Features:** si en el futuro se requiere ubicación de red (NLP), verificar el impacto de `<unavailable-feature name="android.hardware.location.network" />` en `/vendor/etc/permissions/aosp_excluded_hardware.xml` (`[VERIFIED]`).

### 5.3 Etiquetado SELinux bajo `androidboot.selinux=enforcing` `[VERIFIED]` / `[INFERRED]`

- **`plat_file_contexts` `[VERIFIED]`:**
  - `/system(/.*)?`, `/(product|system/product)(/.*)?` y `/(system_ext|system/system_ext)(/.*)?` llevan `u:object_r:system_file:s0`.
  - `/(product|system/product)/lib(64)?(/.*)?` y `/(system_ext|system/system_ext)/lib(64)?(/.*)?` llevan `u:object_r:system_lib_file:s0`.
  - `/data/adb(/.*)?` lleva `u:object_r:adb_data_file:s0`.
  - `product_file_contexts` solo añade `/product/bin/tombstone_transmit`; `product_seapp_contexts` está vacío.
- **`plat_seapp_contexts` y `plat_sepolicy.cil` `[VERIFIED]`:**
  - `gmscore_app` **ya existe** en la política compilada (`284` referencias en `plat_sepolicy.cil`, `3,299,432` B), así como `priv_app` y `priv_app_36`.
  - `com.google.android.gms` / `gms.*` / `gms:*` y `com.google.android.gsf` (`isPrivApp=true`) ya transicionan automáticamente a `domain=gmscore_app`, `type=privapp_data_file`, `levelFrom=user`.
  - `magisk` **no** aparece en `plat_sepolicy.cil` (Magisk parchea la política en memoria al arrancar `init_boot-magisk.img`).
- **Regla obligatoria para overlays Magisk (`post-fs-data.sh` / `customize.sh`) `[INFERRED]`:**
  - Todo archivo montado en overlay sobre `/product/priv-app`, `/system_ext/priv-app`, `/product/etc/permissions` o `/product/etc/sysconfig` debe conservar explícitamente el contexto **`u:object_r:system_file:s0`** (`chcon -R u:object_r:system_file:s0 ...`) y permisos `0755` en directorios / `0644` en APKs y XMLs. El script actual [`pixel-edition/magisk-module/post-fs-data.sh`](../../pixel-edition/magisk-module/post-fs-data.sh) (v0.1.0, donde dichos directorios solo contienen `.gitkeep`) aún no ejecuta `chcon`, por lo que deberá añadirse en `customize.sh`/`post-fs-data.sh` al incorporar APKs o XMLs en Fase 4. Si conserva `adb_data_file` (por residir en `/data/adb/modules/...`), `system_server` o `gmscore_app` fallarán con denegaciones AVC en `enforcing`.
  - **No** tocar `/system_ext/etc/selinux/system_ext_file_contexts` (contiene las etiquetas `kernarium_*_exec` y `kernarium_*_socket`), ni `vendor_property_contexts` (`vendor_mesa_prop`), ni `system_ext_property_contexts` (`kernarium_adb_key_prop`, `kernarium_oldapp_prop`, `kernarium_edges_*`).

### 5.4 `SetupWizard`, `Launcher3`, `p0007` (microG) y `kernarium_reclaim_boot_apps.sh` `[VERIFIED]`

1. **`SetupWizard`:**
   - La imagen trae `LineageSetupWizard` en `/system_ext/priv-app/LineageSetupWizard/` (`org.lineageos.setupwizard`), con `11` permisos privilegiados en `/system_ext/etc/permissions/LineageSetupWizard.xml`.
   - `kernel-command-line.txt` fija `androidboot.setupwizard_mode=OPTIONAL` y `init.kernarium.rc` lo refleja en `ro.setupwizard.mode`.
   - `product/etc/build.prop` ya fija `setupwizard.theme=glif_expressive` y `setupwizard.feature.day_night_mode_enabled=true`, y `lineage-component-overrides.xml` ya desactiva `com.google.android.setupwizard/.update.OtaUpdateActivity`.
   - **Recomendación Fase 4 `[PROPOSED]`:** mantener `LineageSetupWizard` en la Etapa 1 hasta validar GSF/GMS/Phonesky estables (evitando bloquear el primer arranque sin red/cuenta).
2. **`Launcher3`:**
   - Ubicado en `/system_ext/priv-app/Launcher3QuickStep/` (`com.android.launcher3`), con permisos repartidos en **3 archivos** (`privapp-permissions-platform.xml`, `com.android.launcher3.xml`, `com.android.launcher3-extra.xml`), en `hiddenapi-package-whitelist.xml` y preinstalado para `SYSTEM` y `FULL`.
   - **Recomendación Fase 4 `[PROPOSED]`:** no reemplazar `Launcher3QuickStep` en la Etapa 1; cualquier futura migración a Pixel Launcher deberá replicar permisos Quickstep/Recents y revisar compatibilidad con los parches `p0010` y `KernariumPinnerOverlay`.
3. **Parche `p0007` — Signature spoofing exclusivo para microG `[VERIFIED]`:**
   - Hallazgo directo en la imagen: las clases/símbolos **`MicrogUtils`**, **`isMicrogSigned`**, **`isMicrogPackageName`**, `com.google.android.gms` y `com.android.vending` están compilados dentro de **`/system/framework/framework.jar`** (`44,754,265` B; hits en `classes3.dex` y `classes5.dex`), **no** en `services.jar` (aunque `services.jar` consuma el método de `framework.jar`).
   - En `android/lineage-24/patches/projects/p0007/series/pm-let-microG-present-Google-s-certificate-on-user-builds.patch`, `MicrogUtils.isMicrogSigned()` elimina únicamente la guarda `isDebuggable()`. Exige coincidencia exacta del nombre de paquete (`com.google.android.gms` o `com.android.vending`) **y** firma exacta con la clave release de **microG** (`REAL_SIGNATURE`).
   - **Consecuencia para Fase 4:** GApps oficiales firmadas por Google **no** utilizan ni necesitan este spoofing; microG oficial sí queda soportado en builds `user` (`ro.debuggable=0`).
4. **`kernarium_reclaim_boot_apps.sh` (`/system_ext/bin/kernarium_reclaim_boot_apps.sh`) `[VERIFIED]`:**
   - Ejecutado como servicio `oneshot` (`user root`, `group shell`) al dispararse `sys.boot_completed=1` (`kernarium_reclaim_boot_apps.rc`), tras esperar **`settle=120` segundos**.
   - Lista exacta `reclaim_list` verificada en la imagen:
     `android.ext.services`, `com.android.federatedcompute.services`, `com.android.ondevicepersonalization.services`, `com.stevesoltys.seedvault`, `org.calyxos.backup.contacts`, `com.android.localtransport`, `com.android.rkpdapp`, `com.android.statementservice`, `com.android.healthconnect.controller`, `com.android.messaging`, `com.android.providers.telephony` (`com.android.phone`), `com.kernarium.icons`.
   - **No incluye** `com.google.android.gms`, `com.google.android.gsf` ni `com.android.vending`. No requiere modificación para Fase 4, y el propio script advierte que `verify-target-files.py` exige esa lista exacta en compilaciones completas.
   - Nota de memoria `[INFERRED]`: con techo de **1536 MiB** RAM (SideStore gratuito sin Extended Virtual Addressing), `zram0` (50%) + `ro.lmk.gpu_reclaim=true` + la liberación a los 120 s de `kernarium_reclaim_boot_apps.sh` ayudarán, pero GMS en segundo plano debe monitorizarse por presión LMK (`dumpsys meminfo`, `lmkd`).

---

## 6. Lista de verificación antes de arrancar la Fase 4 `[PROPOSED]`

1. Obtener del usuario paquetes GApps (`arm64-v8a`, API 37 / Android 17, páginas 4 KiB) o microG auténticos y verificar hashes.
2. Inspeccionar permisos solicitados por cada APK y generar `/product/etc/permissions/privapp-permissions-google-product.xml` exacto antes del primer arranque (`ro.control_privapp_permissions=enforce`).
3. Generar `/product/etc/sysconfig/google.xml` sin reemplazar `lineage-component-overrides.xml`.
4. Verificar contexto SELinux `u:object_r:system_file:s0` y permisos `0755`/`0644` en todo el árbol del módulo Magisk antes de reiniciar bajo `androidboot.selinux=enforcing`.
5. Aplicar únicamente propiedades descriptivas seguras (`ro.product.manufacturer`, `ro.product.brand`, `ro.product.model`) en el módulo; dejar intactas las propiedades de `vendor`, `odm`, gráficos Mesa/Venus, `v4l2_codec2`, audio, `zygote64_32`, `lmkd` y `ro.build.fingerprint`.
6. Vigilar logs `logcat -b crash`, `logcat -s AndroidRuntime`, denegaciones `avc: denied` y presión de memoria LMK (especialmente `gmscore_app` y `priv_app`).
