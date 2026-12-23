# Registro de decisiones (ADR) — AndariumX

## ADR-001: Ubicación de la documentación persistente en `docs/andariumx/`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** El proyecto exige 16 archivos Markdown permanentes. Sin embargo, el [`AGENTS.md` raíz](../../AGENTS.md) de Kernarium reserva explícitamente el directorio raíz del repositorio para `AGENTS.md`, `CLAUDE.md`, `LICENSE`, `LICENSES/`, `.github/` y `README.md`, y `tools/`/tests de política validan estructura y licencias.
- **Decisión:** Colocar los 16 archivos obligatorios dentro de `docs/andariumx/` y añadir únicamente un puntero breve en la cabecera de `AGENTS.md` raíz para dirigir a cualquier agente hacia `docs/andariumx/AGENTS.md`.
- **Alternativas descartadas:** Colocar los 16 archivos en la raíz (provocaría conflictos con convenciones upstream y posibles fallos en checks de repositorio).
- **Consecuencias:** Cero conflictos con `upstream` al sincronizar cambios; navegación clara y centralizada.

## ADR-002: Identidad iOS independiente `AndariumX` (`com.andariumx.app`)
- **Fecha:** 2026-12-19
- **Estado:** Aceptada (implementación diferida a Fase 1)
- **Contexto:** Instalar AndariumX junto al Andarium oficial en el mismo iPhone sin sobrescribir la app, mezclar contenedores `Library/Guest*`, ni colisionar en Keychain (`AdbKeyStore.defaultTag`).
- **Decisión:** Usar el nombre visible `AndariumX` y el Bundle Identifier base `com.andariumx.app` (actualizando también `AdbKeyStore.defaultTag` a `com.andariumx.app.adb-key` y etiquetas de colas GCD).
- **Alternativas descartadas:** Reutilizar `com.imxieyi.andarium` (sobrescribiría la app oficial y mezclaría datos).
- **Consecuencias:** Coexistencia limpia en el dispositivo y comparativas directas entre Andarium OS oficial y AndariumX.

## ADR-003: Compilación desde código fuente mediante GitHub Actions (`xcode-27`)
- **Fecha:** 2026-12-19
- **Estado:** Aceptada (ejecución diferida a Fase 1)
- **Contexto:** El usuario desarrolla en Windows sin Mac local, y AndariumX necesita modificar `AndariumCore`, la UI SwiftUI y el empaquetado multi-sistema.
- **Decisión:** Priorizar la compilación desde el código fuente del fork en GitHub Actions usando `runs-on: xcode-27` (runner Apple Silicon con Xcode 27 verificado como GA) bajo ejecución manual `workflow_dispatch`, reproduciendo primero la build original antes de modificar la app.
- **Alternativas descartadas:** Parchear únicamente el IPA binario (insuficiente para selector multi-sistema, UI nueva y cambios en Swift/C++).
- **Consecuencias:** Mantenibilidad completa y trazabilidad commit ↔ IPA; requiere gestionar caché y entrada privada/autorizada de artefactos binarios pesados fuera de Git.

## ADR-004: Gestión Git con `origin` (fork) + `upstream` (solo lectura) y rama `develop`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** Conservar el historial de Kernarium (`imxieyi/Kernarium`) facilitando futuras fusiones controladas sin tocar `main` durante el desarrollo experimental.
- **Decisión:** Configurar `upstream` con push deshabilitado (`DISABLE`), mantener `main` en el punto estable del fork (`44ad76c2b`) y crear `develop` para el trabajo activo de AndariumX.
- **Consecuencias:** Posibilidad de revisar e integrar mejoras futuras de `imxieyi/Kernarium` de forma selectiva sin riesgo de sobrescribir `upstream` o `main`.

## ADR-005: Base inicial de Pixel Edition sobre LineageOS 24 de Andarium
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** El kernel `6.18` de Kernarium, los HALs `virtio`/vsock (GPU Venus/Virgl, audio, cámara, sensores, GNSS, SMS, keystore, input, edges) y el contrato de 2 discos están fuertemente acoplados a `android/lineage-24`.
- **Decisión:** Utilizar el sistema original de Andarium como base inicial de `Pixel Edition` y transformarlo progresivamente, en lugar de intentar arrancar una imagen de fábrica de Pixel físico incompatible con Virtio/UML.
- **Alternativas descartadas:** Portar una ROM de Pixel físico completa desde el día 1 (altísima probabilidad de fallo de arranque por diferencias de hardware, kernel, particiones dinámicas `super` y HALs propietarios Tensor).
- **Consecuencias:** Máxima probabilidad de arranque rápido y preservación de aceleración gráfica y periféricos del iPhone.

