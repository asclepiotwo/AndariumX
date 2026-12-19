# Requisitos — AndariumX

Clasificación de requisitos en **Obligatorios** (condición indispensable del proyecto), **Recomendados** (prácticas y objetivos de diseño prioritarios) y **Objetivos futuros** (previstos en la arquitectura pero diferidos).

## 1. Requisitos obligatorios

### Identidad iOS independiente y coexistencia
- **REQ-ID-01:** Nombre visible de la aplicación: `AndariumX`.
- **REQ-ID-02:** Bundle Identifier estable propuesto: `com.andariumx.app` (y sufijos propios si hubiera configuraciones derivadas, sin colisionar con `com.imxieyi.andarium`).
- **REQ-ID-03:** Coexistencia completa con Andarium oficial en el mismo iPhone: datos, perfiles, claves Keychain de ADB, cachés de shaders y registros totalmente separados.
- **REQ-ID-04:** Adaptar todas las dependencias del identificador de paquete (Xcode project, `Info.plist`, etiquetas de Keychain, colas, URL schemes, App Intents/Spotlight, integración con StikDebug/JIT y herramientas de sideloading como SideStore/AltStore), sin asumir que cambiar `CFBundleIdentifier` baste.
- **REQ-ID-05:** Conservar un Bundle Identifier estable entre actualizaciones de AndariumX para no perder datos del usuario.

### Sistemas operativos y aislamiento
- **REQ-SYS-01:** Admitir en la arquitectura tres categorías: `Andarium OS`, `Pixel Edition` y `Sistemas personalizados` (este último sin implementar todavía).
- **REQ-SYS-02:** Solo un sistema y un perfil pueden ejecutarse simultáneamente en el proceso (restricción estructural de Kernarium).
- **REQ-SYS-03:** `Andarium OS` debe conservar su imagen LineageOS 24 y todas sus funcionalidades originales sin degradación por cambios de `Pixel Edition`.
- **REQ-SYS-04:** Cada perfil de cada sistema debe mantener aislados sus archivos, apps, cuentas, configuración, datos persistentes, identidad de instalación, instantáneas, estado de VM y configuración de recursos. Cambiar de sistema o perfil no puede dañar ni borrar a los demás.

### Experiencia y referencia Pixel 10 Pro
- **REQ-PIX-01:** Tomar el Google Pixel 10 Pro (Android 17, Tensor G5, ARM64, referencia 16 GB RAM, 1280×2856, 120 Hz, 4870 mAh) como perfil de referencia, separándolo estrictamente de la memoria y recursos reales disponibles en el iPhone.
- **REQ-PIX-02:** No reservar 16 GB de RAM si el dispositivo iOS no los tiene, ni anunciar instrucciones/componentes físicos inexistentes si rompen controladores o estabilidad.
- **REQ-PIX-03:** Prohibido falsificar atestaciones criptográficas de seguridad, Play Integrity / hardware attestation o certificados biométricos ante servicios externos.
- **REQ-PIX-04:** Integrar GApps de forma progresiva con componentes auténticos compatibles proporcionados por el usuario, sin sustituir apps propietarias de Google por imitaciones presentadas como originales.

### Conservación, Root y ADB
- **REQ-CON-01:** Conservar funcionalidades originales de Andarium: botones laterales/inicio/retroceso/volumen/encendido, configuración, instalación de APK/APKS/XAPK/APKM, importación/exportación de archivos, perfiles, instantáneas, RAM/CPU/almacenamiento/resolución, GPU/Metal/Vulkan, AOT, JIT/StikDebug, root/Magisk, ADB y ADB por red, redirección de puertos, cámara, micrófono, audio, ubicación, sensores, vibración, PiP, audio en segundo plano, portapapeles, integración iOS/Atajos/Siri.
- **REQ-ROOT-01:** Conservar el soporte original de Magisk en `Andarium OS` e incorporar root en `Pixel Edition` cuando sea técnicamente viable y útil para reparar/configurar GApps (manteniendo modificaciones identificadas y reversibles).
- **REQ-ADB-01:** Mantener la autenticación ADB intacta (autorización explícita del ordenador, restricción a red local autorizada, indicador visual, posibilidad de desactivar, sin exposición directa a internet). Priorizar diagnóstico y reparación vía ADB antes de reconstruir otro IPA.

### Idioma, compilación y política de repositorio
- **REQ-LANG-01:** Interfaz en español conservando los idiomas originales de Andarium (inglés, chino simplificado, chino tradicional, japonés, español, árabe). Documentación y comunicación en español; código, comandos e identificadores técnicos en inglés.
- **REQ-CI-01:** Entorno principal en Windows sin Mac local; compilar mediante GitHub Actions (runner de referencia `xcode-27`) con ejecución manual (`workflow_dispatch`) sin secretos ni binarios propietarios en el repo o artefactos públicos.
- **REQ-POL-01:** Cumplir estrictamente la política de recursos auténticos ([`RESOURCE_POLICY.md`](RESOURCE_POLICY.md)), licencias GPL-2.0-or-later / Apache-2.0 y reglas de privacidad.

## 2. Requisitos recomendados

- **REC-01:** Reutilizar la infraestructura existente de perfiles (`VirtualMachines.swift` y `Library/Guests/<id>/`) en lugar de construir un gestor paralelo desde cero.
- **REC-02:** Reproducir primero una compilación limpia de `Andarium` original en GitHub Actions antes de introducir cambios funcionales o el cambio de identidad a `AndariumX`.
- **REC-03:** En perfiles de desarrollo de `Pixel Edition`, habilitar la depuración Android desde los primeros arranques y ofrecer ADB por red bajo autorización explícita del usuario.
- **REC-04:** Separar en CI las cachés y pasos de construcción del sistema Android, los frameworks de Kernarium y la app iOS para no recompilar todo en cada cambio.
- **REC-05:** Agrupar pruebas físicas en iPhone en sesiones completas tras superar validaciones automatizadas en host/CI.

## 3. Objetivos futuros

- **FUT-01:** Importación de sistemas Android personalizados compatibles proporcionados por el usuario (gestión de imágenes externas, validación de particiones/ABI y perfiles dedicados).
- **FUT-02:** Integración completa de la suite de aplicaciones Google compatibles (Fotos, Maps, Gboard, Gemini, Contactos, Calendario, Chrome, YouTube, Mensajes, Teléfono, Cámara, personalización y setup inicial).
- **FUT-03:** Ampliación progresiva del hardware virtual (sensores adicionales, telefonía/SIM virtual, NFC/UWB simulados para pruebas cuando tenga sentido) y estudio de sensor de huella virtual / puente separado con Face ID o Touch ID sin suplantar seguridad criptográfica.
