# Visión del proyecto — AndariumX

## Propósito

**AndariumX** es una ampliación avanzada de **Andarium** (basado en el motor **Kernarium**) diseñada para ejecutar múltiples sistemas operativos Android de forma local en iPhone e iPadOS, sin jailbreak, sin servidores de streaming y sin depender de un ordenador durante el uso cotidiano.

## Objetivo principal

Ofrecer una experiencia lo más cercana posible a un **Google Pixel 10 Pro** real (**Pixel Edition**) dentro de un iPhone, conservando simultáneamente el sistema **Andarium OS** original (LineageOS 24 / Android 17) como base intacta de referencia, diagnóstico y recuperación.

Esto implica ir mucho más allá de instalar un launcher superficial:

- Reproducir de forma progresiva y técnicamente viable la experiencia de software, aplicaciones auténticas de Google, servicios del sistema, configuración y perfil virtual de dispositivo.
- Priorizar siempre componentes originales compatibles y proporcionados legítimamente frente a recreaciones artificiales o imitaciones.
- Mantener al procesador Apple ejecutando el trabajo real mediante Kernarium (sin emular físicamente cada bloque de silicio del Tensor G5 ni falsificar certificados/atestaciones de seguridad).

## Pilares no negociables

1. **Identidad independiente:** AndariumX (`com.andariumx.app`) debe coexistir en el mismo iPhone junto al Andarium oficial sin sobrescribir la app ni mezclar datos, perfiles o máquinas virtuales.
2. **Conservación total de Andarium:** conservar controles físicos/virtuales, perfiles, instantáneas, configuración de recursos, aceleración gráfica Metal/Vulkan, AOT, JIT/StikDebug, Magisk/root, ADB y puentes iOS.
3. **Tres categorías de sistemas con perfiles aislados:**
   - **Andarium OS** (original intacto).
   - **Pixel Edition** (foco principal del desarrollo inicial).
   - **Sistemas personalizados** (soporte arquitectónico previsto desde el inicio, implementación diferida).
4. **Desarrollo desde Windows con GitHub Actions:** evitar la necesidad de un Mac local aprovechando runners Apple Silicon en la nube (`xcode-27`) cuando se autorice la compilación, manteniendo las pruebas unitarias y de estructura ejecutables de forma ligera.
5. **Mínimas reinstalaciones en el iPhone:** validar exhaustivamente antes de generar un IPA candidato y priorizar correcciones dentro de Android vía ADB inalámbrico o Magisk.

## Orden general de prioridades

1. Comprender Andarium y Kernarium.
2. Preservar el sistema original (Andarium OS).
3. Diseñar la gestión de múltiples sistemas.
4. Implementar perfiles independientes aislados por sistema.
5. Conseguir que Pixel Edition arranque con estabilidad.
6. Mantener controles y funciones esenciales de Andarium.
7. Facilitar administración y diagnóstico mediante ADB.
8. Incorporar root (Magisk) cuando sea necesario para configuración/GApps.
9. Integrar GApps básicas y cuenta Google si es compatible.
10. Corregir errores y estabilizar el sistema.
11. Ampliar progresivamente la experiencia Pixel.
12. Incorporar GApps completas.
13. Ampliar el hardware virtual y estudiar biometría.
14. Incorporar importación de sistemas personalizados.
