# Reglas permanentes de trabajo para agentes (AndariumX)

Este archivo define las normas obligatorias para cualquier agente de IA que trabaje en AndariumX. Complementa —y no reemplaza— las reglas técnicas y de arquitectura del [`AGENTS.md` raíz](../../AGENTS.md) del repositorio original.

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

- **Comunicación y documentación:** español.
- **Código, comandos, commits e identificadores técnicos:** inglés (respetando la interfaz iOS en español y conservando los idiomas originales de Andarium cuando sea posible).
- **Rigor factual:** distinguir siempre entre **hechos verificados** en el código/documentación y **hipótesis o propuestas**. No inventar salidas de pruebas, hashes, versiones ni especificaciones.

## 4. Política de alcance, recursos y privacidad

- **No avanzar sin autorización:** no comenzar fases posteriores, no generar ni publicar IPAs y no ejecutar compilaciones costosas sin aprobación explícita del usuario.
- **Recursos auténticos:** seguir estrictamente [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md). Solicitar al usuario cualquier binario, ROM, firmware, GApps, APK o captura necesaria; nunca descargar propietarios automáticamente ni fabricar sustitutos ficticios.
- **Conservación de upstream:** no eliminar funcionalidades ni código original de Andarium/Kernarium; mantener el historial intacto y evitar conflictos innecesarios con `upstream`.
- **No subir artefactos sensibles ni binarios grandes a Git:** verificar `.gitignore` antes de hacer `git add`. Nunca subir IPAs, imágenes Android, GApps, APKs, certificados, claves, contraseñas, tokens ni rutas personales.
- **Git limpio:** trabajar sobre `develop` (o ramas `feature/*` / `fix/*`), sin `force push`, sin reescribir historial y sin enviar cambios a `upstream`.
