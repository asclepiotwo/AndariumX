# Registro de solicitudes de recursos — AndariumX

> **Nota:** El inventario detallado de Fase 1+ con los 8 campos completos se mantiene en [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md). Este archivo resume el seguimiento de estado.

## 1. Respuestas recibidas del usuario (cierre Fase 0 / inicio Fase 1)

- **REQ-RES-02 (Entorno real):** **Recibido** — Windows (host), iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`), SideStore con cuenta Apple gratuita.
- **REQ-RES-03 (GitHub Actions):** **Recibido** — Repositorio público (`asclepiotwo/AndariumX`), autorizado preparar workflow `workflow_dispatch` en `xcode-27`.
- **REQ-RES-01 (`Andarium-1.3-20.ipa`):** **Autorizado** — El propietario dispone del IPA localmente y autoriza reutilizar sus componentes precompilados sin subirlo a Git. **Pendiente de entrega privada temporal** (p. ej. `PREBUILT_IPA_URL` en GitHub Secrets) para ejecutar la primera build en Fase 2.

## 2. Recursos futuros pendientes (Fases 3–5)

Consultar la tabla completa en [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md):
- Captura de memoria/JIT real de Andarium 1.3 en iPhone `A3526` bajo SideStore gratuita (recomendada antes de Fase 3/4).
- `Magisk-v31.1.apk` (Fase 3, opcional si se reutiliza el de `Andarium-1.3-20.ipa`).
- Paquete GApps básicas compatibles con Android 17 `arm64-v8a` (Fase 4).
- APKs auténticas de Google / Pixel (Fase 5).
