# Recursos externos requeridos (`REQUIRED_RESOURCES.md`)

**Leyenda:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.  
Política aplicable: [`RESOURCE_POLICY.md`](RESOURCE_POLICY.md). **No se descargan ni reconstruyen imágenes alternativas sin autorización del usuario.**

---

## 1. Datos de entorno ya recibidos y confirmados (Fase 1) `[VERIFIED]`

- **Equipo de desarrollo:** Windows.
- **Dispositivo de pruebas:** iPhone 17 Pro Max (modelo `A3526`), `iOS 27.3 RC`.
- **Sideloading y firma:** SideStore con cuenta de Apple **gratuita**.
- **Repositorio GitHub:** Público (`asclepiotwo/AndariumX`).
- **Autorización de base precompilada:** Autorizado el uso de `Andarium-1.3-20.ipa` local (sin subirlo ni redistribuirlo en Git).

## 2. Recursos requeridos del usuario (agrupados por momento de necesidad)

| # | Nombre exacto | Versión requerida | Arquitectura | Formato | Procedencia recomendada | Finalidad | Obligatoriedad | Momento necesario |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **1** | **`Andarium-1.3-20.ipa`** (enlace privado temporal o vía secreto `PREBUILT_IPA_URL` para CI) | `1.3` (build `20`) | `arm64` (iOS) | `.ipa` | Release oficial de `imxieyi/Kernarium` (`andarium-1.3`) ya poseído localmente por el usuario | Extraer en GitHub Actions los frameworks precompilados (`KRuntime_Android_6_18_4K`, `MesaEGL`, `MesaGallium`, `KosmicKrisp`, `UmlArm64Aot`) y `andarium-system` sin reconstruir todo Linux/LLVM desde cero. *(Nota: nunca subirlo a Git ni a releases públicas).* | **Obligatorio** (para la compilación rápida en Fase 2) | **Inicio de Fase 2** (cuando se ejecute la primera build en `xcode-27`) |
| **2** | **APK oficial de Magisk** (`Magisk-v31.1.apk`) | `v31.1` (`31100`, SHA-256 `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7`) | `arm64` / universal | `.apk` | Releases oficiales de Magisk (`topjohnwu/Magisk`) | Verificar/instalar el gestor Magisk si no se reutiliza el contenido en `andarium-system/root/` del IPA oficial. | **Opcional** si ya viene íntegro dentro de `Andarium-1.3-20.ipa`; **Obligatorio** si se regenera `root/` | **Fase 3** (activación de root en Pixel Edition) |
| **3** | **Paquete GApps básicas compatibles con Android 17** | Android `17` (API 37 / `android-17.0.0_r1`), páginas 4 KiB | `arm64-v8a` | `.zip` / conjunto de `.apk` | Distribución legítima y verificada acordada con el usuario antes de descargar (p. ej. MindTheGapps Android 17 o extracción verificada) | Proveer GSF, Google Play Services, Google Play Store y `privapp-permissions` para Etapa 1 de Pixel Edition. | **Obligatorio** | **Fase 4** (integración GApps básicas) |
| **4** | **APKs auténticas de Google / Pixel** (Pixel Launcher, Gboard, Fotos, Maps, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Wallpapers) | Versiones compatibles con Android 17 | `arm64-v8a` | `.apk` / `.apkm` / `.apks` | Descarga desde Play Store dentro de Pixel Edition (tras Etapa 1) o extracción legítima aportada por el usuario | Ampliar Pixel Edition en etapas posteriores con software auténtico de Google/Pixel. | **Opcional / Progresivo** | **Fase 5** |
| **5** | **Captura de arranque / diagnóstico del Andarium 1.3 actual en tu iPhone 17 Pro Max** (memoria detectada en Ajustes/Stats de Andarium bajo SideStore gratuita y confirmación de si StikDebug JIT funciona en iOS 27.3 RC) | Andarium `1.3-20` | — | Texto / captura / bug report | App Andarium actual en tu iPhone `A3526` | Confirmar cuánta RAM máxima admite SideStore gratuita en `iOS 27.3 RC` (`1536 MiB` vs más) antes de dimensionar `Pixel Edition` + GApps. | **Muy recomendable** | **Antes de Fase 3/4** |
