# Auditoría del sistema Android original (`ANDROID_SYSTEM_AUDIT.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Identidad, versión y procedencia

- **`[VERIFIED]` Base del sistema:** LineageOS `24.0` (`https://github.com/LineageOS/android.git`, commit de manifiesto `4843590fdd7a4eff6b0e97f68643cffce352b3dd`) sobre AOSP tag **`android-17.0.0_r1`**, **Android 17** (`sdk: 37`, `vendor_api_level: 202604` verificado en `release-manifest.json` dentro de `Andarium-1.3-20.ipa` y [`android/lineage-24/metadata/lineage.env`](../../android/lineage-24/metadata/lineage.env)).
- **`[VERIFIED]` Producto y variante:** `lineage_andarium` (`LINEAGE24_RELEASE_CONFIG='cp2a'`, variante publicada `user`, `build_id: CP2A.260605.016`, `build_number: 72`, `security_patch: 2026-11-01`, fingerprint `Andarium/lineage_andarium/andarium:17/CP2A.260605.016/72:user/release-keys`). Hereda de `device/google/cuttlefish/vsoc_arm64_pgagnostic/phone/aosp_cf.mk` y `vendor/lineage/config/common_full_tablet_wifionly.mk` ([`lineage_andarium.mk`](../../android/lineage-24/overlay/lineage_andarium.mk)).
- **`[VERIFIED]` Arquitectura y ABI:** Sistema principal `arm64-v8a` (compilado para ARMv8.2-A con atomics LSE y DotProd, sin PAC/BTI/MTE/SVE/FP16 en `BoardConfig.mk`) con soporte multilib 32 bits (`armeabi-v7a`, `armeabi`) mediante `zygote64_32` arrancado bajo demanda (`p0007`, `p0036`, `p0037`).

## 2. Kernel y arranque

- **`[VERIFIED]` Versión del kernel:** Linux **`6.18.67-gc7cdb70f3102`** (`android-6.18`, páginas **4 KiB**, ABI puente versión `30`, fingerprint `0xaa85df28ff16d6b5` en [`accepted-android-4k.env`](../../kernel/mainline-6.18/artifacts/accepted-android-4k.env)). El binario ELF se embebe en `KRuntime_Android_6_18_4K.framework`, no dentro de la imagen de disco.
- **`[VERIFIED]` Línea de comandos de arranque ([`kernel-command-line.txt`](../../android/lineage-24/support/boot/kernel-command-line.txt)):**
  - Hardware/almacenamiento: `androidboot.hardware=cutf_cvm androidboot.fstab_suffix=uml androidboot.boot_devices=uml-blkdev.0,uml-blkdev.1`
  - Seguridad: `androidboot.selinux=enforcing androidboot.verifiedbootstate=orange androidboot.vbmeta.device_state=unlocked androidboot.flash.locked=0`
  - Gráficos: `androidboot.hardware.gralloc=minigbm androidboot.hardware.hwcomposer=drm_hwcomposer androidboot.hardware.egl=kernarium androidboot.hardware.vulkan=virtio androidboot.opengles.version=196610 androidboot.hardware.guest_hwui_renderer=skiagl`

## 3. Formato de imágenes, particiones y sistema de archivos

Según [`android/lineage-24/support/image/disk-policy.json`](../../android/lineage-24/support/image/disk-policy.json) y [`lineage_andarium.mk`](../../android/lineage-24/overlay/lineage_andarium.mk):

- **`[VERIFIED]` Contrato estático de 2 discos (sin `super`, sin particiones dinámicas, sin A/B ni AVB):**
  1. **Disco del sistema (`guest/system.img`, solo lectura, `ubd0r`):** tabla GPT alineada a 4096 B con:
     - Particiones de arranque (ramdisks boot-image-v4 sin kernel): `init_boot` (`init_boot.img`), `recovery` (`recovery.img`).
     - 5 particiones de sistema de solo lectura en formato **EROFS** comprimido con **`zstd,15`** (`pcluster=16384`): `system`, `system_ext`, `product`, `vendor`, `odm` (y payloads APEX también EROFS Zstd).
  2. **Disco de datos (`data.img`, lectura/escritura, `ubd1`):** GPT disperso creado por el host (capacidad 4–128 GiB, defecto 8 GiB) con `misc` (1 MiB), `metadata` (16 MiB), hueco reservado y `userdata` (**ext4** sin cifrar en el invitado).

## 4. SELinux, HALs, VINTF, propiedades y persistencia

