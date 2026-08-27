# 10 · Configuración

> Qué se puede configurar, dónde, con qué valores y qué pasa si se configura
> mal. **Ningún valor real de un secreto aparece en este documento ni en el
> repositorio**; los ejemplos son ficticios.

## 1. Panorama

El sistema tiene tres planos de configuración claramente separados:

| Plano | Quién lo controla | Dónde vive | Cuándo aplica |
|---|---|---|---|
| **De usuario** | La persona, desde la pestaña Configuración | `rootcause-config.json` en el sandbox | En caliente |
| **De build** | Quien compila | Variables de entorno + `build.gradle.kts` | Al compilar |
| **De CI/CD** | Quien mantiene el repo | `.github/workflows/*.yml` + secretos de GitHub | En cada workflow |

**No hay configuración de despliegue ni de entorno de ejecución**: no existen
`.env`, ficheros de perfil, ni distinción dev/staging/prod. La app instalada
se comporta igual en todos los teléfonos.

## 2. Configuración de usuario

### 2.1 Archivo

`<sandbox>/rootcause-config.json` · escrito por `ConfigStore.save` · leído
por `ConfigStore.load` y también por el widget nativo
(`RootCauseWidgetProvider.widgetLang`, que solo necesita `languageCode`).

Ejemplo con los valores por defecto:

```json
{
  "languageCode": "",
  "viewMode": "simple",
  "autoRefreshMinutes": 5,
  "backgroundCapture": false,
  "backgroundChargingOnly": true,
  "notifyCritical": true,
  "nearbyHistory": false,
  "onboardingSeen": false,
  "memoryWarningPct": 20,
  "memoryCriticalPct": 10,
  "storageWarningPct": 15,
  "storageCriticalPct": 5,
  "batteryTempWarningCelsius": 40,
  "batteryTempCriticalCelsius": 45
}
```

### 2.2 Catálogo completo

| Clave | Obligatoria | Default | Valores válidos | Efecto | Consecuencia de un valor incorrecto |
|---|---|---|---|---|---|
| `languageCode` | No | `""` | `""`, `es`, `en`, `pt`, `it`, `fr` | Idioma de la UI, del informe PDF y de las notificaciones | Un código desconocido cae al idioma del equipo, y de ahí a inglés. **Sin efecto adverso** |
| `viewMode` | No | `"simple"` | `simple`, `normal`, `advanced` | Pestañas visibles (3 / 9 / 10) | Un valor inválido cae a `simple` en `fromMap` y a `normal` en `_visibleTabs`. **Sin crash** |
| `autoRefreshMinutes` | No | `5` | `0`, `1`, `5`, `15` (UI) | Temporizador en primer plano; `0` lo apaga | Un valor negativo apaga la auto-captura (`minutes <= 0`). Un valor muy pequeño escrito a mano aumentaría el consumo |
| `backgroundCapture` | No | `false` | bool | Programa o cancela el Worker | Si la plataforma no lo soporta, la app **revierte** el ajuste y lo dice |
| `backgroundChargingOnly` | No | `true` | bool | Restringe el Worker a «cargando» | Con `false`, el monitoreo consume batería con el teléfono desconectado |
| `notifyCritical` | No | `true` | bool | Habilita la notificación local | Con `false`, una transición a crítico en segundo plano pasa desapercibida |
| `nearbyHistory` | No | `false` | bool | Persiste el histórico BLE por días | Con `true`, se almacenan direcciones del entorno. **Tiene implicación de privacidad** |
| `onboardingSeen` | No | `false` | bool | Oculta la introducción | Con `false`, la introducción vuelve a mostrarse |
| `memoryWarningPct` | No | `20` | 1–50 (UI), siempre > crítico | Umbral de advertencia | Ver §2.4 |
| `memoryCriticalPct` | No | `10` | 1 … warning−1 (UI) | Umbral crítico | Ver §2.4 |
| `storageWarningPct` | No | `15` | 1–50 (UI), siempre > crítico | Umbral de advertencia | Ver §2.4 |
| `storageCriticalPct` | No | `5` | 1 … warning−1 (UI) | Umbral crítico | Ver §2.4 |
| `batteryTempWarningCelsius` | No | `40` | 30 … crítico−1 (UI) | Umbral en °C | Ver §2.4 |
| `batteryTempCriticalCelsius` | No | `45` | warning+1 … 60 (UI) | Umbral en °C | Ver §2.4 |

Clave legada aceptada en lectura: `spanish` (bool), migrada a
`languageCode` (`true → "es"`, `false → "en"`).

### 2.3 De la configuración al motor

