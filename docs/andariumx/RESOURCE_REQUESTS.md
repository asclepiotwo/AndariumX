# Registro de solicitudes de recursos — AndariumX

> **Nota:** El inventario detallado de Fase 1+ con los 8 campos completos se mantiene en [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md). Este archivo resume el seguimiento de estado.

## 1. Respuestas recibidas del usuario (cierre Fase 0 / inicio Fase 1)

- **REQ-RES-02 (Entorno real):** **Recibido** — Windows (host), iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`), SideStore con cuenta Apple gratuita.
- **REQ-RES-03 (GitHub Actions):** **Recibido** — Repositorio público (`asclepiotwo/AndariumX`), autorizado preparar workflow `workflow_dispatch` en `xcode-27`.
- **REQ-RES-01 (`Andarium-1.3-20.ipa`):** **Resuelto y verificado en CI** — Validado tamaño (`1,274,099,672` B) y SHA-256 (`d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`) automáticamente en las ejecuciones `50550665138` y `50552497900` desde la URL pública oficial. No requiere `PREBUILT_IPA_URL`.
- **Pendiente de prueba física (cierre Fase 2):** Instalación del IPA `AndariumX-Release-1.3-20-4548dcb3e-unsigned.ipa` (`andariumx-ipa-Release-9`) en el iPhone 17 Pro Max (`A3526`) y reporte de RAM máxima / JIT / funcionalidades base.

## 2. Recursos futuros pendientes (Fases 3–5)

Consultar la tabla completa en [`REQUIRED_RESOURCES.md`](REQUIRED_RESOURCES.md):
- Captura de memoria/JIT real de Andarium 1.3 en iPhone `A3526` bajo SideStore gratuita (recomendada antes de Fase 3/4).
- `Magisk-v31.1.apk` (Fase 3, opcional si se reutiliza el de `Andarium-1.3-20.ipa`).
- Paquete GApps básicas compatibles con Android 17 `arm64-v8a` (Fase 4).
- APKs auténticas de Google / Pixel (Fase 5).
