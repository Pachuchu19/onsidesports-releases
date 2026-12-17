# OnSideSports — distribución

Repositorio público exclusivo de distribución de OnSideSports. El código de la aplicación y las migraciones permanecen en sus repositorios privados independientes.

**Repositorio canónico: Pachuchu19/onsidesports-releases.** Distribuye la aplicación OnSideSports para Android. Se ha renombrado el repositorio existente, conservando su historial. No existe una entrega de escritorio.

Las entregas Android Beta usan tags `android-beta-vX.Y.Z-beta.N` y contienen solamente APK release firmado, manifiesto firmado, certificado público, SHA-256 y notas. La promoción verificada crea `channels/android/beta.json` y `beta.sig` después de comprobar la descarga pública. Stable y desktop no tienen manifiestos operativos mientras no existan entregas reales.

Preparación, Build, Draft, Publish y promoción son acciones distintas. Los workflows son manuales; un push no distribuye una versión. El APK requiere confirmación de instalación de Android y una identidad de firma compatible en cada actualización.

**Beta actual disponible:** [descargar OnSideSports 0.1.0-beta.3 para Android](https://github.com/Pachuchu19/onsidesports-releases/releases/download/android-beta-v0.1.0-beta.3/onsidesports-android-0.1.0-beta.3.apk), compilación 4. [Notas y archivos de verificación](https://github.com/Pachuchu19/onsidesports-releases/releases/tag/android-beta-v0.1.0-beta.3). APK release firmado con la misma identidad. Incluye inscripción en partidos, incorporación de otra cuenta con aviso de responsabilidad, check manual, Sugerencias y mejoras de ubicación y transporte. OnSideSports no procesa cobros.

El canal `channels/android/beta.json` y su firma `beta.sig` están activos. Las próximas versiones se detectan automáticamente y pueden descargarse desde la aplicación; Android siempre solicita confirmar la instalación. Para la primera instalación, descarga el APK y autoriza esa fuente cuando Android lo solicite.