- **`[VERIFIED]` SELinux:** Activo en modo **`enforcing`** (`androidboot.selinux=enforcing`). Los dominios propios están aislados en `overlay/` (`kernarium_edges`, `kernarium_sms`, `kernarium_adb_key_prop`, `kernarium_oldapp_prop`) y verificados por `verify-target-files.py`.
- **`[VERIFIED]` HALs propios y VINTF (`android/lineage-24/overlay/`):**
  - `sensors/` (multi-HAL AIDL acelerómetro/giroscopio/brújula opcional, `vsock 5556`)
  - `vibrator/` (`IVibrator` v4 AIDL, `SKU=haptics`, `vsock 5557`)
  - `gnss/` (`IGnss/default` v7 sobre `/dev/gnss0`)
  - `thermal/` (`IThermal/default` sensor `SKIN`, `vsock 5559`)
  - `bluetooth/` (`IBluetoothHci/default` GATT LE, `vsock 5561`, flag `androidboot.kernarium.bluetooth=1`)
  - `camera/` (`hardware/google/camera` emulado + `/dev/video10+`, layouts por SKU en `camera_layouts.py`)
  - `gamepad/` (`kernarium_gamepad` -> `/dev/uhid`, `vsock 5558`)
  - `sms/`, `clipboard/`, `speech/`, `edges/`, `oldapp/`, `app_shortcuts/`, `app_icons/`, `media_bridge/`
- **`[VERIFIED]` Signature spoofing:** `p0007` habilita signature spoofing restringido en `user` **únicamente** para `com.google.android.gms` y `com.android.vending` firmados con la clave pública de microG; no expone API genérica ([`android/lineage-24/README.md`](../../android/lineage-24/README.md#android-product)).
- **`[VERIFIED]` Persistencia:** Toda escritura del usuario reside en `data.img` (`userdata` ext4) + `identity.json*` + `instance.json` en `Library/Guest/` o `Library/Guests/<uuid>/`. Instantáneas mediante clones APFS de `data.img` + `instance.json`.

## 5. Parches específicos para Andarium (`patches/projects.tsv`)

`[VERIFIED]` El sistema aplica **35 series de parches (`p0001`–`p0037`, sin `p0004` ni `p0015`)** sobre AOSP/LineageOS:
- Núcleo de arranque/build/storage: `p0001` (`cuttlefish`), `p0002` (`build/make`), `p0013` (`zstd`), `p0016` (`recovery`), `p0023` (`erofs-utils`), `p0027` (`lmkd` presión GPU).
- Frameworks/UI/Ajustes: `p0007` (`frameworks/base`: zygote64_32 bajo demanda, signature spoofing microG, recortes/edges, clipboard, oldapp, StorageManager), `p0009` (`Settings`: oculta telefonía/biometría/USB/NFC/OTA), `p0010` (`Launcher3`), `p0022` (`frameworks/native`), `p0025` (`LineageParts`), `p0026` (`SetupWizard` de 4 pasos), `p0024` (`SecureElement`).
- Gráficos/Multimedia/Cámara: `p0005` (`hardware/interfaces` audio), `p0014` (`minigbm`), `p0017` (`drm_hwcomposer`), `p0018` (`v4l2_codec2`), `p0019` (`MediaProvider`), `p0028` (`frameworks/av`), `p0030` (`hardware/google/camera`), `p0031` (`Aperture`).
- Red/ADB/Seguridad/Runtime: `p0003` (`Connectivity`), `p0006` (`libmeminfo`), `p0008` (`Virtualization`), `p0011` (`adb`: propiedades `ro.boot.kernarium.adb_*` y bloqueo `adb root` en `user`), `p0012` (`DownloadProvider`), `p0020`–`p0021` (`sepolicy`), `p0029` (`NetworkStack`), `p0032` (`netd`), `p0033` (`opt/net/wifi`), `p0034` (`TelephonyProvider`), `p0035` (`scudo`), `p0036` (`bionic`: syscall `getdents` ARM 141), `p0037` (`system/core`).

## 6. Generación, empaquetado, carga y qué falta en Git

- **`[VERIFIED]` Cómo se genera y carga:** En Linux x86_64 se compila AOSP/LineageOS (`android/lineage-24/build/`), se ensambla `system.img` con `tools/ubd-disk.py assemble` y se publica un release en `.build/android/releases/`. `Andarium/scripts/stage-system-image.py` copia y valida ese release hacia `.build/andarium-system`, Xcode lo incluye como recurso del bundle `Andarium.app/andarium-system/` y `AppEntry.swift:226` lo lee en runtime.
- **`[VERIFIED]` Artefactos ausentes del repositorio Git:**
  1. Imagen Android aceptada (`20261214-los24-r39`: `guest/system.img`, `partition-layout.json`, `release-manifest.json`, `root/init_boot-magisk.img`).
  2. Binario ELF del kernel Android aceptado (`20261213-k61867r2-android-arm64`).
  3. Blob AOT compilado (`UmlArm64Aot.framework` / `blob.bin` v5).
  4. `Magisk-v31.1.apk` oficial.
  5. Dependencias binarias/prefijos compilados (`.build/dependencies/`, `KosmicKrisp`, `MesaEGL`, `MesaGallium`).
  *(Nota: inspeccionado directamente `Andarium-1.3-20.ipa` (`1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`): contiene `Payload/Andarium.app/andarium-system/` completo con `guest/system.img` de `1,099,382,784` B, `root/init_boot-magisk.img` de `3,874,816` B y `root/Magisk-v31.1.apk` de `10,679,283` B, además de los 5 frameworks precompilados).*
