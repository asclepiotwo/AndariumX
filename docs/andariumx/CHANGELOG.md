# Historial de cambios — AndariumX

Formato basado en [Keep a Changelog](https://keepachangelog.com/).  
Versión upstream de referencia: **Andarium 1.3 (build 20)** (`7c5d3382c` / `25a7873c4` / `44ad76c2b`).

## [Unreleased]

### Changed
- Aclaración formal de autoridad, jerarquía de instrucciones (5 niveles) e independencia técnica de **AndariumX** respecto a `upstream` en [`AGENTS.md`](../../AGENTS.md), [`docs/andariumx/AGENTS.md`](AGENTS.md), [`UPSTREAM.md`](UPSTREAM.md) y [ADR-006](DECISIONS.md).

### Added
- Inicialización del proyecto **AndariumX** sobre la rama `develop` (sin modificar `main` ni código funcional upstream).
- Creación de los 16 documentos de documentación persistente en [`docs/andariumx/`](README.md).
- Configuración del remote `upstream` (`https://github.com/imxieyi/Kernarium.git`, push deshabilitado) y actualización de [`.gitignore`](../../.gitignore) para excluir paquetes (`.ipa`, `.apk`, `.apks`, `.xapk`, `.apkm`, `.kern/`), secretos/certificados y directorios locales de artefactos externos.
- Puntero mínimo en [`AGENTS.md`](../../AGENTS.md) hacia [`docs/andariumx/AGENTS.md`](AGENTS.md).
