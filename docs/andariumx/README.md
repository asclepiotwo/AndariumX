# AndariumX — Documentación del proyecto

**AndariumX** es una ampliación avanzada de [Andarium](../../Andarium/README.md) sobre el motor [Kernarium](../../Kernarium/README.md) orientada a ejecutar múltiples sistemas Android localmente en iPhone e iPadOS sin jailbreak ni servidores de streaming, con foco inicial en ofrecer una experiencia cercana a un **Google Pixel 10 Pro** (**Pixel Edition**), conservando intacto el sistema original (**Andarium OS**) y preparando la base para futuros sistemas personalizados.

> **Estado actual:** Fase 0 (Inicialización documental y configuración del repositorio). Aún no se ha modificado código funcional ni generado ningún IPA.

## Mapa de documentación

| Documento | Contenido |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Reglas permanentes de trabajo para agentes de IA y flujo obligatorio de lectura/actualización. |
| [`PROJECT_VISION.md`](PROJECT_VISION.md) | Visión general, objetivos principales, experiencia deseada y prioridades de desarrollo. |
| [`REQUIREMENTS.md`](REQUIREMENTS.md) | Requisitos funcionales y técnicos (obligatorios, recomendados y futuros), incluyendo identidad `com.andariumx.app`. |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Arquitectura verificada de Andarium/Kernarium y propuesta arquitectónica inicial de AndariumX. |
| [`UPSTREAM.md`](UPSTREAM.md) | Repositorio original, versión de referencia (`1.3` build `20`), commits, ramas y estrategia de sincronización. |
| [`PIXEL_EDITION.md`](PIXEL_EDITION.md) | Objetivos de Pixel Edition, perfil de referencia Pixel 10 Pro, hardware virtual e integración de Google Apps. |
| [`SYSTEMS_AND_PROFILES.md`](SYSTEMS_AND_PROFILES.md) | Diseño de las categorías de sistemas, perfiles independientes, almacenamiento y aislamiento. |
| [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md) | Política de recursos auténticos, solicitudes al usuario, privacidad y prohibición de sustitutos ficticios. |
| [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md) | Registro vivo de artefactos externos solicitados, recibidos y pendientes. |
| [`PROJECT_STATUS.md`](PROJECT_STATUS.md) | Estado real de implementación, verificación, bloqueos y siguiente fase autorizada. |
| [`ROADMAP.md`](ROADMAP.md) | Hoja de ruta técnica por fases y criterios de avance. |
| [`DECISIONS.md`](DECISIONS.md) | Registro de decisiones técnicas (ADR) con contexto, alternativas y consecuencias. |
| [`TESTING.md`](TESTING.md) | Estrategia de validación, reducción de instalaciones físicas en iPhone y uso de ADB/Magisk. |
| [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) | Limitaciones técnicas conocidas, riesgos e incertidumbres pendientes de investigación. |
| [`CHANGELOG.md`](CHANGELOG.md) | Historial de cambios relevantes por versión. |

## Documentación original de referencia

La documentación técnica del motor y la app original permanece en sus ubicaciones de origen:

- Guía de repositorio upstream: [`../../AGENTS.md`](../../AGENTS.md)
- Índice de documentación upstream: [`../../docs/README.md`](../../docs/README.md)
- Arquitectura del motor Darwin/Kernarium: [`../../docs/architecture.md`](../../docs/architecture.md)
- Aplicación iOS Andarium: [`../../Andarium/README.md`](../../Andarium/README.md)
- Productor LineageOS 24 (Android 17): [`../../android/lineage-24/README.md`](../../android/lineage-24/README.md)