`AppConfig.thresholds` traduce los porcentajes enteros de la UI a los ratios
`double` que consume `RuleThresholds`:

```dart
RuleThresholds(
  memoryWarningRatio: memoryWarningPct / 100,
  memoryCriticalRatio: memoryCriticalPct / 100,
  // …
)
```

Los umbrales **no configurables** (`riskyAppScoreThreshold = 8`,
`riskyAppsCriticalCount = 5`, `patchWarningDays = 180`,
`patchCriticalDays = 365`) conservan siempre su valor por defecto.

### 2.4 Consecuencias de umbrales mal configurados

| Configuración | Efecto real |
|---|---|
| Umbrales muy **altos** (p. ej. memoria warning 50 %) | Alarma constante; el semáforo pierde valor informativo por saturación |
| Umbrales muy **bajos** (p. ej. memoria crítico 1 %) | El sensor calla justo cuando debería avisar |
| `critical > warning` (solo editando el archivo a mano) | La rama crítica se evalúa primero y gana: la advertencia **nunca** se emite. La semántica queda invertida sin ningún aviso |
| Temperatura crítica en 60 °C | Casi ningún teléfono la alcanza sin daño; la regla queda inerte |

> La UI impide las combinaciones incoherentes (`_stepper` calcula
> `min`/`max` a partir del otro umbral y deshabilita los botones).
> `AppConfig.fromMap` **no** revalida esa relación: un archivo editado a mano
> se carga tal cual. Riesgo R-07 en
> [15 · Riesgos](15-risks-and-technical-debt.md).

### 2.5 Restaurar valores por defecto

El botón «Restaurar predeterminados» de la pestaña Configuración construye
un `AppConfig` nuevo **conservando** idioma, modo de vista, intervalo,
ajustes de segundo plano, notificación, histórico BLE y `onboardingSeen`.
Es decir: restaura **solo los umbrales**, que es exactamente lo que la
sección promete.

## 3. Variables de entorno de build

Leídas en [`android/app/build.gradle.kts`](../../android/app/build.gradle.kts):

```kotlin
val keystorePath = System.getenv("ANDROID_KEYSTORE_PATH")
if (keystorePath != null) {
    storeFile = file(keystorePath)
    storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
    keyAlias = System.getenv("ANDROID_KEY_ALIAS")
    keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
}
```

| Variable | Obligatoria | Ejemplo **ficticio** | Efecto si falta |
|---|---|---|---|
| `ANDROID_KEYSTORE_PATH` | No | `/tmp/release.jks` | El build release cae a la **firma debug** |
| `ANDROID_KEYSTORE_PASSWORD` | Con la anterior | `CAMBIAME-NO-ES-REAL` | El build de Gradle falla al firmar |
| `ANDROID_KEY_ALIAS` | Con la anterior | `rootcause` | Ídem |
| `ANDROID_KEY_PASSWORD` | Con la anterior | `CAMBIAME-NO-ES-REAL` | Ídem |

Ejemplo de uso local (valores ficticios):

```bash
export ANDROID_KEYSTORE_PATH=/ruta/mi-keystore.jks
export ANDROID_KEYSTORE_PASSWORD=CAMBIAME
export ANDROID_KEY_ALIAS=rootcause
export ANDROID_KEY_PASSWORD=CAMBIAME
flutter build apk --release
```

```powershell
$env:ANDROID_KEYSTORE_PATH="C:\ruta\mi-keystore.jks"
$env:ANDROID_KEYSTORE_PASSWORD="CAMBIAME"
$env:ANDROID_KEY_ALIAS="rootcause"
$env:ANDROID_KEY_PASSWORD="CAMBIAME"
flutter build apk --release
```

> **El fallback a firma debug es deliberado**: permite que
> `flutter build apk --release` funcione en local y en CI sin secretos. La
> contrapartida es que un APK de release **puede salir firmado en debug sin
> avisar** si alguien olvida exportar las variables. En el workflow de
> release eso no ocurre, porque siempre se define `ANDROID_KEYSTORE_PATH`
> (con el keystore permanente o con uno efímero).

## 4. Configuración de CI/CD

### 4.1 Variables de workflow

| Variable | Workflows | Valor | Efecto de cambiarla |
|---|---|---|---|
| `FLUTTER_VERSION` | `ci.yml`, `release-android.yml`, `integration-android.yml` | `3.44.6` | Debe actualizarse en **los tres** a la vez, o el formato validado en uno puede fallar en otro |
| `ANDROID_API` | `integration-android.yml` | `34` | Cambia la imagen de sistema del emulador |