## ADR-006: Jerarquía de autoridad, independencia del proyecto y precedencia sobre upstream
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** Al basarse en un fork de `imxieyi/Kernarium`, algunas reglas y límites arquitectónicos originales (como mantener una única imagen Android empaquetada, rechazar cambios de alcance de producto o restringir documentación y flujos) pueden entrar en conflicto con los objetivos propios de AndariumX (multi-sistema, Pixel Edition, identidad independiente, compilación desde Windows vía GitHub Actions).
- **Decisión:** Declarar formalmente a **AndariumX** como proyecto independiente no destinado a contribuir al repositorio original, estableciendo la jerarquía de 5 niveles: (1) instrucciones explícitas más recientes del propietario, (2) reglas/requisitos/decisiones de AndariumX, (3) arquitectura y objetivos de AndariumX, (4) convenciones del repositorio original y (5) decisiones autónomas del agente. En conflicto prevalece AndariumX, manteniendo el cumplimiento estricto de licencias, legalidad y restricciones técnicas/de seguridad, y evitando cambios innecesarios sobre funciones originales.
- **Alternativas descartadas:** Subordinar las decisiones de AndariumX a las políticas de contribución de `upstream` (bloquearía objetivos fundamentales del proyecto).
- **Consecuencias:** Libertad técnica para reorganizar o ampliar componentes upstream cuando AndariumX lo requiera, y protección explícita frente a futuras sincronizaciones desde `upstream` para que nunca sobrescriban reglas, identidad o funcionalidades propias sin revisión previa.

## ADR-007: Política permanente de control de versiones y sincronización a `origin/develop`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** El desarrollo se realiza desde Windows sobre un fork público (`asclepiotwo/AndariumX`), con necesidad de mantener trazabilidad en GitHub sin comprometer `main` ni filtrar artefactos no redistribuibles.
- **Decisión:** Al finalizar cada fase o hito, ejecutar verificaciones, actualizar documentación, commitear en `develop`, hacer `git push` automático a `origin/develop` y verificar sincronización remota. Mantener `main` intacta, prohibir `force push` y publicación de releases sin autorización, y prohibir estrictamente subir credenciales, claves, datos personales, IPAs o recursos externos restringidos al repositorio público.
- **Consecuencias:** Historial remoto siempre sincronizado y auditable sin fricción manual en cada hito.

## ADR-008: Compilación rápida en CI (`xcode-27`) reutilizando artefactos precompilados de `Andarium-1.3-20.ipa`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada (actualizada en Fase 2)
- **Contexto:** El repositorio no incluye los binarios precompilados (`accepted-release.env`, kernel `android-6.18`, AOT, Mesa/KosmicKrisp). El propietario autorizó reutilizar `Andarium-1.3-20.ipa` y el IPA oficial es públicamente descargable en GitHub Releases (`imxieyi/Kernarium` `andarium-1.3`, `1,274,099,672` bytes, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`).
- **Decisión:** Configurar [`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml) con `workflow_dispatch` en `runs-on: xcode-27`, descargando por defecto la URL oficial pública del IPA de referencia y verificando obligatoriamente su tamaño y SHA-256 antes de extraer nada (`PREBUILT_IPA_URL` permanece opcional). Publicar los IPA de desarrollo redistribuibles como artefactos de GitHub Actions con retención de 7 días.
- **Alternativas descartadas:** Exigir secreto privado obligatorio o recompilar todo LLVM/Mesa/kernel/AOSP en cada build inicial.
- **Consecuencias:** Cualquier build de referencia o de desarrollo en `xcode-27` es reproducible y verificada por hash sin depender de almacenamiento externo privado.

