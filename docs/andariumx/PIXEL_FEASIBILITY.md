# Estudio de viabilidad y estrategias para Pixel Edition (`PIXEL_FEASIBILITY.md`)

**Leyenda de evidencias:** `[VERIFIED]`, `[INFERRED]`, `[PROPOSED]`, `[UNKNOWN]`, `[BLOCKED]`.

---

## 1. Análisis de las cuatro estrategias

### Estrategia A: Adaptar una imagen oficial de fábrica de Google Pixel 10 Pro
- **`[VERIFIED]` Particiones e incompatibilidad estructural:** Las imágenes oficiales de Pixel usan `super` con particiones dinámicas, esquema Virtual A/B, AVB (`vbmeta`), kernel modular GKI con `vendor_boot`/`vendor_dlkm` y tamaños de bloque/alineación específicos. El motor de Andarium exige estrictamente **dos discos** sin `super`, sin A/B, sin AVB, sin DLKMs y con ramdisk kernel-less (`disk-policy.json`, `android/lineage-24/README.md`).
- **`[VERIFIED]` Dependencias de kernel y Tensor G5:** Una ROM de fábrica espera el kernel de Google Tensor G5, módulos de módem Exynos 5400, Titan M2 (`StrongBox`/KeyMint hardware), Trusty TEE, GPU Imagination DXT-48-1536, cámara Pixel (`libgcam`/TPU/ISP propietario) y HALs propietarios de Tensor. Ninguno existe en Kernarium (que usa kernel UML `6.18.67`, Virtio-GPU Mesa/Venus y HALs `android.hardware.*-service.andarium`).
- **`[INFERRED]` Reutilización selectiva:** No es viable arrancar la imagen de fábrica completa, pero **sí** es viable extraer/reutilizar selectivamente APKs de apps Google/Pixel compatibles (Pixel Launcher, Wallpapers, Gboard, Fotos, etc.) y overlays/configuraciones de usuario compatibles con Android 17 arm64 sobre un sistema compatible con Virtio.

### Estrategia B: Usar una GSI genérica de Android 17 + componentes Pixel
- **`[INFERRED]` Viabilidad media-baja:** Aunque Android soporta Treble/VNDK para `system.img`, Andarium no sigue el modelo estándar de `vendor` Treble sin parches: tiene 35 rutas de parches en `frameworks/base`, `frameworks/av`, `frameworks/native`, `bionic`, `adb`, `minigbm`, `drm_hwcomposer`, `v4l2_codec2` y `system/sepolicy` (`patches/projects.tsv`).
- **`[INFERRED]` Riesgo:** Sustituir `system.img` por una GSI genérica rompería de golpe el acceso `adb` modificado (`p0011`), `oldapp` (`p0007`), la gestión de bordes/recortes (`KernariumEdges` / `p0007`), audio/AAudio (`p0028`), `zygote64_32` bajo demanda (`p0007`/`p0037`) y políticas SELinux (`p0020`), obligando a re-portar decenas de parches de marco para volver al mismo punto de partida.

### Estrategia C: Modificar el Android de Andarium (`lineage_andarium`) directamente
- **`[VERIFIED]` Base técnica garantizada:** Mantiene el kernel `6.18.67`, todos los HALs Virtio (`sensors`, `vibrator`, `gnss`, `thermal`, `camera`, `bluetooth`, `gamepad`), Mesa/Venus/KosmicKrisp, `zygote64_32` y los puentes `vsock` con iOS.
- **`[INFERRED]` Limitación operativa si se hace solo reconstruyendo `system.img`:** El `system.img` oficial usa EROFS de solo lectura y tiene su SHA-256 fijado en `UmlArm64Aot.framework`. Reconstruir toda la imagen en cada cambio pequeño requiere un builder Linux x86_64 con ~300 GB para AOSP y obliga a invalidar/regenerar AOT o distribuir imágenes de >1 GB en cada iteración.

