# Sistemas operativos y perfiles — AndariumX

## 1. Infraestructura actual verificada en Andarium 1.3

Según [`AndariumCore/Sources/AndariumCore/VirtualMachines.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/VirtualMachines.swift) y [`Andarium/README.md`](../../Andarium/README.md#model-and-storage):

- **Perfil ordinario (legacy):** almacena su disco y metadatos en `Library/Guest/` y marcadores de ejecución en `Application Support/`.
- **Perfiles adicionales:** cada uno tiene un `VirtualMachineID` (UUID v4 en minúsculas) y su carpeta `Library/Guests/<id>/` con nombre de usuario de hasta 24 caracteres.
- **Aislamiento ya existente por perfil:**
  - `data.img` propio (apps, cuentas, archivos de `/data`, ajustes de Android).
  - `instance.json` e `identity.json` / `identity.json.bluetooth` (identidad de instalación única, serial y MAC).
  - `Snapshots/` propios mediante clones APFS de `data.img` + `instance.json`.
  - Clave ADB RSA-2048 propia en Keychain (`AdbKeyStore` con tag derivado del identificador/instancia).
  - Iconos de pantalla de inicio (`Add to Home Screen`), entradas de Spotlight, acciones de Atajos y estado de SMS aislados por perfil.
  - Marcadores de sesión/arranque aislados por perfil.
- **Restricción del motor:** solo un guest puede ejecutarse por proceso iOS (`AndariumProcess`). Cambiar de perfil guarda la elección para el siguiente arranque y solicita cerrar y reabrir la app.

## 2. Categorías de sistemas en AndariumX

AndariumX amplía el modelo reutilizando la infraestructura de `VirtualMachines` e introduciendo el concepto de **Sistema operativo (`SystemImage` / `SystemDescriptor`)** al que pertenece cada perfil:

### A. Andarium OS
- Sistema original de Andarium (LineageOS 24 / Android 17).
- Conserva su imagen original, su firma, su soporte de Magisk y todas sus características sin modificaciones de Pixel Edition.
- Sirve como referencia de comparación, diagnóstico y recuperación.

### B. Pixel Edition
- Sistema personalizado enfocado en la experiencia Google Pixel 10 Pro.
- Base inicial: sistema de Andarium modificado de forma incremental y reproducible.
- Tendrá perfiles independientes (ej. *Perfil personal*, *Perfil de desarrollo*).
- Los perfiles de desarrollo podrán activar depuración Android/ADB desde los primeros arranques y ofrecer ADB por red previa autorización explícita.

### C. Sistemas personalizados (Arquitectura preparada, implementación diferida)
- Permitirá en el futuro importar imágenes Android compatibles proporcionadas por el usuario (almacenadas bajo `Library/Systems/<system-id>/`).
- **No se implementará en las primeras fases**, pero el modelo de datos de perfiles y el selector de arranque no deben asumir un único sistema fijo empaquetado.

## 3. Modelo de aislamiento propuesto

```text
AndariumX (com.andariumx.app)
├── Sistemas integrados (en bundle, solo lectura)
│   ├── andarium-os/       (system.img, partition-layout.json, release-manifest.json, root/)
│   └── pixel-edition/     (system.img derivado, partition-layout.json, release-manifest.json, root/)
├── Sistemas importados (futuro, en Library/Systems/<system-id>/)
└── Perfiles (Library/Guests/<vm-id>/ y/o registro unificado)
    ├── metadata (name, systemID, createdAt, resourceOverrides)
    ├── data.img
    ├── instance.json + identity.json*
    ├── Snapshots/
    └── Keychain tag: com.andariumx.app.adb-key.<vm-id>
```

### Contratos de seguridad e integridad
1. **Vinculación estricta perfil ↔ sistema:** un perfil creado para `andarium-os` nunca arranca contra `pixel-edition` ni viceversa (evita corrupción de `/data`, SELinux labels y firmas de paquetes).
2. **Cambio no destructivo:** cambiar de sistema o de perfil únicamente actualiza el puntero de arranque para la próxima sesión tras confirmación; jamás borra ni modifica discos de otros sistemas o perfiles.
3. **Resolución de recursos y AOT:** si cada sistema tiene su propia imagen `system.img`, el framework AOT (`UmlArm64Aot.framework`) comprobará el `release_id` y SHA-256 correspondiente; en sistemas modificados sin AOT regenerado, AOT se deshabilitará limpiamente (`android_aot_disabled`) sin afectar a `Andarium OS`.
