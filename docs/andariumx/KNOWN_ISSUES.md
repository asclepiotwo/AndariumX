# Problemas conocidos, limitaciones e incertidumbres — AndariumX

## 1. Limitaciones técnicas verificadas de la base actual

1. **Un único sistema empaquetado por app:** Andarium 1.3 asume un solo sistema Android en `.build/andarium-system` / `guest/system.img`. Soportar `Andarium OS`, `Pixel Edition` y futuros sistemas requiere ampliar `AndariumCore`, `LiveRuntime` y los scripts de staging.
2. **Particiones EROFS de solo lectura y tamaño fijo (`ubd0r`):** `system`, `system_ext`, `product`, `vendor` y `odm` usan EROFS comprimido con Zstd dentro de un `system.img` de solo lectura. No se pueden modificar directamente desde Android en caliente sin overlays de Magisk (systemless) o reconstrucción de `system.img` en Linux/CI.
3. **Acoplamiento del blob AOT (`UmlArm64Aot.framework`):** El framework AOT verifica el `release_id`, `manifest SHA-256` y cada página de código ejecutable por SHA-256. Cualquier modificación a `system.img` en `Pixel Edition` invalidará el AOT de `Andarium 1.3` salvo que se desactive AOT para `Pixel Edition` (`android_aot_disabled`) o se regenere su propio artefacto AOT.
4. **Comportamiento de RAM y JIT bajo sideloading gratuito (actualizado en cierre Fase 2):** En iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore cuenta gratuita) se confirmaron **4 GiB reales** de RAM y JIT a **58 FPS** mediante el activador externo **BariStore** (evitando la multitarea de LiveContainer y sus solapamientos de barras de estado / pérdida de estadísticas de RAM). Otros modelos/configuraciones de firma aún podrían verse limitados a `1536 MiB` sin Extended Virtual Addressing.
5. **Un solo invitado por proceso:** Cambiar de sistema o de perfil requiere cerrar y reabrir AndariumX (`AndariumProcess`), no es un cambio en caliente sin reinicio de proceso.
6. **Hardware ausente en Android 17 de Andarium:** No hay telefonía móvil real, NFC, UWB, Trusty, hardware biométrico ni Play Integrity respaldado por hardware. Ver auditoría detallada en [`VIRTUAL_HARDWARE_BLUEPRINT.md`](VIRTUAL_HARDWARE_BLUEPRINT.md).

## 2. Bugs físicos de Fase 3 corregidos en Fase 4

1. **Solapamiento del cartel flotante `ADB LAN` con estadísticas (`SessionView.swift`):** **Corregido (`59c1278b4`)**. Se eliminó la cápsula flotante en la vista principal y el estado `ADB LAN` (IP:puerto y candado RSA) permanece únicamente en el panel de Ajustes (`Settings.swift`).
2. **`ADB LAN` colgado en `device offline` tras reinicio en caliente (`AdbNetworkBridge`):** **Corregido (`59c1278b4` + `8a5cd5015`)**. `LiveRuntime` desconecta peers al iniciar apagado/reinicio (`androidGoingDown`/`zygoteStarted`) y `Model.guestBootCompleted()` reinicia el bridge (`restartIfRunning()`) o lo reactiva tras un reinicio in-place manteniendo RSA obligatorio; además `andariumx_dev.py` distingue `device offline` de `unauthorized` y ejecuta reintentos acotados `adb disconnect` + `adb connect`.
3. **Fallo de separador `\` vs `/` en `tests/tooling/andarium/test_localization.py` en Windows:** **Corregido (`59c1278b4`)**. `localization.py` normaliza rutas con `.as_posix()` (`215/215` tests ejecutados en Windows: `OK`, `15 skipped`, `0` fallos).
4. **GMS empaquetado como APEX EROFS en `MindTheGapps-17.0.0-arm64`:** **Resuelto (`8a5cd5015`)**. `build-gapps-module` desempaqueta `com.google.android.gmssystem.prodvic.apex` (`apex_payload.img`, EROFS) mediante `fsck.erofs` (nativo o WSL2) y coloca `PrebuiltGmsCore.apk` + `privapp_allowlist_com.google.android.gmssystem.xml` + `preinstalled_packages_com.google.android.gmssystem.xml` como overlay Magisk systemless en `/system/product/...` sin tocar `system.img`.

## 3. Incertidumbres abiertas (pendientes de probar en iPhone / Fases 4–6)

- **Compatibilidad real de Google Play Services / Play Store en Android 17 (`CP2A.260605.016`):** Dependerá de `privapp-permissions`, `SELinux enforcing`, firma/comprobaciones de cuenta Google y comportamiento real de `SetupWizard`. Ver mapa en [`GAPPS_INTEGRATION_BLUEPRINT.md`](GAPPS_INTEGRATION_BLUEPRINT.md).
- **Compatibilidad de Pixel Launcher y apps Pixel exclusivas:** Algunas apps recientes de Google (como Gemini, Pixel Camera o servicios de personalización) pueden exigir propiedades concretas, dependencias de Google Tensor o permisos privilegiados que se probarán progresivamente en Fase 5.
- **Compatibilidad de `erofs-utils` y rebuild completo de `system.img`:** Cuando `Pixel Edition` pase de Capa 1 (Magisk systemless) a imagen derivada en `Library/Systems/`, habrá que automatizar la reconstrucción EROFS Zstd y verificar el fallback limpio de AOT (`SystemAOTPolicy.disabledForDerivedImage`).
