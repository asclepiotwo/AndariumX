# Historial de cambios — AndariumX

Formato basado en [Keep a Changelog](https://keepachangelog.com/).  
Versión upstream de referencia: **Andarium 1.3 (build 20)** (`7c5d3382c` / `25a7873c4` / `44ad76c2b`).

## [Unreleased]

### Changed
- Aclaración formal de autoridad, jerarquía de instrucciones (5 niveles) e independencia técnica de **AndariumX** respecto a `upstream` en [`AGENTS.md`](../../AGENTS.md), [`docs/andariumx/AGENTS.md`](AGENTS.md), [`UPSTREAM.md`](UPSTREAM.md) y [ADR-006](DECISIONS.md).

### Added
- **Fase 2 — Hito 2D (IPA final `AndariumX` y verificación completa en CI):**
  - Endurecido [`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml) para exigir `CFBundleIdentifier == com.andariumx.app` y `CFBundleDisplayName == AndariumX`, generando el artefacto descargable `andariumx-ipa-Release-9` (`AndariumX-Release-1.3-20-4548dcb3e-unsigned.ipa`, SHA-256 `a509b83900ed98bb5359f31e8ee1b455244af189c5fb28dd52161532654804ba`) en la ejecución verde [`50552497900`](https://github.com/asclepiotwo/AndariumX/actions/runs/50552497900).
- **Fase 2 — Hito 2C (Fundamentos multisistema y aislamiento en `AndariumCore`):**
  - Añadido [`Systems.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/Systems.swift) con `SystemID`, `SystemCatalog`, `SystemDescriptor`, `SystemIsolationError`, `SystemUpdateRecord` y `DevelopmentAccessPolicy` (autenticación ADB siempre obligatoria).
  - Vinculado `systemID` en `VirtualMachine` y `VirtualMachineRecord` ([`VirtualMachines.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/VirtualMachines.swift)) con migración no destructiva a `andarium-original`.
  - Integrada la comprobación `validateBoot` en [`AppEntry.swift`](../../Andarium/Andarium/Live/AppEntry.swift) y añadidas pruebas unitarias en [`SystemsTests.swift`](../../Andarium/AndariumCore/Tests/AndariumCoreTests/SystemsTests.swift).
- **Fase 2 — Hito 2B (Identidad independiente de AndariumX):**
  - Cambiados nombre visible (`AndariumX`), Bundle Identifiers (`com.andariumx.app*`), etiqueta de Keychain (`com.andariumx.app.adb-key`), etiquetas `DispatchQueue` (`com.andariumx.app.*`) y bundle de preview (`capture-screens.py`).
  - Adaptado [`SideloadSourceTests.swift`](../../GuestHost/Core/Tests/GuestHostCoreTests/Update/SideloadSourceTests.swift) para validar la identidad independiente `com.andariumx.app` conservando las pruebas contractuales sobre `sideload/source.json`.
- **Fase 2 — Hito 2A (Compilación de referencia verde y arreglos de compatibilidad CI):**
  - Resuelta compatibilidad de `CMMotionManager.authorizationStatus` (iOS 27.2+) al compilar con SDK iOS 27.1 en [`MotionSensors.swift`](../../Andarium/Andarium/Live/MotionSensors.swift), actualizadas las actions a Node.js 24 (`checkout@v5`, `cache@v5`, `upload-artifact@v6`), añadido fallback MIME para `.apk` en [`SendFeedbackAttachments.swift`](../../Andarium/Andarium/Shared/Feedback/Logic/SendFeedbackAttachments.swift) y corregida la ruta de caché de `DerivedData`.
  - Ejecutada compilación de referencia del IPA original (`AndariumX-ref-Release-1.3-20-e1470b6a4-unsigned.ipa`, artefacto `andariumx-ipa-Release-8`) en [`50550665138`](https://github.com/asclepiotwo/AndariumX/actions/runs/50550665138).
- **Fase 1 (Auditoría técnica exhaustiva y preparación CI):**
  - Creados los 12 documentos de auditoría en [`docs/andariumx/`](README.md): [`ARCHITECTURE_AUDIT.md`](ARCHITECTURE_AUDIT.md), [`ANDROID_SYSTEM_AUDIT.md`](ANDROID_SYSTEM_AUDIT.md), [`PIXEL_FEASIBILITY.md`](PIXEL_FEASIBILITY.md), [`VIRTUAL_HARDWARE.md`](VIRTUAL_HARDWARE.md), [`GAPPS_COMPATIBILITY.md`](GAPPS_COMPATIBILITY.md), [`FEATURE_COMPATIBILITY.md`](FEATURE_COMPATIBILITY.md), [`SYSTEM_PROFILE_ARCHITECTURE.md`](SYSTEM_PROFILE_ARCHITECTURE.md), [`DEVELOPMENT_ACCESS.md`](DEVELOPMENT_ACCESS.md), [`BUILD_AUDIT.md`](BUILD_AUDIT.md), [`TEST_STRATEGY.md`](TEST_STRATEGY.md), [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md) y [`RISK_REGISTER.md`](RISK_REGISTER.md).
  - Verificados e inventariados los artefactos reales contenidos en `Andarium-1.3-20.ipa` (`SHA-256 d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`: 5 frameworks, `andarium-system/` `20261214-los24-r39` SDK 37, `Magisk-v31.1.apk` e `init_boot-magisk.img`).
  - Preparado el workflow manual de GitHub Actions ([`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml)) sobre `runs-on: xcode-27` (`workflow_dispatch`, sin ejecutar todavía).
  - Documentada la política permanente de control de versiones (`origin/develop`) en [`AGENTS.md`](../../AGENTS.md), [`docs/andariumx/AGENTS.md`](AGENTS.md) y [ADR-007](DECISIONS.md).
  - Registradas las decisiones [ADR-008](DECISIONS.md) (compilación rápida desde artefactos precompilados de `Andarium-1.3-20.ipa`) y [ADR-009](DECISIONS.md) (propuesta de Estrategia D híbrida para Pixel Edition).
- Inicialización del proyecto **AndariumX** sobre la rama `develop` (sin modificar `main` ni código funcional upstream).
- Creación de los 16 documentos de documentación persistente en [`docs/andariumx/`](README.md).
- Configuración del remote `upstream` (`https://github.com/imxieyi/Kernarium.git`, push deshabilitado) y actualización de [`.gitignore`](../../.gitignore) para excluir paquetes (`.ipa`, `.apk`, `.apks`, `.xapk`, `.apkm`, `.kern/`), secretos/certificados y directorios locales de artefactos externos.
- Puntero mínimo en [`AGENTS.md`](../../AGENTS.md) hacia [`docs/andariumx/AGENTS.md`](AGENTS.md).
