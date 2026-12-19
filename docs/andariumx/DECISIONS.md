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
