# 02 · Instalación y ejecución

> Todos los comandos de este documento son verificables sobre el repositorio
> en el commit analizado. Los que se ejecutaron durante el análisis están
> marcados con ✅; los que **no** pudieron ejecutarse aquí, con ⚠️ y su motivo.

## 1. Requisitos previos

### 1.1 Para USAR la app (usuario final)

| Componente | Requisito | Fuente |
|---|---|---|
| Android | 8.0 o superior (API 26) | [`docs/REQUIREMENTS.md`](../REQUIREMENTS.md) |
| Espacio libre | ≈ 30 MB instalada (APK: ≈ 16 MB arm64-v8a, ≈ 45 MB universal) | [`docs/REQUIREMENTS.md`](../REQUIREMENTS.md) |
| Conectividad | **Ninguna** — la app no declara `INTERNET` en release | `android/app/src/main/AndroidManifest.xml` |
| Cuenta / registro | Ninguno | — |
| Permisos especiales | Todos opt-in (Bluetooth, notificaciones, acceso de uso) | `AndroidManifest.xml` |
| iOS | Compila para iOS 13+; **distribución en pausa** | [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md) |

### 1.2 Para DESARROLLAR

| Herramienta | Versión requerida | Dónde está declarada |
|---|---|---|
| Flutter SDK | **3.44.6** (canal `stable`) | `FLUTTER_VERSION` en los 3 workflows de CI |
| Dart SDK | `^3.12.0` (incluido en Flutter) | `pubspec.yaml` → `environment.sdk` |
| JDK | **17** (Temurin en CI) | `ci.yml`, `android/app/build.gradle.kts` (`JavaVersion.VERSION_17`) |
| Android Gradle Plugin | **9.0.1** | `android/settings.gradle.kts` |
| Kotlin | **2.3.20** | `android/settings.gradle.kts` |
| Gradle wrapper | **9.1.0** | `android/gradle/wrapper/gradle-wrapper.properties` |
| Android SDK | con `platform-tools` (`adb`) | requerido por Flutter |
| Xcode | 15+ · solo builds iOS · requiere macOS | [`docs/BUILD_MOVIL.md`](../BUILD_MOVIL.md) |
| Python 3 + Pillow | Solo para regenerar íconos y los PDF de esta documentación | `scripts/make_app_icons.py`, `scripts/docs_to_pdf.py` |

Verificación del entorno:

```bash
flutter doctor
```

> **Versión exacta, no «la última».** La CI clona el **tag** exacto del SDK
> (`git clone --depth 1 --branch "$FLUTTER_VERSION"`), no usa una *action* de
> terceros. Si tu Flutter local difiere, `dart format` puede reordenar código
> y hacer fallar la puerta de formato de CI.

## 2. Obtener el código

```bash
git clone https://github.com/vladimiracunadev-create/rootcause-mobile-inspector.git
```

```bash
cd rootcause-mobile-inspector
```

## 3. Instalación de dependencias

```bash
flutter pub get
```

Esto resuelve `pubspec.yaml`. **No hay dependencias de pub.dev en
producción**; el paso descarga únicamente los paquetes del SDK y
`flutter_lints`. Las dependencias nativas de Android
(`androidx.core-ktx`, `androidx.work`) las resuelve Gradle en el primer build.

`android/local.properties` **no está versionado** (está en `.gitignore`): lo
genera el propio `flutter build` / `flutter run` con `sdk.dir` y `flutter.sdk`.
No hay que crearlo a mano.

## 4. Variables de entorno

El sistema **no tiene variables de entorno de ejecución**: la app se
configura desde su propia pantalla de Configuración y persiste en
`rootcause-config.json` dentro del sandbox.

Las únicas variables existentes son de **build de release Android**, leídas en
`android/app/build.gradle.kts`:

| Variable | Obligatoria | Efecto |
|---|---|---|
| `ANDROID_KEYSTORE_PATH` | No | Si está definida, activa la firma release; si no, cae a la firma *debug* |
| `ANDROID_KEYSTORE_PASSWORD` | Solo con la anterior | Contraseña del almacén |
| `ANDROID_KEY_ALIAS` | Solo con la anterior | Alias de la clave |
| `ANDROID_KEY_PASSWORD` | Solo con la anterior | Contraseña de la clave |