### Estrategia D: Solución híbrida *(Recomendada)*
Combina la base Android verificada de Andarium con dos mecanismos escalonados:
1. **Capa 1 — Sistema base Andarium + Magisk systemless + overlays/módulos dinámicos (iteración rápida vía ADB):** Mantiene el `system.img` base compatible (conservando HALs, kernel, Virtio y **hasta preservando el AOT** en páginas no sustituidas mientras no se cambie `system.img`). Mediante módulo Magisk systemless (`init_boot-magisk.img`) y ADB inalámbrico se inyectan propiedades Pixel (`ro.product.*` seguras), `privapp-permissions`, GApps básicas/completas y aplicaciones Pixel auténticas sin recompilar el IPA.
2. **Capa 2 — Imagen derivada `Pixel Edition` en almacenamiento de la app (`Library/Systems/pixel-edition/`):** Cuando la experiencia requiera cambios estructurales que un overlay Magisk no resuelva limpio (p. ej. `SetupWizard` Google, reemplazos profundos en `framework-res`/SystemUI o partición `product` preintegrada), se genera una imagen `system.img` derivada (conservando los parches `p0001`–`p0037` de Andarium) y se carga de forma independiente a `Andarium Original` (y actualizable fuera del IPA tras Fase 2/3).

---

## 2. Matriz comparativa de estrategias

| Criterio | A: Imagen Pixel 10 Pro | B: GSI Android 17 | C: Modificar Android Andarium (imagen) | D: Híbrida (Base Andarium + Systemless -> Derivada) |
| --- | --- | --- | --- | --- |
| **Probabilidad de arranque** | Muy baja / Nula `[INFERRED]` | Baja–Media `[INFERRED]` | Muy alta `[VERIFIED]` | **Muy alta** `[VERIFIED]` |
| **Compatibilidad con Andarium** | Incompatible (sin HALs UML/Virtio) | Parcial (rompe parches `p0007`–`p0037`) | Total `[VERIFIED]` | **Total** `[VERIFIED]` |
| **Fidelidad al Pixel 10 Pro** | Máxima teórica (si arrancara) | Media (tras mucho trabajo) | Alta en software/UI Pixel | **Alta en software/UI Pixel** (componentes auténticos) |
| **Compatibilidad con GApps** | Nativa en origen (inviable por arranque) | Media (requiere SELinux/permisos) | Alta (requiere build AOSP/EROFS) | **Alta e incremental** (pruebas rápidas por ADB/Magisk) |
| **Rendimiento** | N/A (fallaría GPU/CPU) | Menor (sin optimizaciones `p0007`/AOT) | Alto (mantiene Venus/JIT/AOT) | **Máximo** (conserva AOT parcial en Capa 1 + Venus/JIT) |
| **Complejidad** | Extrema / inviable | Alta | Media–Alta (requiere builder AOSP) | **Progresiva** (baja al inicio, modular después) |
| **Estabilidad** | Crítica | Media–Baja | Alta | **Alta** (si falla módulo, `safe_mode` lo revierte) |
| **Compatibilidad con root** | Compleja (`init_boot` distinto) | Media | Total (Magisk v31.1 ya integrado) | **Total y nativa** (Magisk v31.1 es pilar de Capa 1) |
| **Dependencias hardware** | Tensor G5, Titan M2, Exynos, IMG GPU | Genéricas, pero sin HALs Virtio propios | Ninguna física (todo sobre Virtio UML) | **Ninguna física** (todo sobre Virtio UML) |
| **Facilidad de actualización** | Muy difícil | Media (solo `system`) | Lenta (recompilar EROFS ~1 GB) | **Muy rápida** en Capa 1 (ADB/Magisk sin tocar IPA) |
| **Necesidad de modificar kernel** | Sí (inviable sin GKI/Tensor drivers) | Probable (binder/sepolicy/hal) | No (`6.18.67` ya compatible) | **No** (`6.18.67` se reutiliza intacto) |
| **Riesgos y limitaciones** | No arranca; bloqueo total | Regresiones en audio, ADB, gráficos, bordes | Invalidación de AOT; ciclo lento de build | Dependencia de root en Capa 1; transición a Capa 2 si SELinux/ART lo exige |

## 3. Recomendación `[PROPOSED]`

Adoptar la **Estrategia D (Híbrida)**:
- **En Fases 3–4:** Arrancar **Pixel Edition** reutilizando el motor/HALs de Andarium con **Magisk systemless + overlays/propiedades/GApps** (lo que permite preservar `Andarium Original` sin duplicar >1 GB dentro del IPA inicialmente, mantener la verificación de páginas intactas de AOT y depurar/reparar por ADB inalámbrico sin reinstalar el IPA en el iPhone).
- **En Fases 5+:** Conforme crezcan las personalizaciones de sistema (SystemUI, recursos Pixel, GApps integradas en `product`), evolucionar hacia una imagen derivada dedicada en `Library/Systems/pixel-edition/` sin romper la compatibilidad con `Andarium Original`.