## ADR-009: Estrategia híbrida (Estrategia D) para Pixel Edition
- **Fecha:** 2026-12-19
- **Estado:** Aceptada (aprobada al inicio de Fase 2)
- **Contexto:** Adaptar una imagen de fábrica de Pixel 10 Pro (Estrategia A) es incompatible con el contrato de 2 discos, kernel UML `6.18.67` y HALs Virtio/Mesa de Kernarium; usar una GSI (Estrategia B) rompería las 35 series de parches (`p0001`–`p0037`).
- **Decisión:** Adoptar la **Estrategia D (Híbrida)** documentada en [`PIXEL_FEASIBILITY.md`](PIXEL_FEASIBILITY.md): iniciar con la base Android de Andarium + Magisk systemless como herramienta rápida de desarrollo/pruebas, y evolucionar hacia un sistema **Pixel Edition** diferenciado con sus propios componentes auténticos de Google, imágenes (`Library/Systems/pixel-edition/`), configuraciones, servicios y actualizaciones, investigando posteriormente el funcionamiento sin depender obligatoriamente de root (manteniendo root como opción).
- **Consecuencias:** Máxima probabilidad de arranque, iteración rápida vía ADB, conservación de HALs Virtio/gráficos y camino claro hacia un sistema Pixel propio e independiente.

## ADR-010: Política de proyecto público y publicación de artefactos de desarrollo
- **Fecha:** 2026-12-19
- **Estado:** Aceptada
- **Contexto:** `asclepiotwo/AndariumX` es un repositorio público en GitHub.
- **Decisión:** Autorizar la publicación de código, documentación, workflows, resultados de pruebas sin datos privados, IPAs de desarrollo redistribuibles y artefactos ordinarios de GitHub Actions (retención 7 días), manteniendo prohibida la publicación de secretos, credenciales, claves privadas, datos personales, logs sin anonimizar, releases oficiales sin autorización y componentes cuya redistribución no esté autorizada.
- **Consecuencias:** Transparencia total del desarrollo y descarga directa de artefactos de prueba desde GitHub Actions.

## ADR-011: Resolución dinámica en runtime de `CMMotionManager.authorizationStatus` para compilar en Xcode 27.1
- **Fecha:** 2026-12-19
- **Estado:** Aceptada e implementada (`e1470b6a4`)
- **Contexto:** `MotionSensors.swift:282` llamaba directamente a `CMMotionManager.authorizationStatus` bajo `#available(iOS 27.2, *)`, API ausente en el SDK iOS 27.1 del runner `xcode-27` (`Xcode 27.1`), impidiendo compilar con error de Swift.
- **Decisión:** Mantener la comprobación `#available(iOS 27.2, *)` pero invocar el selector de clase Objective-C `"authorizationStatus"` mediante `class_getClassMethod` en [`MotionSensors.swift`](../../Andarium/Andarium/Live/MotionSensors.swift), y actualizar las actions del workflow CI a versiones Node.js 24 (`actions/checkout@v5`, `actions/cache@v5`, `actions/upload-artifact@v6`).
- **Alternativas descartadas:** Eliminar la lectura de permisos de movimiento (degradaría la comprobación de brújula en iOS 27.2+, incluido iOS 27.3 RC).
- **Consecuencias:** Compila limpio en Xcode 27.1 (iOS 27.1 SDK) conservando la comprobación real de permisos en dispositivos con iOS 27.2/27.3+.

## ADR-012: Fallback explícito de tipo MIME `application/vnd.android.package-archive` para `.apk`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada e implementada (`002012fab`)
- **Contexto:** En el runner limpio `xcode-27` de GitHub Actions ninguna aplicación registra `.apk` en LaunchServices, por lo que `UTType(filenameExtension: "apk")?.preferredMIMEType` devuelve `nil` y hacía fallar `SendFeedbackFilesTests.aNameInChineseOrJapaneseReachesTheMailAsWritten()`.
- **Decisión:** Cuando `UTType(filenameExtension:)?.preferredMIMEType` devuelve `nil` y la extensión es `"apk"`, devolver `"application/vnd.android.package-archive"` antes del fallback genérico `"application/octet-stream"` en [`SendFeedbackAttachments.swift`](../../Andarium/Andarium/Shared/Feedback/Logic/SendFeedbackAttachments.swift).
- **Alternativas descartadas:** Relajar o saltar la aserción en `SendFeedbackFilesTests.swift`.
- **Consecuencias:** `AndariumCoreTests` pasa 4617/4617 en entornos limpios sin depender del estado de LaunchServices del host.

