# Auditoría de acceso de desarrollo: Root y ADB (`DEVELOPMENT_ACCESS.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Sistema de Root actual en Andarium 1.3

- **`[VERIFIED]` Mecanismo de arranque (`android/lineage-24/README.md`, `LiveRuntime.swift`, `Model+Root.swift`):**
  - Los releases con soporte de root llevan `root/init_boot-magisk.img` (ramdisk parcheado desde `init_boot.img` con `tools/magisk-boot.py`) y la APK oficial `Magisk-v31.1.apk` verificada por SHA-256 (`metadata/magisk.env`).
  - Cuando el usuario activa el interruptor **Root** en Home/Ajustes de un perfil, Andarium arranca usando `root/init_boot-magisk.img` en lugar del `init_boot` estándar, instala `Magisk-v31.1.apk` en el primer arranque root (`RootAppStep`) y guarda la elección por perfil (`Guest.root`).
  - **Recuperación automática (`RootFallbackRule`):** si un arranque con root falla o es detenido antes de completarse el boot, el siguiente inicio vuelve al ramdisk no-root o ofrece arranque en **`safe_mode`** (`androidboot.kernarium.safe_mode=1` → `ro.sys.safemode`, desactiva módulos Magisk y Zygisk).
- **`[INFERRED]` Adaptación para Pixel Edition:**
  - En `Pixel Edition` (Estrategia D), `init_boot-magisk.img` es fundamental para inyectar módulos systemless (propiedades Pixel, GApps Etapa 1, `privapp-permissions`) sin recompilar `system.img` ni el IPA.
  - Puede activarse selectivamente en perfiles de desarrollo (*Pixel de desarrollo*) y dejarse desactivado u opcional en perfiles personales (*Pixel personal*).

## 2. Sistema ADB y exposición a red local

- **`[VERIFIED]` Transporte base (`adbd` sobre `vsock 5555`):**
  - El host iOS mantiene un par RSA-2048 único por perfil en Keychain (`AdbKeyStore.swift`), cuya clave pública viaja en el arranque (`ro.boot.kernarium.adb_key`) para que `adbd` autorice automáticamente a la app iOS (`p0011`).
  - En builds `user` (`ro.adb.secure=1`), `ro.boot.kernarium.adb_tcp=0` desactiva TCP 5555 directo en Release por seguridad, dejando el canal en `vsock 5555` (salvo en Debug/puente).
- **`[VERIFIED]` ADB sobre red en Andarium (`AdbNetworkBridge` en `AndariumCore/Adb/NetworkBridge.swift`):**
  - Andarium incluye un puente TCP IPv4 (`0.0.0.0:5555` / `127.0.0.1:5555`, hasta 8 clientes simultáneos) que reenvía bytes entre la red local del iPhone y nuevos streams `vsock 5555` hacia `adbd`.
  - **Seguridad garantizada:** `AdbNetworkBridge` es transparente; **el propio `adbd` de Android ejecuta la autenticación criptográfica RSA** (`ADB_AUTH`), mostrando el diálogo de autorización de huella RSA en la pantalla de Android para cualquier ordenador nuevo en la red local.
  - Por defecto en Andarium está **apagado en cada lanzamiento** (no persistente) y solo funciona con la app en primer plano y "Depuración USB" activa en Android.

## 3. Capacidades operativas desde Windows sin recompilar IPA

| Operación desde Windows | Cómo se logra en Andarium / Pixel Edition | Observaciones |
| --- | --- | --- |
| **Consultar registros de arranque** | Pantalla de inicio lento / Bug report (`SessionRecord`, `ConsoleReport`, `start.txt`, `BootRecordBinding`) + `adb shell dmesg` (con root). | `[VERIFIED]` Los fallos previos a `adbd` quedan registrados en los informes de sesión de la app iOS. |
| **Obtener `logcat`** | `adb logcat -b all` vía `AdbNetworkBridge` en red Wi-Fi local. | `[VERIFIED]` Disponible en cuanto arranca `adbd` en init. |
| **Shell interactiva y root** | `adb shell` (`su` si Magisk está activo y autorizado en la UI de Magisk). | `[VERIFIED]` Permite depurar SELinux (`avc: denied`), servicios y propiedades. |
| **Instalar APKs / splits** | `adb install` / `adb install-multiple` o importador nativo de la app. | `[VERIFIED]` |
| **Modificar configuraciones y archivos** | `adb push` / `adb pull`, `adb shell settings put`, `magisk` modules en `/data/adb/modules/`. | `[VERIFIED]` Cambios persistentes en `data.img` sin tocar el IPA. |
| **Reiniciar Android sin reinstalar IPA** | `adb reboot` o apagado limpio (`poweroff`) -> vuelve a Home dentro del proceso iOS (`uml_emulator_release_guest`). | `[VERIFIED]` Un `reboot` en Android reinicia in-process bajo `KernariumRestartLoop`. |
| **Recuperar sistema que no arranca** | Arranque con `safe_mode` (`androidboot.kernarium.safe_mode=1` desactiva módulos Magisk), modo Recovery (`misc` `boot-recovery`), o restaurar Snapshot APFS del perfil. | `[VERIFIED]` Reduce drásticamente el riesgo de inutilizar un perfil. |

