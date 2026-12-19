# Política de recursos auténticos — AndariumX

Este documento es de cumplimiento obligatorio para cualquier agente o colaborador.

## 1. Principio fundamental

El usuario proporcionará los recursos, imágenes, paquetes y artefactos legítimos necesarios para el desarrollo.

**Está estrictamente prohibido:**
1. Descargar automáticamente imágenes Android alternativas, ROMs, firmware, paquetes GApps ni componentes propietarios de Google sin autorización explícita del usuario.
2. Inventar o fabricar sustitutos artificiales (por ejemplo, reconstruir una ROM distinta y presentarla como imagen oficial, crear mocks gráficos para reemplazar recursos del sistema o sustituir apps de Google por imitaciones).
3. Asumir silenciosamente una fuente de descarga no aprobada.

## 2. Reglas de solicitud al usuario

- Investigar primero qué versiones, arquitecturas y formatos son técnicamente compatibles.
- Agrupar las solicitudes en lotes claros y registrarlas en [`RESOURCE_REQUESTS.md`](RESOURCE_REQUESTS.md).
- Cada solicitud debe especificar obligatoriamente:
  1. Nombre exacto.
  2. Versión necesaria.
  3. Arquitectura requerida (p. ej. `arm64-v8a`).
  4. Formato esperado (`.ipa`, `.zip`, `.apk`, `.img`, etc.).
  5. Finalidad y motivo técnico.
  6. Requisitos de compatibilidad (Android 17, páginas 4 KiB, ABI, firma, etc.).
  7. Fuente legítima recomendada (si existe).
  8. Si es **obligatorio** u **opcional**.

## 3. Artefactos derivados vs originales

- Está permitido construir imágenes **derivadas** a partir de los recursos autorizados por el usuario (por ejemplo, derivar la imagen `Pixel Edition` a partir del `system.img` / release autorizado).
- Todo artefacto derivado debe identificarse explícitamente como **artefacto modificado** con su origen, versión base y registro de cambios.
- Los datos sintéticos solo son válidos en pruebas unitarias aisladas de herramientas y **nunca** como sustituto silencioso de un recurso real.

## 4. Almacenamiento, GitHub Actions y privacidad

- Ningún recurso propietario, GApps, APK comercial, ROM, IPA, clave privada ni certificado puede subirse al repositorio Git ni a artefactos públicos de GitHub Actions.
- El inventario externo registrará únicamente nombre, versión, origen acordado y hash SHA-256.
- Para compilaciones en GitHub Actions que requieran recursos propietarios o restringidos, se definirá un mecanismo privado autorizado (secretos/almacenamiento privado o workflows protegidos), sin exponer artefactos de distribución restringida públicamente.