Variables derivadas en tiempo de ejecución del workflow:
`ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_AVD_HOME` (resueltas **por
búsqueda**, no por ruta fija, para no romperse con la próxima imagen del
runner), `SIGNING_MODE` y `RELEASE_VERSION`.

### 4.2 Secretos de GitHub

**Ninguno está en el repositorio.** Se configuran en la interfaz de GitHub.

| Secreto | Obligatorio | Si falta |
|---|---|---|
| `ANDROID_KEYSTORE_BASE64` | No | Se genera un keystore **efímero** (RSA 4096, 3650 días) y se emite `::warning::` |
| `ANDROID_KEYSTORE_PASSWORD` | Con el anterior | Ídem |
| `ANDROID_KEY_ALIAS` | Con el anterior | Ídem |
| `ANDROID_KEY_PASSWORD` | Con el anterior | Ídem |
| `GITHUB_TOKEN` | Automático | Lo provee GitHub (`${{ github.token }}`) |

Consecuencia práctica del modo efímero: **la firma cambia entre releases**,
así que actualizar sobre una instalación previa exige desinstalar primero.
El modo efectivo se publica en las notas del release como `SIGNING_MODE`.

### 4.3 Permisos de los workflows

Principio de mínimo privilegio, declarado explícitamente:

| Workflow | `permissions` |
|---|---|
| `ci.yml` | `contents: read` |
| `integration-android.yml` | `contents: read` |
| `release-android.yml` | `contents: write` (necesario para crear el release) |
| `deploy-landing.yml` | `contents: read`, `pages: write`, `id-token: write` |

### 4.4 Concurrencia

| Workflow | Grupo | `cancel-in-progress` |
|---|---|---|
| `ci.yml` | `ci-${{ github.ref }}` | `true` |
| `integration-android.yml` | `integration-${{ github.ref }}` | `true` |
| `release-android.yml` | `release-${{ github.ref }}` | **`false`** — un release a medio publicar no debe cancelarse |
| `deploy-landing.yml` | `pages` | `false` |

## 5. Configuración del proyecto Android

| Archivo | Clave | Valor | Consecuencia de cambiarlo |
|---|---|---|---|
| `build.gradle.kts` | `namespace` / `applicationId` | `com.rootcause.mobileinspector` | Cambiarlo produce **otra app**: instalación separada, sandbox nuevo, historial perdido |
| | `sourceCompatibility` / `jvmTarget` | Java 17 | Debe coincidir con el JDK de CI |
| | `minSdk` / `targetSdk` / `compileSdk` | Los fija el plugin de Flutter | Subir `minSdk` excluye dispositivos |
| | `proguardFiles` | `proguard-android-optimize.txt` + reglas propias | Quitar las reglas propias **reintroduce el crash de arranque de v0.2.0** |
| `settings.gradle.kts` | AGP / Kotlin | 9.0.1 / 2.3.20 | Deben ser compatibles con el Gradle wrapper 9.1.0 |
| `gradle.properties` | `org.gradle.jvmargs` | `-Xmx8G …` | Bajarlo puede provocar OOM en el build |
| | `android.useAndroidX` | `true` | Obligatorio |
| `gradle-wrapper.properties` | `distributionUrl` | Gradle 9.1.0 | — |
| `local.properties` | `sdk.dir`, `flutter.sdk` | Rutas locales | **No versionado**; lo genera el tooling |

### Permisos declarados en el manifiesto

| Permiso | Tipo | Motivo | Nota |
|---|---|---|---|
| `ACCESS_NETWORK_STATE` | Normal | Leer el **estado** de la red | No permite usarla |
| `QUERY_ALL_PACKAGES` | Normal (con política de Play) | Auditar la superficie de permisos | Aceptable en distribución directa; Google Play exigiría declaración de uso |
| `BLUETOOTH_SCAN` | Runtime (API 31+) | Escaneo BLE | Con `usesPermissionFlags="neverForLocation"` |
| `ACCESS_FINE_LOCATION` | Runtime (`maxSdkVersion="30"`) | Android 8–11 lo exigen para BLE | **No se pide** en Android 12+ |
| `BLUETOOTH`, `BLUETOOTH_ADMIN` | Normal (`maxSdkVersion="30"`) | Ídem | — |
| `POST_NOTIFICATIONS` | Runtime (API 33+) | Notificación local | Solo se pide al activar lo que la usa |
| `PACKAGE_USAGE_STATS` | **Especial** | Tiempo en pantalla y datos por app | La app **no puede autoconcedérselo** |
| `INTERNET` | — | **NO SE DECLARA** en release | Verificado en cada build de CI |

### Componentes del manifiesto

