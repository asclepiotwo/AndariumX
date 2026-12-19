# Registro de solicitudes de recursos — AndariumX

Estado de los recursos externos necesarios por fase. Siguiendo [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md), ningún recurso propietario se descargará sin confirmación previa del usuario.

## 1. Solicitados / requeridos para iniciar la Fase 1

> **Objetivo de Fase 1:** Reproducir una compilación funcional en GitHub Actions (`xcode-27`) e implementar la identidad independiente `AndariumX` (`com.andariumx.app`).

| ID | Recurso / Dato | Especificación | Formato | Finalidad y motivo | Compatibilidad | Fuente recomendada | Prioridad | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **REQ-RES-01** | IPA oficial de referencia `Andarium-1.3-20.ipa` | Versión `1.3` (build `20`) | `.ipa` | Extraer/verificar los artefactos binarios precompilados aceptados (`guest/system.img`, kernel/frameworks si aplica, AOT) o confirmar si prefieres compilarlos desde origen en CI; el repo Git no incluye los binarios pesados del guest (`accepted-release.env`: `20261214-los24-r39`). | Oficial `com.imxieyi.andarium` v1.3 build 20 | Release oficial en `https://github.com/imxieyi/Kernarium/releases/tag/andarium-1.3` | **Obligatorio** (salvo que se decida compilar kernel/AOSP desde cero en Linux) | **Pendiente de confirmación/entrega** |
| **REQ-RES-02** | Perfil del dispositivo y método de sideloading del usuario | Modelo de iPhone, versión exacta de iOS, herramienta (SideStore / AltStore), tipo de cuenta Apple (gratuita o de pago) | Información textual | Determinar límites reales de RAM/entitlements (`increased-memory-limit`, `extended-virtual-addressing`), soporte de JIT (StikDebug) y requisitos del IPA generado por GitHub Actions. | iOS 26.0+ / iOS 27 | Datos del propio dispositivo del usuario | **Obligatorio** | **Pendiente** |
| **REQ-RES-03** | Disponibilidad y permisos de GitHub Actions en el fork | Confirmación de cuenta/plan GitHub para ejecutar runner `xcode-27` en `asclepiotwo/AndariumX` | Configuración de repositorio | Validar si el fork es público o privado (afecta al consumo gratuito vs facturado de minutos macOS Apple Silicon) antes de lanzar el primer workflow. | GitHub Actions (`xcode-27`) | Configuración de `github.com/asclepiotwo/AndariumX` | **Obligatorio** | **Pendiente** |

## 2. Recursos previstos para fases posteriores (NO solicitados todavía)

Se documentan aquí para planificación; **no es necesario aportarlos hasta entrar en su fase correspondiente**:

| ID | Recurso | Versión / Especificación | Arquitectura / Formato | Fase prevista | Fuente / Notas |
| --- | --- | --- | --- | --- | --- |
| **REQ-RES-04** | APK oficial de Magisk | `v31.1` (`31100`), SHA-256 `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7` (fijado en `android/lineage-24/metadata/magisk.env`) | `.apk` (arm64/universal) | Fase 3 | Releases oficiales de Magisk (solo si se construye imagen root derivada fuera del IPA oficial). |
| **REQ-RES-05** | Paquete GApps básicas compatibles con Android 17 | Compatible con Android 17 (API 37 / `android-17.0.0_r1`), páginas 4 KiB | `arm64-v8a` / `.zip` | Fase 4 | Paquete legítimo seleccionado/autorizado con el usuario (p. ej. MindTheGapps u otra distribución compatible con Android 17). |
| **REQ-RES-06** | APKs / componentes auténticos de Google Pixel (Fotos, Maps, Gboard, Gemini, Pixel Launcher, etc.) | Versiones arm64 compatibles con Android 17 | `arm64-v8a` / `.apk` o `.apkm` | Fase 5 | Extraídos o proporcionados legítimamente por el usuario (por ejemplo desde dispositivo Pixel propio o Play Store tras Etapa 1). |
| **REQ-RES-07** | Registros `logcat`, bug reports y capturas reales | Generados durante pruebas en iPhone | `.txt` / `.zip` / `.png` | Fases 1–6 | Generados desde el iPhone del usuario en sesiones de prueba agrupadas. |
