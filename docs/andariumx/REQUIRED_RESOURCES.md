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
| **1** | **`Andarium-1.3-20.ipa`** (verificado localmente; para CI requiere secreto privado temporal `PREBUILT_IPA_URL`) | `1.3` (build `20`, SHA-256 `d0dfe93f82909da7b3f108f9f07d0291e7c38641b8fa7be595ee626ca5663b0e`) | `arm64` (iOS) | `.ipa` | Release oficial de `imxieyi/Kernarium` (`andarium-1.3`) ya proporcionado localmente por el usuario | Extraer en GitHub Actions los 5 frameworks precompilados (`KRuntime_Android_6_18_4K`, `MesaEGL`, `MesaGallium`, `KosmicKrisp`, `UmlArm64Aot`) y `andarium-system` sin reconstruir todo Linux/LLVM desde cero. *(Nunca subirlo a Git ni a releases públicas).* | **Obligatorio** (para la compilación rápida en Fase 2; verificado en local, pendiente solo acceso privado desde el runner CI) | **Inicio de Fase 2** (cuando se ejecute la primera build en `xcode-27`) |
| **2** | **APK oficial de Magisk** (`Magisk-v31.1.apk`) e `init_boot-magisk.img` | `v31.1` (`31100`, SHA-256 `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7`) | `arm64` / universal | `.apk` + `.img` | **Ya presentes e íntegros dentro de `Andarium-1.3-20.ipa`** (`andarium-system/root/`, `10,679,283` B y `3,874,816` B) | Activar root Magisk en perfiles de desarrollo sin pedir descarga adicional mientras se reutilice la base del IPA oficial. | **Cubierto por el IPA oficial** (no requiere nueva entrega salvo reconstrucción independiente de `root/`) | **Fase 3** |
| **3** | **Paquete GApps básicas compatibles con Android 17** | Android `17` (API 37 / `android-17.0.0_r1`), páginas 4 KiB | `arm64-v8a` | `.zip` / conjunto de `.apk` | Distribución legítima y verificada acordada con el usuario antes de descargar (p. ej. MindTheGapps Android 17 o extracción verificada) | Proveer GSF, Google Play Services, Google Play Store y `privapp-permissions` para Etapa 1 de Pixel Edition. | **Obligatorio** | **Fase 4** (integración GApps básicas) |
| **4** | **APKs auténticas de Google / Pixel** (Pixel Launcher, Gboard, Fotos, Maps, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Wallpapers) | Versiones compatibles con Android 17 | `arm64-v8a` | `.apk` / `.apkm` / `.apks` | Descarga desde Play Store dentro de Pixel Edition (tras Etapa 1) o extracción legítima aportada por el usuario | Ampliar Pixel Edition en etapas posteriores con software auténtico de Google/Pixel. | **Opcional / Progresivo** | **Fase 5** |
| **5** | **Captura de arranque / diagnóstico del Andarium 1.3 actual en tu iPhone 17 Pro Max** (memoria detectada en Ajustes/Stats de Andarium bajo SideStore gratuita y confirmación de si StikDebug JIT funciona en iOS 27.3 RC) | Andarium `1.3-20` | — | Texto / captura / bug report | App Andarium actual en tu iPhone `A3526` | Confirmar cuánta RAM máxima admite SideStore gratuita en `iOS 27.3 RC` (`1536 MiB` vs más) antes de dimensionar `Pixel Edition` + GApps. | **Muy recomendable** | **Antes de Fase 3/4** |