## 4. Implementación de perfiles de desarrollo y CLI Windows (Fase 3) `[VERIFIED]`

- **Perfil de desarrollo en la app iOS:** al crear un perfil de `Pixel Edition` en [`ProfileNameSheet.swift`](../../Andarium/Andarium/Shared/ProfileNameSheet.swift), el usuario puede marcar **Perfil de desarrollo** (`DevelopmentAccessPolicy.pixelDevelopment`), que:
  1. Asiste la activación inicial de Magisk root en `NewGuestSheet` (si el release dispone de `root/`).
  2. Auto-activa `AdbNetworkBridge` una vez por sesión cuando Android reporta Depuración USB habilitada (`Model.swift`), manteniendo obligatoriamente `requireADBAuthentication == true` y restricción estricta a la red local.
  3. Muestra el indicador visual `ADB LAN` (IP:puerto y candado RSA) exclusivamente dentro del panel de Ajustes ([`Settings.swift`](../../Andarium/Andarium/Shared/Settings.swift)), evitando solapar las estadísticas en [`SessionView.swift`](../../Andarium/Andarium/Live/SessionView.swift).
- **Suite CLI Windows (`tools/pixel-dev/andariumx_dev.py`):** Python 3 estándar (sin dependencias externas), compatible con PowerShell y WSL2:
  - `build-module`: valida con `pixel-edition/validate_pixel_edition.py` y genera `dist/andariumx-pixel-edition-v0.1.0.zip` determinista + `.sha256`.
  - `build-gapps-module <archivo.zip> [--profile basic]`: audita primero con `inspect-gapps`, extrae únicamente Etapa 1 (`com.google.android.gsf`, `com.google.android.gms` —incluyendo desempaquetado de `com.google.android.gmssystem*.apex` EROFS vía `fsck.erofs`/WSL2—, `com.android.vending`, XMLs `privapp-permissions`/`sysconfig`/`default-permissions`), valida permisos privilegiados AXML+XML y genera `dist/andariumx-pixel-gapps-v0.1.0.zip` + `.sha256` con guardia anti-bootloop independiente (`gapps_boot_attempts`).
  - `deploy --target IP:5555 [--module pixel|gapps] [--zip <ruta>]`: valida IP local/loopback, distingue `device offline` (reintentos `disconnect` + `connect`) de `unauthorized` (prompt RSA obligatorio), verifica `su -c id` (`uid=0`), instala vía Magisk, verifica el módulo correspondiente y ofrece reinicio limpio (`svc power reboot`).
  - `doctor --target IP:5555`: ejecuta `andariumx-diag` (con fallback), valida salud/HALs/4 GiB/SELinux, imprime explícitamente `ro.product.model`, `ro.andariumx.edition`, `ro.andariumx.version`, `boot_attempts` y la sección `gapps_status` (incl. `avc: denied` anonimizados) y guarda informe `.json` + `.md` **anonimizado**.
  - `rollback --target IP:5555 --module pixel|gapps (--disable | --remove)`: desactiva o desinstala de forma independiente el módulo indicado en un solo comando.
  - `logcat --target IP:5555`: captura y anonimiza logs filtrados con marca de tiempo.
  - `inspect-gapps <archivo.zip> [--strict]`: pre-validación offline (`COMPATIBLE` / `WARNING` / `BLOCKER`) para paquetes GApps (`--strict` escala `SetupWizard` a `BLOCKER`).
