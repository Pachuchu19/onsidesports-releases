# Distribución pública de OnSideSports

- Este repositorio es independiente del código móvil, backend y escritorio. No copiar aquí código privado, migraciones, secretos, keystores, bases de datos o documentación interna.
- Android: tags android-beta-vX.Y.Z-beta.N; manifiestos channels/android/beta.json y beta.sig solo tras Release público real comprobado. No crear canales ficticios Stable/desktop.
- Workflow de promoción manual desde main con contents:write del token automático. Seleccionar explícitamente el tag; verificar manifiesto SHA256withRSA, certificado público esperado, SHA-256, firma APK oficial, identidad/versionCode y descarga anónima de cada asset antes de promover.
- No sobrescribir Releases/assets/tags, no downgrades, no force push. Promoción con commit atómico de JSON/firma y control de avance de main.
- Preparar una versión no autoriza publicarla. Respetar aprobaciones de GitHub existentes. No contratar servicios ni modificar otros repositorios salvo autorización.