## ADR-013: Adaptación de `SideloadSourceTests` para identidad independiente `com.andariumx.app`
- **Fecha:** 2026-12-19
- **Estado:** Aceptada e implementada (`c3f9224df`)
- **Contexto:** El test upstream [`SideloadSourceTests.swift`](../../GuestHost/Core/Tests/GuestHostCoreTests/Update/SideloadSourceTests.swift) compara `sideload/source.json` (`com.imxieyi.andarium`) con `PRODUCT_BUNDLE_IDENTIFIER` de la configuración `Release`. Al adoptar `com.andariumx.app`, el test fallaría si exigiera igualdad con `sideload/source.json`.
- **Decisión:** Conservar íntegras todas las validaciones estructurales, HTTPS, versión y formato sobre `sideload/source.json` referenciando explícitamente `"com.imxieyi.andarium"` como identificador del feed upstream (`forUpstreamSource()`), y comprobar explícitamente que el proyecto compilado declara `"com.andariumx.app"` y **no** coincide con `sideload/source.json`, junto con `UPDATE_NOTICE` desactivado.
- **Consecuencias:** AndariumX nunca recomendará instalar actualizaciones del Andarium oficial ni romperá la cobertura contractual de `UpdateFile`.

## ADR-014: Fundamentos multisistema (`SystemCatalog`, `VirtualMachine.systemID` y `DevelopmentAccessPolicy`)
- **Fecha:** 2026-12-19
- **Estado:** Aceptada e implementada (`11d531a59`)
- **Contexto:** Es necesario soportar `Andarium Original`, `Pixel Edition` y futuros `Custom System` con perfiles independientes (`VirtualMachineStore`) compartiendo imágenes base de solo lectura y sin romper perfiles previos ni la ejecución actual de `Andarium Original`.
- **Decisión:** Añadir [`Systems.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/Systems.swift) en `AndariumCore` (`SystemID`, `SystemKind`, `SystemStatus`, `SystemImageSource`, `SystemCapabilities`, `DevelopmentAccessPolicy` con `requireADBAuthentication == true` inmutable, `SystemUpdateChannel`, `SystemUpdateRecord`, `SystemDescriptor`, `SystemIsolationError`, `SystemCatalog`), añadir `systemID` opcional retrocompatible en `VirtualMachineRecord` (migrando registros previos sin `systemID` a `.andariumOriginal`), y validar `validateBoot(profileSystem:targetSystem:)` en [`AppEntry.swift`](../../Andarium/Andarium/Live/AppEntry.swift). En Fase 2 solo `.andariumOriginal` está `.available`; `.pixelEdition` y `.customSystem` figuran explícitamente como `.pending`.
- **Consecuencias:** Ningún perfil puede arrancar contra la imagen de otro sistema o un sistema no disponible; cualquier fallo de futuras imágenes de `Pixel Edition` queda aislado respecto a `Andarium Original`.

## ADR-015: Motor `Library/Systems/` (`SystemRepository`) y política AOT por sistema
- **Fecha:** 2026-12-23
- **Estado:** Aceptada e implementada (Fase 3)
- **Contexto:** Reinstalar un IPA de ~1.3 GB en cada cambio de imagen Android ralentiza el desarrollo. Además, cuando `Pixel Edition` evolucione hacia una imagen derivada externa, su `system.img` dejará de coincidir con el hash firmado del blob `UmlArm64Aot.framework`.
- **Decisión:** Ampliar [`Systems.swift`](../../Andarium/AndariumCore/Sources/AndariumCore/Systems.swift) con `SystemManifest` (`andariumx-system.json`), `SystemAOTPolicy` (`.preserveBundled`, `.disabledForDerivedImage`, `.userDisabled`) y `SystemRepository` (`current/`, `staging/`, `previous/`, `rollback-record.json`) con validación SHA-256 en streaming, swap atómico, rollback seguro y fallback automático a `andarium-system/` del bundle si el slot externo falta o está corrupto. Cablear `boot.aotDisabled` a `model.translatedLibrariesKeptOut` (`android_aot_disabled` en `LiveRuntime.swift`), conservando AOT en `Andarium Original` y en `Pixel Edition` Capa 1 (sobre `system.img` intacto).
- **Consecuencias:** `Andarium Original` y `Pixel Edition` Capa 1 mantienen el rendimiento AOT completo; futuras imágenes derivadas pueden actualizarse sin reinstalar el IPA y desactivan AOT de forma limpia y explícita.

## ADR-016: Guardia anti-bootloop y validador estático de propiedades en `Pixel Edition v0.1`
- **Fecha:** 2026-12-23
- **Estado:** Aceptada e implementada (Fase 3)
- **Contexto:** En Capa 1 (`ADR-009`), una propiedad errónea o un módulo Magisk defectuoso no debe inutilizar el perfil ni interferir con HALs Virtio/Mesa/Venus/KosmicKrisp ni SELinux `enforcing`.
- **Decisión:** Centralizar la especificación en [`profiles/pixel-10-pro.json`](../../profiles/pixel-10-pro.json) con denylist estricta (`protectedPropertyPrefixes`, `protectedPropertyKeys`, `forbiddenValuePatterns`), crear el módulo Magisk modular [`pixel-edition/magisk-module/`](../../pixel-edition/magisk-module/) con guardia anti-bootloop (3 intentos sin `sys.boot_completed=1` crean `disable` y registran en `recovery.log`), autodiagnóstico JSON in-guest (`bin/andariumx-diag`) y validador/empaquetador determinista [`validate_pixel_edition.py`](../../pixel-edition/validate_pixel_edition.py).
- **Consecuencias:** Ninguna propiedad crítica (`cutf_cvm`, EGL/Vulkan, ART/Zygote, `androidboot.*`, seriales, keyboxes) puede colarse por error; un fallo repetido se auto-recupera en el tercer arranque.

## ADR-017: Suite CLI de desarrollo para Windows (`andariumx_dev.py`) e inspector offline de GApps
- **Fecha:** 2026-12-23
- **Estado:** Aceptada e implementada (Fase 3)
- **Contexto:** El desarrollo se realiza desde Windows sobre ADB en red local. Es necesario automatizar empaquetado, despliegue, diagnóstico anonimizado, rollback y pre-validación offline de paquetes GApps antes de tocar el iPhone.
- **Decisión:** Crear [`tools/pixel-dev/andariumx_dev.py`](../../tools/pixel-dev/andariumx_dev.py) en Python 3 estándar (sin dependencias externas) con subcomandos `build-module`, `deploy`, `doctor`, `rollback`, `logcat` e `inspect-gapps`, restringiendo ADB exclusivamente a redes locales/loopback, preservando autenticación RSA obligatoria y anonimizando todos los informes y `logcat` antes de guardarlos.
- **Consecuencias:** Iteración y recuperación en un solo comando desde PowerShell/WSL2 y filtro preventivo antes de integrar GApps reales en Fase 4.

## ADR-018: Limpieza de marca `AndariumX` en `InfoPlist.xcstrings` y cumplimiento estricto de `localization.py`
- **Fecha:** 2026-12-23
- **Estado:** Aceptada e implementada (Fase 3)
- **Contexto:** En iOS, `Andarium/Localization/InfoPlist.xcstrings` sobrescribe `CFBundleDisplayName` de `Info.plist`, por lo que SpringBoard seguía mostrando `Andarium` pese a que `project.xcproj` ya definía `AndariumX`. Además, `localization.py` prohíbe literales como `Google`/`Pixel`/`GMS` en catálogos `.xcstrings` y exige los 6 idiomas completos.
- **Decisión:** Actualizar `CFBundleDisplayName`, `CFBundleName` y las 5 cadenas `NS*UsageDescription` a `AndariumX` en `InfoPlist.xcstrings`, `project.xcproj`, `localization.py` (`APPLICATION_NAME = "AndariumX"`), `english-only.json` y `test_localization.py`; renombrar los títulos visibles principales (`HomeView`, `BootView`, `InfoSheet`) a `AndariumX` manteniendo intactas las licencias upstream, `Andarium Original` y los textos internos verificados por tests existentes; pasar nombres de sistema y referencia (`Pixel Edition`, `Google Pixel 10 Pro`, `Tensor G5`) dinámicamente vía `Text(verbatim:)`/`%@`.
- **Consecuencias:** Identidad visual coherente en SpringBoard e interfaz, 6 idiomas válidos y `localization.py check` limpio sin errores.

### ADR-019 — Reset automático de `AdbNetworkBridge` y cierre de peers en reinicios en caliente
- **Estado:** Aceptada (Fase 4).
- **Contexto:** Tras `svc power reboot` o reinicios de `adbd`, la interfaz seguía mostrando `ADB LAN` activo mientras Windows recibía `error: device offline` hasta alternar manualmente el interruptor.
- **Decisión:** Exponer `disconnectPeers()` y `restartIfRunning()` en `AdbNetworkBridge` (sin alterar la semántica de half-close). Invocar `disconnectPeers()` en `androidGoingDown()` y `zygoteStarted()`, rebindear/reactivar el puente en `Model.guestBootCompleted()` manteniendo la autenticación RSA de `adbd` obligatoria, y eliminar la cápsula flotante `ADB LAN` de `SessionView.swift` dejando el estado únicamente en `Settings.swift`. En Windows (`andariumx_dev.py`), distinguir `device offline` de `unauthorized` con reintentos acotados `adb disconnect` + `adb connect`.
- **Consecuencias:** Los clientes ADB reciben cierre inmediato durante reinicios y reconectan sin intervención manual en iOS ni confusión con errores de autorización RSA.

### ADR-020 — Empaquetado systemless de GApps Etapa 1 con desempaquetado APEX EROFS y guardia anti-bootloop independiente
- **Estado:** Aceptada (Fase 4).
- **Contexto:** En `MindTheGapps-17.0.0-arm64` (Android 17 / API 37), `PrebuiltGmsCoreVic.apk` viene dentro de `com.google.android.gmssystem.prodvic.apex` (`apex_payload.img`, EROFS), y la imagen base exige `ro.control_privapp_permissions=enforce` bajo `SELinux enforcing`.
- **Decisión:** Añadir `build-gapps-module` en `tools/pixel-dev/andariumx_dev.py` para extraer de forma determinista únicamente Etapa 1 (`GSF`, `GMS`, `Phonesky`, XMLs de permisos/sysconfig/default-permissions, desempaquetando el payload EROFS del APEX vía `fsck.erofs`), excluir `SetupWizard`/`SystemUI`/`Launcher3`/overlays/apps opcionales, validar de forma estricta `privapp-permissions` para cada APK en `priv-app/` mediante parser AXML + XML, etiquetar `u:object_r:system_file:s0` (`0755`/`0644`) y añadir una guardia anti-bootloop independiente (`/data/adb/andariumx/gapps_boot_attempts`, 3 intentos). Nunca se suben artefactos de Google ni `dist/` a Git o GitHub Actions.
- **Consecuencias:** El módulo `andariumx_pixel_gapps` se despliega y revierte con independencia de `andariumx_pixel_edition`, sin modificar `system.img`, sin desactivar SELinux y preservando intacto `Andarium Original`.

### ADR-021 — Política bilingüe de documentación y retención temporal de `sideload/source.json`
- **Fecha:** 2026-12-23
- **Estado:** Aceptada e implementada.
- **Contexto:** El `README.md` raíz heredado presentaba el repositorio como `imxieyi/Kernarium` / Andarium oficial e incluía la URL pública a `sideload/source.json` de upstream, con riesgo de que visitantes instalasen por error el Andarium oficial en lugar de AndariumX. Al mismo tiempo, la documentación técnica interna de AndariumX se mantiene en español y `SideloadSourceTests` valida el formato de `sideload/source.json` en disco.
- **Decisión:**
  - Mantener los **documentos principales públicos** (raíz [`README.md`](../../README.md) y archivos equivalentes orientados a visitantes externos) en **inglés**, reflejando la identidad propia de AndariumX, los créditos a `imxieyi/Kernarium` y el aviso de proyecto independiente.
  - Mantener la **documentación técnica detallada, auditorías, ADRs y seguimiento** (`docs/andariumx/`) en **español**, salvo que un documento concreto aporte una ventaja clara en inglés.
  - Eliminar toda referencia o enlace público a `sideload/source.json` de la portada y documentos raíz. Conservar `sideload/source.json` intacto en disco **únicamente de forma temporal** por compatibilidad con `SideloadSourceTests`, hasta que AndariumX publique sus propias GitHub Releases y una fuente de SideStore dedicada.
  - No modificar `LICENSE`, `Acknowledgements.json` ni los `README.md` técnicos internos de subcarpetas upstream (`Andarium/README.md`, `android/lineage-24/README.md`, `docs/README.md`).
- **Consecuencias:** Portada pública clara y segura para usuarios internacionales, trazabilidad interna conservada en español y compatibilidad intacta con la suite de pruebas y futuras revisiones de upstream.
