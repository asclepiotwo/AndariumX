# Registro de solicitudes de recursos — AndariumX

> **Nota:** El inventario detallado se mantiene en [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md). **No se descarga ni integra ningún paquete GApps sin autorización del propietario.**

## 1. Recursos y hitos resueltos (Fases 0–2)

- **Entorno real (`REQ-RES-02`):** **Resuelto** — Windows, iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`), SideStore con Apple ID gratuita, activador JIT externo **BariStore** (58 FPS verificados, **4 GiB RAM** reales confirmados).
- **GitHub Actions (`REQ-RES-03`):** **Resuelto** — Repositorio público `asclepiotwo/AndariumX`, runner `xcode-27`, `develop` como rama predeterminada.
- **`Andarium-1.3-20.ipa` (`REQ-RES-01`):** **Resuelto y verificado** — Tamaño `1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`, consumido automáticamente en CI y auditado localmente en solo lectura en Track 5.
- **`Magisk-v31.1.apk` e `init_boot-magisk.img`:** **Cubierto por el IPA oficial** (`root/` verificado en Fase 2 sobre Termux).

## 2. Solicitud exacta de recursos reales para la Fase 4 (GApps básicas)

Antes de iniciar la Fase 4, el propietario deberá elegir y aportar **uno** de los siguientes paquetes reales compatibles con **Android 17 (API 37, `CP2A.260605.016`), `arm64-v8a`, páginas de 4 KiB**. Gracias a los **4 GiB de RAM confirmados**, el sistema dispone de holgura suficiente para ejecutar GSF + Play Services + Play Store bajo `SELinux enforcing`.

| Prioridad | Nombre exacto / patrón | Versión y arquitectura | Formato | Fuente fiable recomendada | Contenido / motivo | Obligatoriedad |
| --- | --- | --- | --- | --- | --- | --- |
| **Opción principal recomendada** | `MindTheGapps-17.0.0-arm64-<fecha>.zip` | Android `17` (API 37), `arm64-v8a`, páginas 4 KiB | `.zip` | [`github.com/MindTheGapps/17.0.0-arm64`](https://github.com/MindTheGapps/17.0.0-arm64) (referencia oficial en [`wiki.lineageos.org/gapps`](https://wiki.lineageos.org/gapps)) | Conjunto mínimo alineado con LineageOS 24 (GSF, GMS, Play Store y `privapp-permissions`). Requiere revisión previa por `andariumx_dev.py inspect-gapps` para verificar que no incluye `SetupWizard` invasivo ni reemplazos peligrosos. | **Obligatorio (elegir 1 opción)** |
| **Alternativa modular recomendada** | `NikGapps-core-arm64-17-<fecha>-signed.zip` *(o variante `basic`)* | Android `17` (API 37), `arm64-v8a`, páginas 4 KiB | `.zip` | [`sourceforge.net/projects/nikgapps/files/Releases/Android-17/`](https://sourceforge.net/projects/nikgapps/files/Releases/Android-17/) | Variante `Core` ultra-limpia: únicamente GSF, GMS, Play Store, `privapp-permissions` y `sysconfig` sin sustituir `SetupWizard` ni `Launcher3`. Ideal para Fase 4 vía módulo Magisk reversible. | **Alternativa recomendada** |
| **Alternativa ligera opcional** | `LiteGapps` Android `17` `arm64` *(solo si existe release oficial verificada)* | Android `17` (API 37), `arm64-v8a` | `.zip` | Canal oficial del proyecto LiteGapps | Huella mínima en almacenamiento/RAM; usar únicamente si la compilación oficial para API 37 está verificada y supera `inspect-gapps`. | **Opcional** |

### Requisitos obligatorios de compatibilidad antes de instalar (Fase 4)
1. **No se instalará ningún `.zip` a ciegas:** primero deberá ejecutarse `python -B tools/pixel-dev/andariumx_dev.py inspect-gapps <ruta-al-zip>` en Windows y confirmar dictamen sin `BLOCKER`.
2. **Permisos privilegiados (`ro.control_privapp_permissions=enforce`):** todo APK en `*/priv-app/` debe aportar su `privapp-permissions-*.xml` correspondiente o `system_server` fallará al arrancar.
3. **`SELinux enforcing`:** no se desactivará SELinux; el módulo de Fase 4 usará montaje Magisk systemless sobre `/product` o `/system_ext` siguiendo [`GAPPS_INTEGRATION_BLUEPRINT.md`](GAPPS_INTEGRATION_BLUEPRINT.md).
4. **Licencias / privacidad:** nunca subir el `.zip` de GApps al repositorio público ni a GitHub Actions.
5. **Apps Pixel adicionales (Fase 5, opcional):** una vez operativa Play Store, las apps auténticas de Google (Gboard, Fotos, Maps, Chrome, YouTube, etc.) podrán descargarse directamente desde Play Store o aportarse como APKs `arm64-v8a` verificables.
