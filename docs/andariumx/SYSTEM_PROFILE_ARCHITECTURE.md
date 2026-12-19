# Arquitectura multisistema y multiperfil (`SYSTEM_PROFILE_ARCHITECTURE.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Modelo conceptual de tres niveles

```text
AndariumX (com.andariumx.app)
├── Andarium Original (andarium-original)  [Disponible (.available), imagen base inalterada]
│   ├── Perfil principal
│   └── Perfil de pruebas
├── Pixel Edition (pixel-edition)          [Pendiente (.pending) en Fase 2]
│   ├── Pixel personal
│   └── Pixel de desarrollo
└── Sistemas personalizados (custom-system)[Pendiente (.pending) en Fase 2; arquitectura preparada]
    └── Disponible en el futuro
```

- **`[VERIFIED]` Restricción del motor:** Por diseño de Kernarium (`docs/architecture.md`), solo **un sistema y un perfil** pueden ejecutarse en un momento dado dentro del proceso iOS. Cambiar de sistema o de perfil requiere guardar la selección y reiniciar la sesión de AndariumX.

## 2. Separación estricta de capas y almacenamiento

| Artefacto / Dato | Ámbito | Ubicación propuesta en iOS | Comportamiento y aislamiento |
| --- | --- | --- | --- |
| **Imágenes base de sistema** (`system.img`, `partition-layout.json`, `release-manifest.json`, `kernel-command-line.txt`, `root/`) | **Por Sistema** (compartida entre sus perfiles, solo lectura) | Bundle (`Bundle.main/Systems/<system-id>/` o `andarium-system` para `andarium-os`) + futuro `Library/Systems/<system-id>/` para imágenes actualizables/importadas. | `[PROPOSED]` Varios perfiles de un mismo sistema reutilizan **una sola** copia de `system.img` (~1.2+ GB) en modo solo lectura (`ubd0r`), evitando duplicar gigabytes por perfil. |
| **Datos de usuario y apps instaladas** (`data.img` ext4) | **Por Perfil** | `Library/Guest/` (legado/principal opcional) o `Library/Guests/<vm-uuid>/data.img`. | `[VERIFIED]`/`[PROPOSED]` Cada perfil tiene su propio `data.img` disperso. Cambiar de perfil o borrar uno no toca los demás. |
| **Instantáneas y almacenamiento diferencial** | **Por Perfil** | `Library/Guests/<vm-uuid>/Snapshots/<snap-uuid>/` | `[VERIFIED]` Clones APFS (Copy-on-Write) de `data.img` + `instance.json`: coste inicial mínimo hasta que divergen los bloques escritos. Para `Pixel Edition` Capa 1, las modificaciones de sistema vía Magisk residen dentro de `data.img` (`/data/adb/modules/`), permitiendo también snapshots instantáneos de configuraciones de Pixel sin clonar `system.img`. |
| **Identidad virtual y de instalación** | **Por Perfil** | `identity.json`, `identity.json.bluetooth`, `instance.json` (añadiendo `systemID`, `systemKind`) | `[VERIFIED]`/`[PROPOSED]` `instance.json` ya bloquea mezclar una `data.img` con otra `release_id` incompatible (`InstanceRules.decide`). Vincular explícitamente `systemID` impide arrancar un perfil de `Pixel Edition` contra `Andarium Original` o viceversa. |
| **Configuración de root** | **Por Perfil** | `Guest.root` + `boot` ramdisk (`init_boot-magisk.img` del sistema si existe) | `[VERIFIED]` Un perfil personal de Pixel o de Andarium puede mantener root desactivado mientras un perfil de desarrollo lo activa. |
| **Identidad hardware / overrides de ejecución** | **Por Perfil** | `Guest` settings (`RAM`, `vCPUs`, `use_jit`, `resolution`, `120Hz`, `haptics`, `camera`, `location`, `adb_network_dev_mode`) | `[VERIFIED]`/`[PROPOSED]` Cada perfil guarda sus recursos; la UI respeta siempre los límites reales del iPhone (`guest_memory_budget.hpp`). |
| **Claves ADB y registros** | **Por Perfil** | Keychain (`com.andariumx.app.adb-key.<vm-uuid>`), `Application Support/` o carpeta del perfil (`session`, `start.txt`, `andarium/*.txt`) | `[VERIFIED]`/`[PROPOSED]` Cada perfil tiene su propia clave RSA-2048 ADB y sus registros de arranque/sesión sin contaminar a otros perfiles. |

## 3. Implementación verificada en Fase 2C (`AndariumCore` + `AppEntry.swift`) `[VERIFIED]`

1. **[`Andarium/AndariumCore/Sources/AndariumCore/Systems.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/Systems.swift) (`11d531a59`):**
   - `SystemID` (`andarium-original`, `pixel-edition`, `custom-system` y validación estricta `^[a-z0-9][a-z0-9-]{0,63}$` contra path traversal/mayúsculas).
   - `SystemKind`, `SystemStatus` (`.available`, `.pending`, `.unavailable`), `SystemImageSource` (`.bundled` / `.imported`), `SystemCapabilities`, `SystemUpdateChannel` / `SystemUpdateRecord` (base para actualizaciones sin reinstalar el IPA) y `SystemDescriptor`.
   - `DevelopmentAccessPolicy` (con `requireADBAuthentication == true` inmutable incluso al decodificar JSON alterado, presets `.standard` y `.pixelDevelopment`).
   - `SystemCatalog` y `validateBoot(profileSystem:targetSystem:)`: en Fase 2 solo `andarium-original` es `.available` cuando existe `andarium-system`; `pixel-edition` y `custom-system` figuran `.pending` y rechazan el arranque con `SystemIsolationError` (`systemMismatch`, `systemNotBootable`, `missingSystemDirectory`).
2. **[`VirtualMachines.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/VirtualMachines.swift) y [`AppEntry.swift`](../../Andarium/Andarium/Live/AppEntry.swift):**
   - `VirtualMachine` y `VirtualMachineRecord` incorporan `systemID`; registros legados sin `systemID` migran sin pérdida de datos a `.andariumOriginal`.
   - `AppEntry.makeModel` valida el directorio del sistema a través de `SystemCatalog.validateBoot(profileSystem: profileSystemID, targetSystem: profileSystemID)` antes de montar discos o arrancar `LiveRuntime`.
   - **Aislamiento ante fallos:** un error en un futuro perfil o módulo de `Pixel Edition` nunca afecta a `Andarium Original` ni a su `data.img`.
   - Cubierto por pruebas unitarias en [`SystemsTests.swift`](../../Andarium/AndariumCore/Tests/AndariumCoreTests/SystemsTests.swift) (`AndariumCore`: `4617/4617` en verde).
