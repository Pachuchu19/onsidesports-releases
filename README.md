# OnSideSports — distribución

Repositorio público exclusivo de distribución de OnSideSports. El código de la aplicación y las migraciones permanecen en sus repositorios privados independientes.

**Repositorio canónico: Pachuchu19/onsidesports-releases.** Distribuye la aplicación OnSideSports para Android. Se ha renombrado el repositorio existente, conservando su historial. No existe una entrega de escritorio.

Las entregas Android Beta usan tags `android-beta-vX.Y.Z-beta.N` y contienen solamente APK release firmado, manifiesto firmado, certificado público, SHA-256 y notas. La promoción verificada crea `channels/android/beta.json` y `beta.sig` después de comprobar la descarga pública. Stable y desktop no tienen manifiestos operativos mientras no existan entregas reales.

Preparación, Build, Draft, Publish y promoción son acciones distintas. Los workflows son manuales; un push no distribuye una versión. El APK requiere confirmación de instalación de Android y una identidad de firma compatible en cada actualización.

**Estado inicial:** infraestructura preparada, sin versión descargable hasta disponer de firma propia y validación de la entrega. No se publican instaladores debug.
