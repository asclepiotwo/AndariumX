# Origen upstream y gestión de Git — AndariumX

## Repositorio original y versión base

- **Repositorio upstream:** `https://github.com/imxieyi/Kernarium`
- **Fork principal (origin):** `https://github.com/asclepiotwo/AndariumX`
- **Versión inicial de referencia:** **Andarium 1.3**, build **20** (publicada el `2026-12-15` según [`../../sideload/source.json`](../../sideload/source.json)).

### Commits e identificadores verificados

| Referencia | Commit / Valor | Descripción |
| --- | --- | --- |
| Release `Andarium 1.3` (build 20) | `7c5d3382c` | Commit en el que `sideload/source.json` registra la versión `1.3` (`buildVersion: "20"`). No existen tags Git en el fork local. |
| Último commit upstream en `main` | `25a7873c4` | Merge PR #138 (`andarium/arabic-localization`), que incorpora localización árabe y pruebas RTL sobre la base 1.3. |
| `HEAD` original del fork en `main` | `44ad76c2b` | Limpieza de prueba inicial del fork (`Remove testgit.md`) sobre `25a7873c4`. |
| Rama de desarrollo de AndariumX | `develop` | Creada a partir de `44ad76c2b`. |

### Artefactos aceptados en la base upstream

Según los archivos `.env` rastreados en el árbol actual:

- **Release Android aceptado:** `20261214-los24-r39` (Android 17, `lineage-24-mainline-6.18-4k`, variante `user`, esquema 8) en [`../../android/lineage-24/metadata/accepted-release.env`](../../android/lineage-24/metadata/accepted-release.env).
- **Kernel Android aceptado:** `20261213-k61867r2-android-arm64` (`6.18.67-gc7cdb70f3102`, página 4096 B, ABI versión `30`, fingerprint `0xaa85df28ff16d6b5`) en [`../../kernel/mainline-6.18/artifacts/accepted-android-4k.env`](../../kernel/mainline-6.18/artifacts/accepted-android-4k.env).
- **AOT aceptado:** versión de blob `5`, `LINEAGE24_ACCEPTED_AOT_ARCHIVES='yes'` en [`../../android/lineage-24/metadata/accepted-aot.env`](../../android/lineage-24/metadata/accepted-aot.env).
- **Pin de Magisk:** `v31.1` (`31100`, SHA-256 `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7`, tamaño `10679283` B) en [`../../android/lineage-24/metadata/magisk.env`](../../android/lineage-24/metadata/magisk.env).

> **Nota sobre versión posterior:** En el historial del fork no hay una versión publicada posterior a Andarium 1.3 build 20 (`7c5d3382c`), salvo los commits de localización árabe hasta `25a7873c4`. Mantener `develop` sobre esta base y consultar antes de actualizar contra nuevos commits de `upstream`.

## Organización de ramas y remotes

- **Remotes:**
  - `origin`: `https://github.com/asclepiotwo/AndariumX.git` (fetch y push).
  - `upstream`: `https://github.com/imxieyi/Kernarium.git` (solo fetch; push deshabilitado con `DISABLE`).
- **Ramas:**
  - `main`: refleja versiones estables y verificadas (actualmente intacta en `44ad76c2b`). No desarrollar directamente en `main`.
  - `develop`: rama principal de desarrollo de AndariumX.
  - `feature/*`: funcionalidades independientes cuando proceda.
  - `fix/*`: correcciones aisladas cuando proceda.

## Estrategia de actualización desde `upstream`

> **Autoridad:** El repositorio original (`imxieyi/Kernarium`) es únicamente una referencia técnica y posible fuente de mejoras, **no** una autoridad sobre las decisiones de AndariumX (véase [ADR-006](DECISIONS.md#adr-006-jerarqu%C3%ADa-de-autoridad-independencia-del-proyecto-y-precedencia-sobre-upstream)).

1. Ejecutar `git fetch upstream` para inspeccionar nuevos commits sin mezclarlos automáticamente.
2. Evaluar compatibilidad de cambios en Kernarium, Android, `AndariumCore` y `GuestHost` frente a los objetivos de AndariumX.
3. Integrar de forma selectiva mediante ramas temporales (`merge` controlado hacia `develop`, nunca `rebase` de commits ya compartidos ni `force push`) garantizando que ninguna actualización de `upstream` sobrescriba las instrucciones, decisiones, funcionalidades ni identidad de AndariumX sin revisión previa explícita.
4. No enviar nunca commits ni pull requests automáticos hacia `upstream`.
