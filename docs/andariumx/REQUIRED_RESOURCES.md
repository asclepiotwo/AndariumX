# Recursos externos requeridos (`REQUIRED_RESOURCES.md`)

**Leyenda:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.  
Política aplicable: [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md). **No se descargan ni reconstruyen imágenes alternativas sin autorización del usuario.**

---

## 1. Datos de entorno ya recibidos y confirmados (Fase 1) `[VERIFIED]`

- **Equipo de desarrollo:** Windows.
- **Dispositivo de pruebas:** iPhone 17 Pro Max (modelo `A3526`), `iOS 27.3 RC`.
- **Sideloading y firma:** SideStore con cuenta de Apple **gratuita**.
- **Repositorio GitHub:** Público (`asclepiotwo/AndariumX`).
- **Autorización de base precompilada:** Inspeccionado y verificado localmente `Andarium-1.3-20.ipa` (`1,274,099,672` bytes, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`; sin subirlo ni redistribuirlo en Git).

## 2. Recursos requeridos del usuario (agrupados por momento de necesidad)

| # | Nombre exacto | Versión requerida | Arquitectura | Formato | Procedencia recomendada | Finalidad | Obligatoriedad | Momento necesario |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **1** | **`Andarium-1.3-20.ipa`** (descarga directa en CI desde URL oficial pública + override opcional `PREBUILT_IPA_URL`) | `1.3` (build `20`, `1,274,099,672` B, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`) | `arm64` (iOS) | `.ipa` | Release oficial pública `https://github.com/imxieyi/Kernarium/releases/download/andarium-1.3/Andarium-1.3-20.ipa` (verificada también con la copia local del usuario) | Extraer en GitHub Actions los 5 frameworks precompilados (`KRuntime_Android_6_18_4K`, `MesaEGL`, `MesaGallium`, `KosmicKrisp`, `UmlArm64Aot`) y `andarium-system` verificando tamaño y SHA-256 antes de extraer. | **Verificado en CI** (`50550665138`, `50552497900`) | **Fase 2 (completado en CI)** |
| **2** | **APK oficial de Magisk** (`Magisk-v31.1.apk`) e `init_boot-magisk.img` | `v31.1` (`31100`, SHA-256 `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7`) | `arm64` / universal | `.apk` + `.img` | **Ya presentes e íntegros dentro de `Andarium-1.3-20.ipa`** (`andarium-system/root/`, `10,679,283` B y `3,874,816` B) | Activar root Magisk en perfiles de desarrollo (**verificado en Fase 2 sobre Termux**). | **Resuelto y verificado** | **Fase 2 / Fase 3** |
| **3** | **Paquete GApps básicas compatibles con Android 17** (`MindTheGapps-17.0.0-arm64-<fecha>.zip` o `NikGapps-core-arm64-17-<fecha>-signed.zip`) | Android `17` (API 37, `CP2A.260605.016`), páginas 4 KiB | `arm64-v8a` | `.zip` | [`github.com/MindTheGapps/17.0.0-arm64`](https://github.com/MindTheGapps/17.0.0-arm64) (`wiki.lineageos.org/gapps`) o [`sourceforge.net/projects/nikgapps/files/Releases/Android-17/`](https://sourceforge.net/projects/nikgapps/files/Releases/Android-17/) | Proveer GSF, Google Play Services, Google Play Store y `privapp-permissions` bajo `SELinux enforcing` (4 GiB RAM confirmados). Ver [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md). | **Obligatorio** | **Fase 4** (pre-validar con `andariumx_dev.py inspect-gapps`) |
| **4** | **APKs auténticas de Google / Pixel** (Pixel Launcher, Gboard, Fotos, Maps, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Wallpapers) | Versiones compatibles con Android 17 | `arm64-v8a` | `.apk` / `.apkm` / `.apks` | Descarga desde Play Store dentro de Pixel Edition (tras Etapa 1) o extracción legítima aportada por el usuario | Ampliar Pixel Edition en etapas posteriores con software auténtico de Google/Pixel. | **Opcional / Progresivo** | **Fase 5** |
| **5** | **Captura de arranque / diagnóstico del Andarium 1.3 actual en tu iPhone 17 Pro Max** | Andarium `1.3-20` | — | Datos reales | Pruebas físicas de Fase 2 | **Completado:** confirmados **4 GiB RAM reales**, JIT **58 FPS** con BariStore, Magisk 31.1 y ADB por red local. | **Resuelto y verificado** | **Cierre Fase 2** |
