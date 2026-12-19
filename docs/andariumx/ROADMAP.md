# Hoja de ruta técnica — AndariumX

El progreso de una fase a la siguiente requiere completar sus criterios de salida y contar con autorización del usuario antes de generar o instalar candidatos IPA.

## Fase 0 — Inicialización y comprensión *(Actual)*
- Verificar repositorio, remotes (`origin`/`upstream`) y rama `develop`.
- Auditar arquitectura original, perfiles, bundle ID y requisitos de build.
- Crear los 16 documentos de memoria persistente y actualizar `.gitignore`.
- **Salida:** Informe de inicialización aprobado por el usuario.

## Fase 1 — Compilación reproducible e identidad AndariumX
- Validar cómo aportar los artefactos aceptados (kernel `android-6.18`, rootfs `20261214-los24-r39`, AOT o equivalentes) en el entorno CI sin subir binarios propietarios a Git.
- Configurar workflow manual (`workflow_dispatch`) en GitHub Actions con `runs-on: xcode-27` y caché de dependencias.
- **Hito 1A:** Reproducir una compilación limpia de `Andarium` original (sin firmar, lista para sideloading) y validar pruebas de host/estilo.
- **Hito 1B:** Aplicar identidad independiente `AndariumX` (`com.andariumx.app`, `AdbKeyStore` tag propio, etiquetas GCD, icono/nombre visible) y verificar coexistencia en una **única sesión de prueba** en el iPhone junto a Andarium oficial.

## Fase 2 — Arquitectura multi-sistema y perfiles aislados
- Extender `AndariumCore` para asociar cada perfil (`VirtualMachine`) a un `systemID` inmutable y mostrar el selector de sistemas (`Andarium OS` / `Pixel Edition`, dejando el tipo extensible para futuros sistemas personalizados).
- Adaptar empaquetado/carga de imágenes del bundle para soportar múltiples directorios de sistema sin romper `Andarium OS`.
- Cubrir la lógica de aislamiento y migración de perfiles con pruebas unitarias en `AndariumCore`.

## Fase 3 — Primer arranque de Pixel Edition + ADB + Root
- Preparar la imagen inicial derivada de `Pixel Edition` manteniendo intacto `Andarium OS` y las funciones esenciales de Andarium.
- Configurar arranque con depuración Android/ADB habilitada en perfiles de desarrollo (manteniendo autenticación ADB) y validar viabilidad de `root`/Magisk en `Pixel Edition`.
- Validar discos (`system.img`, `partition-layout.json`, `data.img`) antes de empaquetar IPA y probar arranque real en iPhone recopilando `logcat` por ADB.

## Fase 4 — GApps básicas y estabilización
- Con recursos auténticos aportados/autorizados por el usuario, integrar Etapa 1 (GSF, Play Services, Play Store, `privapp-permissions`, SELinux).
- Ajustar por ADB/Magisk antes de reconstruir el IPA siempre que sea posible.
- Estabilizar arranque, red, notificaciones, Play Store y acceso a cuenta Google si es compatible.

## Fase 5 — Experiencia Pixel ampliada y GApps completas
- Incorporar progresivamente aplicaciones auténticas de Google (Pixel Launcher, Gboard, Fotos, Maps, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Cámara si es compatible).
- Ajustar identidad visual/software y perfil de dispositivo de referencia (1280×2856, 120 Hz, idioma español) sin romper controladores ni falsear atestación.

## Fase 6 — Hardware virtual y biometría
- Investigar y ampliar capacidades virtuales seguras (sensores adicionales, perfiles térmicos/batería, evaluación de huella virtual para pruebas y posible puente separado con Face ID / Touch ID sin falsificar seguridad criptográfica).

## Fase 7 — Sistemas personalizados (Diferida)
- Diseñar e implementar la importación de imágenes Android externas compatibles proporcionadas por el usuario (`Library/Systems/`), validación estricta de particiones/ABI y creación de perfiles asociados.
