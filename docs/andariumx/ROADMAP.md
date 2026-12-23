# Hoja de ruta técnica — AndariumX

El progreso de una fase a la siguiente requiere completar sus criterios de salida y contar con autorización del usuario antes de generar o instalar candidatos IPA.

## Fase 1 — Auditoría técnica exhaustiva *(Completada)*
- Auditoría de arquitectura, sistema Android 17, viabilidad Pixel, GApps, hardware virtual, compilación y riesgos en 12 documentos.

## Fase 2 — Compilación CI, identidad `AndariumX` y fundamentos multisistema *(Aprobada y cerrada)*
- Workflow manual en `xcode-27` operativo (`Release` conservando JIT/AOT/Root/ADB).
- Identidad independiente `AndariumX` (`com.andariumx.app`, `AdbKeyStore` tag propio, colas GCD).
- Pruebas físicas reales en iPhone 17 Pro Max (`A3526`, `iOS 27.3 RC`, SideStore gratuita): **PASS** (4 GiB RAM reales, JIT 58 FPS con BariStore, Magisk 31.1, perfiles y ADB LAN).

## Fase 3 — Edición Pulida: Selector, `Library/Systems/`, `Pixel Edition v0.1` y CLI Windows *(En cierre de CI)*
- Limpieza completa de marca (`InfoPlist.xcstrings` + títulos visibles + 6 idiomas).
- Selector visual de 3 sistemas (`Andarium Original`, `Pixel Edition` Capa 1, `Custom System` próximamente), visor Hardware de Referencia vs. Efectivo, motor `Library/Systems/` con SHA-256/rollback/fallback y política AOT por sistema.
- `profiles/pixel-10-pro.json`, módulo Magisk `pixel-edition/magisk-module/` con guardia anti-bootloop y `andariumx-diag`.
- Suite CLI Windows `tools/pixel-dev/andariumx_dev.py` (`build-module`, `deploy`, `doctor`, `rollback`, `logcat`, `inspect-gapps`).
- Auditoría EROFS solo lectura (`GAPPS_INTEGRATION_BLUEPRINT.md`) y plano de hardware virtual (`VIRTUAL_HARDWARE_BLUEPRINT.md`).
- **Salida:** CI `full` verde + único IPA candidato de Fase 3 + prueba física agrupada en iPhone.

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