| Componente | Configuración relevante |
|---|---|
| `RootCauseApplication` | `android:name=".RootCauseApplication"` — WorkManager bajo demanda |
| `InitializationProvider` | `tools:node="merge"` + `tools:node="remove"` del `WorkManagerInitializer` |
| `MainActivity` | `exported="true"`, `launchMode="singleTop"`, `taskAffinity=""` |
| `FileProvider` | Autoridad `${applicationId}.fileprovider`, `exported="false"`, `grantUriPermissions="true"` |
| `RootCauseWidgetProvider` | `exported="false"`, `APPWIDGET_UPDATE` |

## 6. Configuración del proyecto iOS

| Archivo | Clave | Valor |
|---|---|---|
| `Info.plist` | `CFBundleDisplayName` | `RootCause` |
| | `CFBundleShortVersionString` | `$(FLUTTER_BUILD_NAME)` — deriva de `pubspec.yaml` |
| | `CFBundleVersion` | `$(FLUTTER_BUILD_NUMBER)` — ídem |
| | `UIApplicationSceneManifest` | Escena única con `SceneDelegate` |
| | Orientaciones | Retrato + ambos apaisados |
| `AppFrameworkInfo.plist` | Deployment target | iOS 13.0 (según [`docs/REQUIREMENTS.md`](../REQUIREMENTS.md)) |

**No se declara ninguna `NSUsageDescription`**, porque la implementación iOS
no solicita cámara, ubicación, Bluetooth ni notificaciones.

## 7. Configuración de calidad

| Archivo | Contenido | Efecto |
|---|---|---|
| `analysis_options.yaml` | `include: package:flutter_lints/flutter.yaml`, sección `rules:` vacía (solo ejemplos comentados) | Reglas por defecto de `flutter_lints ^6.0.0` |
| `.markdownlint-cli2.jsonc` | Reglas de linting de Markdown | No está integrado en CI |
| `pubspec.yaml` | `environment.sdk: ^3.12.0` | Rango de Dart admitido |

## 8. Banderas de funcionalidad (*feature flags*)

No hay sistema de *feature flags* en el sentido habitual. Lo más parecido
son tres ajustes de usuario que **habilitan o deshabilitan funcionalidad
completa**:

| Ajuste | Habilita | Estado por defecto |
|---|---|---|
| `viewMode` | 3, 9 o 10 pestañas | `simple` (3) |
| `backgroundCapture` | Worker periódico + notificaciones | Apagado |
| `nearbyHistory` | Persistencia del histórico BLE | Apagado |

Y una condición de plataforma que actúa como bandera implícita:
`appsAuditSupported`, que desactiva Apps, Señaladas y todas las reglas de app
en iOS.

## 9. Configuraciones sensibles

| Configuración | Sensibilidad | Recomendación |
|---|---|---|
| `nearbyHistory = true` | **Alta** — almacena direcciones BLE del entorno del usuario | Activar solo si se sospecha de un rastreador; desactivar y borrar evidencia después |
| Acceso de uso concedido | **Alta** — habilita el registro de hábitos por app | Es opt-in real del usuario en Ajustes del sistema; se puede revocar |
| `backgroundChargingOnly = false` | Media — consumo de batería continuo | Mantener en `true` salvo necesidad |
| Backup exportado | **Alta** — JSON sin cifrar con historial completo | Tratar como documento confidencial; borrarlo tras usarlo |
| Secretos de firma | **Crítica** | Nunca en el repositorio; `.gitignore` ya excluye `*.jks`, `*.keystore`, `key.properties` |

## 10. Secretos: verificación realizada

Se ejecutó una búsqueda de patrones de credenciales sobre todos los archivos
de código y configuración versionados (`*.dart`, `*.kt`, `*.swift`, `*.yaml`,
`*.yml`, `*.kts`, `*.properties`, `*.sh`, `*.ps1`), excluyendo `build/`.

**Resultado: ningún secreto en el repositorio.** Las coincidencias del
patrón corresponden únicamente a:

- Referencias `${{ secrets.* }}` en `release-android.yml` — la forma correcta.
- `id-token: write` en `deploy-landing.yml` — un permiso, no un token.
- `GH_TOKEN: ${{ github.token }}` — token efímero provisto por GitHub.
- Comentarios que **nombran** las variables de firma.
- La palabra `tokens` en un comentario de `lib/ui/pdf.dart` (partición de
  texto largo).

`android/local.properties` existe en la máquina de análisis con rutas locales
del SDK, pero **no está versionado** (`git ls-files` no lo devuelve) y no
contiene credenciales.

---

**Anterior:** [09 · APIs e integraciones](09-apis-and-integrations.md) ·
**Siguiente:** [11 · Seguridad](11-security.md)