Detalle y valores de ejemplo (ficticios) en
[10 · Configuración](10-configuration.md#3-variables-de-entorno-de-build).

## 5. Configuración inicial

**No hay ninguna.** No existe archivo de configuración a crear, ni semillas,
ni migraciones que aplicar antes del primer arranque. La primera vez que la
app se abre:

1. `ConfigStore.load()` no encuentra `rootcause-config.json` y devuelve
   `AppConfig()` con los valores por defecto.
2. Como `onboardingSeen == false`, se muestra la introducción de 4 pasos
   (`OnboardingScreen`), cuyo último paso elige el modo de visualización
   (**Simple** premarcado).
3. Se toma la primera captura. `BaselineStore` inicializa el baseline **en
   silencio**: nada de lo ya instalado se reporta como «nuevo».

## 6. Base de datos

**No existe base de datos.** La persistencia son archivos planos en el
sandbox de la app; no hay que crearla, restaurarla ni migrarla. Detalle en
[07 · Base de datos y persistencia](07-database.md).

## 7. Ejecución en desarrollo

```bash
flutter run
```

Requiere un dispositivo o emulador conectado (`flutter devices` los lista).
El build **debug** sí declara `INTERNET` (lo exige el tooling de Flutter para
*hot reload* y *breakpoints*); ese permiso no viaja en ningún APK publicado
— ver [11 · Seguridad](11-security.md#5-el-claim-cero-red-y-su-guardián).

Sin teléfono a mano, hay un script que arranca el emulador, descarga el
último APK del release y abre la app:

```powershell
.\scripts\emulador.ps1
```

Guía completa en [`docs/EMULADOR.md`](../EMULADOR.md).

## 8. Validación local (réplica de CI)

Los tres comandos que la CI usa como puerta de calidad:

```bash
dart format --output=none --set-exit-if-changed lib test
```

```bash
flutter analyze
```

```bash
flutter test
```

O de una sola vez, con los scripts del repositorio:

```bash
./scripts/ci-local.sh
```

```powershell
.\scripts\ci-local.ps1
```

Ambos encadenan `pub get` → `format` → `analyze` → `test` →
`build apk --release` y abortan al primer fallo.

### Resultado observado en este análisis

| Comando | Resultado | Detalle |
|---|---|---|
| ✅ `flutter --version` | Flutter **3.44.6** · Dart 3.12.2 | Coincide con `FLUTTER_VERSION` de CI |
| ✅ `flutter test` | **139 tests · All tests passed!** | Coincide con el número declarado en el README |
| ✅ `flutter analyze` | **No issues found!** (≈ 312 s) | — |
| ✅ `dart format --set-exit-if-changed lib test` | 54 archivos, **0 modificados** | — |
| ⚠️ `flutter build apk --release` | No ejecutado | Requiere SDK de Android completo; fuera del alcance de este análisis |
| ⚠️ `bash scripts/check-no-internet.sh` | No ejecutado | Depende del manifiesto fusionado, que solo existe tras el build de release |
| ⚠️ `./gradlew :app:testDebugUnitTest` | No ejecutado | Mismo motivo: requiere el wrapper que inyecta `flutter build` |
| ⚠️ `flutter test integration_test` | No ejecutado | Requiere emulador o dispositivo real |

## 9. Compilación

### Android — APK de desarrollo/pruebas

```bash
flutter build apk --release
```

Salida: `build/app/outputs/flutter-apk/app-release.apk` (universal).

### Android — APKs divididos por arquitectura

```bash
flutter build apk --release --split-per-abi
```

Salidas: `app-arm64-v8a-release.apk`, `app-armeabi-v7a-release.apk`,
`app-x86_64-release.apk`. Cada uno pesa ≈ 1/3 del universal.

### Android — tests JVM de la capa nativa

Deben ejecutarse **después** de un build de Flutter: tanto `android/gradlew`
como `android/local.properties` están en `.gitignore`, y es `flutter build`
quien los materializa.

```bash
cd android && ./gradlew :app:testDebugUnitTest --console=plain
```

### Android — verificación del claim «cero red»

Tras un build de release:

```bash
bash scripts/check-no-internet.sh
```

Revisa **todos** los `AndroidManifest.xml` fusionados de release. Sale con
código `1` si aparece `android.permission.INTERNET`, y con código `2` si no
encontró ningún manifiesto que revisar — un chequeo que no revisó nada no se
reporta como aprobado.

### iOS — build sin firma

```bash
flutter build ios --release --no-codesign
```

Valida el código Dart y el canal Swift sin requerir cuenta Apple Developer.
Es exactamente lo que hace el job `build-ios` de la CI.

## 10. Ejecución de pruebas

```bash
flutter test
```

Ejecuta los **139 tests** de `test/`. No toca el canal nativo: todo lo que
prueba es Dart puro o *widgets* con el canal ausente.

```bash
flutter test test/rule_engine_test.dart
```

Un solo archivo.

```bash
flutter test --coverage
```

Genera `coverage/lcov.info` (el directorio está en `.gitignore`).

```bash
flutter test integration_test
```

Test end-to-end **con canal nativo real**; requiere dispositivo o emulador.
Es el único que ejercita el camino Kotlin ↔ MethodChannel ↔ Dart.

Estrategia completa en [12 · Pruebas y calidad](12-testing-and-quality.md) y
[`docs/TESTING.md`](../TESTING.md).

## 11. Instalación del APK en un teléfono

1. Desde el teléfono, abrir el
   [último release](https://github.com/vladimiracunadev-create/rootcause-mobile-inspector/releases/latest)
   y descargar el `.apk` **arm64-v8a** (o `universal` si hay dudas).
2. Al abrirlo, Android pedirá autorizar la instalación desde **orígenes
   desconocidos** para el navegador o gestor de archivos.
3. (Recomendado) Verificar el SHA-256 contra `SHA256SUMS.txt` del release.
4. Abrir **RootCause** y pulsar ↻ para la primera captura.

Vía `adb`, desde un PC:

```bash
adb install -r RootCause-Mobile-Inspector-0.8.0-android-arm64-v8a.apk
```

## 12. Errores frecuentes durante la instalación

| Síntoma | Causa probable | Solución |
|---|---|---|
| `flutter: command not found` | El SDK no está en el `PATH` | Añadir `<flutter>/bin` al `PATH` y reabrir la terminal |
| `dart format` falla en CI pero pasa en local | Versión de Flutter distinta a 3.44.6 | Usar exactamente la versión de `FLUTTER_VERSION` |
| `flutter.sdk not set in local.properties` | Se invocó Gradle antes de cualquier build de Flutter | Ejecutar primero `flutter build apk --release` |
| `./gradlew: No such file or directory` | El *wrapper* no existe todavía (está en `.gitignore`) | Mismo motivo y misma solución que el anterior |
| `check-no-internet.sh` sale con código 2 | No hay manifiesto fusionado de release | Compilar release antes de ejecutarlo |
| «App no instalada» al abrir el APK | ABI incorrecta para el teléfono | Usar el APK `universal`, o consultar `adb shell getprop ro.product.cpu.abi` |
| Firma distinta a la instalada | El release anterior usó una clave efímera de CI | Desinstalar la versión previa antes de instalar |
| El emulador no arranca en CI | Falta KVM | Ver el paso «Habilitar KVM» de `integration-android.yml` |
| `flutter build ios` falla fuera de macOS | Xcode solo existe en macOS | Compilar iOS en macOS o dejarlo a la CI |

Catálogo ampliado en [14 · Solución de problemas](14-troubleshooting.md) y
[`docs/TROUBLESHOOTING.md`](../TROUBLESHOOTING.md).

## 13. Regenerar artefactos del repositorio

### Íconos de la aplicación

La fuente de verdad del ícono es el script, no los PNG:

```bash
python scripts/make_app_icons.py
```

Regenera los `mipmap-*` de Android, el *appiconset* de iOS y
`landing/assets/icon-512.png`. Dependencia única: Pillow.

### PDF de esta documentación

```bash
python scripts/docs_to_pdf.py
```

Detalle en
[13 · Despliegue y operación](13-deployment-and-operations.md#generación-de-la-documentación-en-pdf).

---

**Anterior:** [01 · Descripción general](01-system-overview.md) ·
**Siguiente:** [03 · Arquitectura](03-architecture.md)
