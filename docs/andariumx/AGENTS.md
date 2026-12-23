# Reglas permanentes de trabajo para agentes (AndariumX)

**AndariumX** es un proyecto independiente derivado de Kernarium/Andarium y sus modificaciones no buscan su integración en el repositorio original (`imxieyi/Kernarium`).

## 0. Jerarquía de autoridad e independencia del proyecto

Todo agente debe respetar el siguiente orden estricto de prioridad:

1. **Instrucciones y decisiones explícitas más recientes del propietario de AndariumX.**
2. **Reglas, requisitos y decisiones documentadas de AndariumX** (`docs/andariumx/`).
3. **Arquitectura y objetivos técnicos de AndariumX.**
4. **Instrucciones, convenciones y recomendaciones del repositorio original** ([`AGENTS.md` raíz](../../AGENTS.md) y documentación upstream).
5. **Decisiones autónomas del agente de desarrollo.**

En caso de conflicto, **AndariumX prevalece sobre el repositorio original**. Esta prioridad no exime del cumplimiento de las licencias, las obligaciones legales ni las restricciones técnicas y de seguridad aplicables.

### Independencia técnica
- Está permitido **modificar, sustituir, ampliar o reorganizar** cualquier componente del repositorio original cuando sea necesario para cumplir los objetivos de AndariumX.
- No descartes una solución únicamente porque no encaje en los objetivos del proyecto original, porque los desarrolladores originales no la contemplaran, porque requiera cambiar la arquitectura existente, porque contradiga convenciones originales o porque no sería aceptada como contribución upstream.
- Al mismo tiempo, evita modificaciones innecesarias y conserva todas las funcionalidades originales posibles conforme a [`REQUIREMENTS.md`](REQUIREMENTS.md).

## 1. Lectura obligatoria antes de actuar

Antes de iniciar cualquier tarea técnica, investigación o modificación, el agente debe leer en orden:

1. Este documento (`docs/andariumx/AGENTS.md`) y el [`AGENTS.md` raíz](../../AGENTS.md).
2. [`PROJECT_STATUS.md`](PROJECT_STATUS.md) para conocer el estado exacto y la fase autorizada.
3. Los documentos relevantes para la tarea (`ARCHITECTURE.md`, `REQUIREMENTS.md`, `SYSTEMS_AND_PROFILES.md`, `PIXEL_EDITION.md`, `TESTING.md`).
4. [`DECISIONS.md`](DECISIONS.md) para no contradecir decisiones ya tomadas.
5. [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) para tener en cuenta bloqueos y restricciones vigentes.

## 2. Actualización obligatoria al finalizar una tarea

Después de completar cualquier tarea o fase:

1. Actualizar [`PROJECT_STATUS.md`](PROJECT_STATUS.md) con lo implementado, verificado, pendiente o bloqueado.
2. Registrar toda decisión arquitectónica relevante en [`DECISIONS.md`](DECISIONS.md).
3. Actualizar [`ROADMAP.md`](ROADMAP.md) cuando cambie el estado de una fase o hito.
4. Registrar cambios notables en [`CHANGELOG.md`](CHANGELOG.md).
5. Documentar nuevos errores, hallazgos o limitaciones en [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md).
6. Registrar las pruebas realmente ejecutadas y sus resultados en [`PROJECT_STATUS.md`](PROJECT_STATUS.md) o [`TESTING.md`](TESTING.md).
7. Actualizar [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md) si se solicitaron o recibieron recursos externos.

## 3. Idioma y estilo

- **Documentos principales públicos (raíz `README.md` y equivalentes para visitantes externos):** inglés ([ADR-021](DECISIONS.md)).
- **Documentación técnica detallada, auditorías, ADRs, seguimiento y comunicación:** español (salvo que un documento concreto aporte una ventaja clara en inglés).
- **Código, comandos, commits e identificadores técnicos:** inglés (respetando la interfaz iOS en español y conservando los idiomas originales de Andarium cuando sea posible).
- **Rigor factual:** distinguir siempre entre **hechos verificados** en el código/documentación y **hipótesis o propuestas**. No inventar salidas de pruebas, hashes, versiones ni especificaciones.

## 4. Política de alcance, recursos y privacidad

- **No avanzar sin autorización:** no comenzar fases posteriores (p. ej. Fase 3 / modificación de imágenes Android o GApps) ni publicar releases oficiales sin aprobación explícita del usuario. El workflow CI [`.github/workflows/build-andariumx-ios.yml`](../../.github/workflows/build-andariumx-ios.yml) ya está habilitado para compilaciones manuales autorizadas (`workflow_dispatch`).
- **Recursos auténticos:** seguir estrictamente [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md). Solicitar al usuario cualquier binario, ROM, firmware, GApps, APK o captura necesaria; nunca descargar propietarios automáticamente ni fabricar sustitutos ficticios.
- **Relación con upstream:** el repositorio original (`upstream`) es una referencia técnica y posible fuente de mejoras, pero no una autoridad sobre las decisiones de AndariumX. Conservar las funcionalidades originales compatibles y el historial Git; nunca incorporar cambios de `upstream` que sobrescriban instrucciones, decisiones, funcionalidades o identidad de AndariumX sin revisión previa explícita.
- **Política de proyecto público (`https://github.com/asclepiotwo/AndariumX`):**
  - **Autorizado:** publicar código fuente, documentación, workflows, resultados de pruebas sin datos privados, IPAs de desarrollo redistribuibles generados mediante GitHub Actions, artefactos ordinarios de GitHub Actions y pushes ordinarios a `develop` con la autoría Git normal configurada por el propietario.
  - **Estrictamente prohibido:** publicar contraseñas, tokens de acceso, credenciales de Apple, certificados privados, claves privadas ADB, datos de cuentas personales, identificadores privados del dispositivo, IPs personales, rutas locales privadas, registros sin anonimizar, datos de usuario Android ni componentes cuya redistribución no esté autorizada (como el IPA oficial de origen o paquetes propietarios restringidos). Respetar siempre todas las licencias aplicables. Verificar `.gitignore` antes de cada `git add`.
- **Política permanente de control de versiones:**
  - Trabajar sobre `develop` (o ramas `feature/*` / `fix/*`), manteniendo `main` intacta.
  - Al finalizar cada fase o hito: (1) ejecutar las verificaciones correspondientes, (2) actualizar la documentación, (3) realizar los commits necesarios, (4) ejecutar `git push` a `origin/develop` (no se requiere autorización previa para pushes ordinarios a `develop`), (5) comprobar que la rama remota está sincronizada y (6) incluir el hash del commit y la confirmación del push en el informe final.
  - Prohibido realizar merges a `main`, `force push`, reescritura de historial, envío de cambios a `upstream` o publicación de releases sin autorización explícita.
