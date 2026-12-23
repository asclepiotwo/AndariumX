# AndariumX — Documentación del proyecto

**AndariumX** es una ampliación avanzada de [Andarium](../../Andarium/README.md) sobre el motor [Kernarium](../../Kernarium/README.md) orientada a ejecutar múltiples sistemas Android localmente en iPhone e iPadOS sin jailbreak ni servidores de streaming, con foco inicial en ofrecer una experiencia cercana a un **Google Pixel 10 Pro** (**Pixel Edition**), conservando intacto el sistema original (**Andarium OS**) y preparando la base para futuros sistemas personalizados.

> **Estado actual:** Fase 2 aprobada y cerrada tras pruebas físicas reales en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, 4 GiB RAM, JIT 58 FPS con BariStore, Magisk 31.1 y ADB LAN). Fase 3 (Edición Pulida: selector de sistemas, motor `Library/Systems/`, `Pixel Edition v0.1`, CLI Windows `andariumx_dev.py`, auditoría EROFS y blueprint de hardware virtual) en cierre de integración/CI.

## Mapa de documentación

### Gobernanza, visión y estado
| Documento | Contenido |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Reglas permanentes de trabajo para agentes, jerarquía de autoridad y política Git. |
| [`PROJECT_VISION.md`](PROJECT_VISION.md) | Visión general, objetivos principales, experiencia deseada y prioridades de desarrollo. |
| [`REQUIREMENTS.md`](REQUIREMENTS.md) | Requisitos funcionales y técnicos (obligatorios, recomendados y futuros), incluyendo identidad `com.andariumx.app`. |
| [`PROJECT_STATUS.md`](PROJECT_STATUS.md) | Estado real de implementación, verificación, bloqueos y siguiente fase autorizada. |
| [`ROADMAP.md`](ROADMAP.md) | Hoja de ruta técnica por fases y criterios de avance. |
| [`DECISIONS.md`](DECISIONS.md) | Registro de decisiones técnicas (ADR) con contexto, alternativas y consecuencias. |
| [`CHANGELOG.md`](CHANGELOG.md) | Historial de cambios relevantes por versión. |

### Auditoría técnica (Fase 1) y diseño
| Documento | Contenido |
| --- | --- |
| [`ARCHITECTURE_AUDIT.md`](ARCHITECTURE_AUDIT.md) | Auditoría del motor Kernarium/Darwin, JIT/AOT, CPU, memoria, almacenamiento y gráficos. |
| [`ANDROID_SYSTEM_AUDIT.md`](ANDROID_SYSTEM_AUDIT.md) | Auditoría de LineageOS 24 / Android 17, particiones EROFS, SELinux, HALs y parches `p0001`–`p0037`. |
| [`PIXEL_FEASIBILITY.md`](PIXEL_FEASIBILITY.md) | Comparativa de estrategias A–D para Pixel Edition y recomendación híbrida. |
| [`VIRTUAL_HARDWARE.md`](VIRTUAL_HARDWARE.md) | Análisis de identidad y 22 componentes de hardware virtual Pixel 10 Pro (5 categorías). |
| [`GAPPS_COMPATIBILITY.md`](GAPPS_COMPATIBILITY.md) | Compatibilidad de GApps prioritarias/futuras, inicio de sesión Google y Play Integrity. |
| [`FEATURE_COMPATIBILITY.md`](FEATURE_COMPATIBILITY.md) | Matriz de conservación de todas las funcionalidades originales de Andarium 1.3. |
| [`SYSTEM_PROFILE_ARCHITECTURE.md`](SYSTEM_PROFILE_ARCHITECTURE.md) | Arquitectura conceptual multi-sistema y multi-perfil con almacenamiento compartido/diferencial. |
| [`DEVELOPMENT_ACCESS.md`](DEVELOPMENT_ACCESS.md) | Auditoría de root (Magisk) y ADB/ADB por red para diagnóstico sin recompilar IPA. |
| [`BUILD_AUDIT.md`](BUILD_AUDIT.md) | Auditoría de compilación iOS en `xcode-27`, Bundle ID `com.andariumx.app`, SideStore y tamaños/cachés. |
| [`TEST_STRATEGY.md`](TEST_STRATEGY.md) | Estrategia de validación previa y reducción de instalaciones físicas en iPhone. |
| [`GAPPS_INTEGRATION_BLUEPRINT.md`](GAPPS_INTEGRATION_BLUEPRINT.md) | Auditoría EROFS solo lectura sobre `CP2A.260605.016` y mapa exacto para integrar GApps en Fase 4. |
| [`VIRTUAL_HARDWARE_BLUEPRINT.md`](VIRTUAL_HARDWARE_BLUEPRINT.md) | Auditoría profunda de biometría (`vsock 703` / `KNKS` v1), `LocalAuthentication` y HALs de `android/lineage-24/overlay/`. |
| [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md) | Inventario detallado de recursos externos necesarios por fase. |
| [`RISK_REGISTER.md`](RISK_REGISTER.md) | Registro priorizado de riesgos y obstáculos técnicos. |

### Documentos base complementarios (Fase 0)
| Documento | Contenido |
| --- | --- |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Resumen arquitectónico inicial (Fase 0), complementado por [`ARCHITECTURE_AUDIT.md`](ARCHITECTURE_AUDIT.md). |
| [`UPSTREAM.md`](UPSTREAM.md) | Repositorio original, versión de referencia (`1.3` build `20`), commits, ramas y estrategia de sincronización. |
| [`PIXEL_EDITION.md`](PIXEL_EDITION.md) | Objetivos de Pixel Edition y perfil de referencia Pixel 10 Pro. |
| [`SYSTEMS_AND_PROFILES.md`](SYSTEMS_AND_PROFILES.md) | Resumen inicial de categorías de sistemas y perfiles (ampliado en [`SYSTEM_PROFILE_ARCHITECTURE.md`](SYSTEM_PROFILE_ARCHITECTURE.md)). |
| [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md) | Política de recursos auténticos, solicitudes al usuario, privacidad y prohibición de sustitutos ficticios. |
| [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md) | Seguimiento de estado de las solicitudes de recursos (enlazado a [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md)). |
| [`TESTING.md`](TESTING.md) | Política general de pruebas (ampliada en [`TEST_STRATEGY.md`](TEST_STRATEGY.md)). |
| [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) | Limitaciones técnicas conocidas e incertidumbres iniciales. |

## Documentación original de referencia

La documentación técnica del motor y la app original permanece en sus ubicaciones de origen:

- Guía de repositorio upstream: [`../../AGENTS.md`](../../AGENTS.md)
- Índice de documentación upstream: [`../../docs/README.md`](../../docs/README.md)
- Arquitectura del motor Darwin/Kernarium: [`../../docs/architecture.md`](../../docs/architecture.md)
- Aplicación iOS Andarium: [`../../Andarium/README.md`](../../Andarium/README.md)
- Productor LineageOS 24 (Android 17): [`../../android/lineage-24/README.md`](../../android/lineage-24/README.md)
