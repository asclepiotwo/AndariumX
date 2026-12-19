# Estrategia de pruebas y validación — AndariumX

## 1. Principio rector: minimizar instalaciones en iPhone

Dado que el desarrollo principal ocurre en Windows y cada instalación del IPA en el iPhone tiene fricción de firma/sideloading, se aplican tres reglas:

1. **Nunca emitir un candidato IPA sin superar todas las validaciones previas en host/CI.**
2. **Agrupar las pruebas físicas en el iPhone en sesiones completas**, recabando `logcat`, registros de arranque y capturas en cada sesión.
3. **Priorizar correcciones dentro de Android vía ADB inalámbrico o Magisk** antes de generar un nuevo IPA siempre que el fallo esté en espacio de usuario Android, propiedades o configuración de GApps.
4. **No declarar que algo funciona en iOS sin evidencia directa** de arranque y ejecución en dispositivo real (no confundir pruebas estructurales o de Simulador con arranque real).

## 2. Capas de validación disponibles en el proyecto

### A. Validaciones automáticas en host / GitHub Actions (sin iPhone)
- **Motor y herramientas C++/Python (`docs/testing.md`):**
  - `cmake --workflow --preset check-unit` (pruebas unitarias nativas).
  - `cmake --workflow --preset check-tooling` (políticas de repositorio, licencias, portabilidad, esquemas).
  - `cmake --workflow --preset check-style` (formato y lint).
- **Paquete Swift independiente de UIKit:**
  - `AndariumCore` y `GuestHostCore` (lógica de perfiles, almacenamiento, protocolos vsock, reglas de instancia, ADB, Bluetooth, portapapeles).
- **Puertas de empaquetado de Andarium (`Andarium/scripts/`):**
  - `Andarium/scripts/stage-system-image.py` y `android/lineage-24/tools/verify-magisk-boot.py` (integridad de manifiesto, `system.img`, `partition-layout.json`, `root/`).
  - `scripts/check-embedded-artifacts.py` (coherencia de kernel, rootfs y AOT).
  - `scripts/check-release-archive.py` (entitlements, ausencia de binarios x86/FEXCore, rutas privadas, privacy manifests).
  - `Andarium/scripts/localization.py` (integridad de catálogos en los 6 idiomas, incluido español).
- **Simulador iOS (solo UI / mock, NO rendimiento ni GPU real):**
  - Esquema `AndariumPreview` para validar pantallas, flujos de selección de sistema/perfil y textos en español.

### B. Validación de imágenes Android fuera del iPhone (por investigar en Fase 2–3)
- En el repositorio existen `tools/boot_android.py` (lanzador macOS para el producto `macos-android17`) y `android/lineage-24/tools/` para verificar target-files, particiones EROFS y tablas GPT.
- En Fases 2–3 se evaluará hasta qué punto los runners Linux/macOS de CI pueden validar estructura GPT/EROFS, permisos SELinux y scripts antes de empaquetar el IPA.

## 3. Lista de verificación previa a cada candidato IPA

Antes de entregar un IPA al usuario para prueba física:
- [ ] Identificador de commit exacto asociado al IPA.
- [ ] Validación de `Bundle Identifier` (`com.andariumx.app`), `Info.plist` y `Andarium.entitlements`.
- [ ] Verificación de `system.img` / `partition-layout.json` y manifiestos de cada sistema incluido.
- [ ] Comprobación de que `Andarium OS` sigue intacto y seleccionable.
- [ ] Ejecución en verde de pruebas unitarias de `AndariumCore` y checks de estructura.
- [ ] Confirmación de ausencia de secretos, rutas locales o certificados en el paquete.
