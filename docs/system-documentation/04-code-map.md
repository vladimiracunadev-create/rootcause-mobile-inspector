# 04 · Mapa completo del código

> Inventario jerárquico de todo lo que contiene el repositorio, con
> responsabilidad, dependencias, quién lo usa, en qué flujo participa,
> importancia y estado aparente.
>
> **Leyenda de estado:** 🟢 activo · 🟡 legado/compatibilidad ·
> 🔵 experimental o en pausa · ⚪ generado o de plantilla ·
> ❓ no determinado.
>
> **Leyenda de importancia:** ⭐⭐⭐ crítico (si falla, el producto no cumple
> su función) · ⭐⭐ relevante · ⭐ auxiliar.

## 1. Árbol de primer nivel

```text
rootcause-mobile-inspector/
├── lib/                    Código compartido Dart — 34 archivos, 7 379 líneas
│   ├── main.dart           Entrada, estado global y cableado de pestañas
│   ├── meta.dart           Constantes del producto
│   ├── core/               Núcleo Dart puro (SIN Flutter) — 11 archivos
│   ├── platform/           Puente al canal nativo — 3 archivos
│   └── ui/                 Presentación — 19 archivos
├── android/                Proyecto Android + colectores Kotlin — 9 .kt
├── ios/                    Proyecto iOS + colectores Swift — 2 .swift
├── test/                   139 tests Dart unitarios/widget — 21 archivos
├── integration_test/       1 test end-to-end con canal nativo real
├── docs/                   26 documentos previos + esta serie
├── landing/                Landing estática publicada en GitHub Pages
├── fastlane/metadata/      Textos de tienda (es, en-US)
├── scripts/                Utilidades de CI, emulador, íconos y PDF
├── .github/workflows/      4 workflows de CI/CD
├── pubspec.yaml            Versión (0.8.0+10) y dependencias
├── analysis_options.yaml   flutter_lints, sin reglas personalizadas
├── README.md · CHANGELOG.md · SECURITY.md · LICENSE
```

## 2. `lib/` — código compartido

### 2.1 Raíz

| Archivo | Líneas | Responsabilidad | Depende de | Lo usa | Flujo | Imp. | Estado |
|---|---|---|---|---|---|---|---|
| [`main.dart`](../../lib/main.dart) | 638 | Entrada, captura de errores globales, entrypoint de segundo plano, estado de la app, pestañas, acciones de usuario | 16 módulos (core, platform, ui) | Flutter | Todos | ⭐⭐⭐ | 🟢 |
| [`meta.dart`](../../lib/meta.dart) | 11 | Constantes del producto: nombre, versión, autor, repo, licencia | — | `main.dart`, `report.dart` | Acerca, informe | ⭐ | 🟢 |

**Símbolos de `main.dart`:**

| Símbolo | Tipo | Responsabilidad |
|---|---|---|
| `main()` | función | Instala `FlutterError.onError` y `runZonedGuarded`; arranca `RootCauseApp` |
| `_recordCrash()` | función privada | Escribe el error en `rootcause-crashlog.txt`; nunca relanza |
| `_resolveStrings()` | función | Resuelve `AppStrings` desde config + locale del dispositivo |
| `backgroundCapture()` | función `@pragma('vm:entry-point')` | Entrypoint del engine headless del Worker |
| `RootCauseApp` | `StatelessWidget` | `MaterialApp` con temas claro/oscuro |
| `InspectorHome` | `StatefulWidget` | Contenedor de toda la app |
| `_InspectorHomeState` | `State` | Estado de negocio y 18 métodos de acción |
| `_TabSpec` | clase privada | Descriptor de pestaña: `id`, `icon`, `label`, `modes` |

Métodos de `_InspectorHomeState` (todos privados):
`_bootstrap`, `_applyAutoRefresh`, `_refresh`, `_updateConfig`,
`_setLanguage`, `_export`, `_openSystemScreen`, `_clearOwnCache`,
`_generateReport`, `_backup`, `_restore`, `_wipe`, `_nearbyScan`,
`_showSnack`, `_finishOnboarding`, `_shareCrashLog`, `_clearCrashLog`,
`_visibleTabs`, `_tabView`, `build`.

### 2.2 `lib/core/` — núcleo Dart puro

Ningún archivo de esta carpeta importa `package:flutter`. Es lo que permite
ejecutar el motor completo en CI sin emulador.

| Archivo | Líneas | Responsabilidad | Depende de | Lo usa | Imp. | Estado |
|---|---|---|---|---|---|---|
| [`models.dart`](../../lib/core/models.dart) | 419 | Modelos del contrato + política de puntaje por app | — | Todo | ⭐⭐⭐ | 🟢 |
| [`rule_engine.dart`](../../lib/core/rule_engine.dart) | 388 | Motor de reglas puro: `Snapshot` → `Verdict` | `models`, `history_store`, `baseline_store`, `usage_baseline` | `capture_service`, `main` | ⭐⭐⭐ | 🟢 |
| [`usage_baseline.dart`](../../lib/core/usage_baseline.dart) | 303 | Línea base de consumo por app; detección de anomalías | `models` | `capture_service` | ⭐⭐⭐ | 🟢 |
| [`baseline_store.dart`](../../lib/core/baseline_store.dart) | 259 | Ciclo de vida de apps: nuevas, actualizadas, eliminadas, escaladas | `models` | `capture_service`, `snapshot_json` | ⭐⭐⭐ | 🟢 |
| [`config_store.dart`](../../lib/core/config_store.dart) | 222 | `AppConfig` + persistencia y migraciones | `rule_engine` | `main`, `settings`, `capture_service` | ⭐⭐⭐ | 🟢 |
| [`history_store.dart`](../../lib/core/history_store.dart) | 205 | Historial JSON Lines sellado + verificación de cadena | `models`, `sha256` | `capture_service`, `main`, `report` | ⭐⭐⭐ | 🟢 |
| [`nearby_store.dart`](../../lib/core/nearby_store.dart) | 144 | Histórico de cercanía por días (opt-in) | — | `main` | ⭐ | 🟢 |
| [`sha256.dart`](../../lib/core/sha256.dart) | 142 | SHA-256 FIPS 180-4 en Dart puro | — | `history_store` | ⭐⭐ | 🟢 |
| [`snapshot_json.dart`](../../lib/core/snapshot_json.dart) | 118 | Serialización forense con `schemaVersion` | `models`, `baseline_store` | `capture_service`, `main` | ⭐⭐⭐ | 🟢 |
| [`nearby.dart`](../../lib/core/nearby.dart) | 93 | Sesión BLE en memoria; cálculo de persistencia | — | `main`, `nearby` (UI) | ⭐ | 🟢 |
| [`crash_log.dart`](../../lib/core/crash_log.dart) | 73 | Registro local de errores con retención | — | `main` | ⭐ | 🟢 |

#### Clases y funciones públicas del núcleo

| Archivo | Símbolo | Tipo |
|---|---|---|
| `models.dart` | `Severity`, `severityFromName` | enum, función |
| | `MemoryInfo`, `VolumeInfo`, `StorageInfo`, `BatteryInfo`, `NetworkStatus`, `AppRisk`, `DeviceInfo`, `Snapshot`, `Finding`, `Verdict` | clases inmutables con `fromMap` |
| `rule_engine.dart` | `RuleThresholds`, `RuleEngine` | clases |
| | `RuleEngine.evaluate` | método público (único) |
| | `_memory`, `_storage`, `_battery`, `_apps`, `_newApps`, `_permEscalation`, `_usageAnomaly`, `_describeAnomaly`, `_trendSuspects`, `_rootIndicators`, `_patchAge`, `_trend`, `_sustainedDrop`, `_weight` | métodos privados (una regla cada uno) |
| `baseline_store.dart` | `AppPermGain`, `BaselineDiff`, `BaselineStore` | clases |
| | `diffAndUpdate`, `installedWithin` | métodos públicos |
| | `_Loaded`, `_Entry` | clases privadas de soporte |
| `usage_baseline.dart` | `UsageMetric`, `AppUsageAnomaly`, `UsageBaselineStore` | enum, clases |
| | `updateAndDetect` | método público (único) |
| | `_Sample` | clase privada |
| `history_store.dart` | `ChainReport`, `HistoryRow`, `HistoryStore` | clases |
| | `append`, `verifyChain`, `recent` | métodos públicos |
| `config_store.dart` | `AppConfig`, `ConfigStore` | clases |
| | `AppConfig.fromMap`, `toMap`, `copyWith`, `thresholds` | miembros |
| | `load`, `save` | métodos de `ConfigStore` |
| `snapshot_json.dart` | `SnapshotJson.toMap`, `toJson`, `toJsonLine`, `schemaVersion` | estáticos |
| `sha256.dart` | `sha256Hex` | función |
| `nearby.dart` | `NearbyDevice`, `NearbySession` | clases |
| `nearby_store.dart` | `NearbyDayRecord`, `NearbyStore` | clases |
| `crash_log.dart` | `CrashLog` | clase |

### 2.3 `lib/platform/` — puente de plataforma

| Archivo | Líneas | Responsabilidad | Depende de | Lo usa | Imp. | Estado |
|---|---|---|---|---|---|---|
| [`collectors.dart`](../../lib/platform/collectors.dart) | 204 | 12 métodos sobre `MethodChannel('rootcause/collectors')` | `flutter/services`, `models` | `main`, `capture_service` | ⭐⭐⭐ | 🟢 |
| [`capture_service.dart`](../../lib/platform/capture_service.dart) | 122 | Orquestación única de la captura | 7 módulos del núcleo + `collectors` | `main` (UI y Worker) | ⭐⭐⭐ | 🟢 |
| [`evidence_service.dart`](../../lib/platform/evidence_service.dart) | 92 | Backup, restauración y borrado de evidencia | `dart:io`, `dart:convert` | `main` | ⭐⭐ | 🟢 |

Métodos de `PlatformCollectors`: `collect`, `documentsPath`,
`openSystemScreen`, `clearOwnCache`, `requestBlePermissions`, `bleScan`,
`requestNotificationPermissions`, `notifyCritical`, `shareFile`,
`pickAndReadFile`, `refreshWidget`, `configureBackgroundCapture`.

Clases de `capture_service.dart`: `CaptureOutcome` (con `riskyNewApps`) y
`CaptureService` (método `capture`).

### 2.4 `lib/ui/` — presentación

| Archivo | Líneas | Responsabilidad | Imp. | Estado |
|---|---|---|---|---|
| [`strings.dart`](../../lib/ui/strings.dart) | 1290 | `AppLang`, `resolveLanguage`, `languageNativeName`, `languageCodeOf`, `AppStrings` (5 idiomas) | ⭐⭐⭐ | 🟢 |
| [`pdf.dart`](../../lib/ui/pdf.dart) | 398 | `PdfDocument`: generador PDF 1.4 en Dart puro | ⭐⭐ | 🟢 |
| [`strings/permissions.dart`](../../lib/ui/strings/permissions.dart) | 317 | `permissionLabel`, `flagLabel` — permisos en lenguaje humano | ⭐⭐ | 🟢 |
| [`strings/findings.dart`](../../lib/ui/strings/findings.dart) | 305 | `findingTitle`, `findingDetail`, `findingReco` por id de hallazgo | ⭐⭐⭐ | 🟢 |
| [`report.dart`](../../lib/ui/report.dart) | 150 | `buildForensicReportPdf` | ⭐⭐ | 🟢 |
| [`widgets.dart`](../../lib/ui/widgets.dart) | 223 | `formatBytes`, `formatUptime`, `formatTimestamp`, `SeverityDot`, `InfoRow`, `SectionCard`, `VerdictBanner`, `FindingCard` | ⭐⭐⭐ | 🟢 |
| [`theme.dart`](../../lib/ui/theme.dart) | 37 | Paleta del semáforo y temas claro/oscuro | ⭐ | 🟢 |
| [`screens.dart`](../../lib/ui/screens.dart) | 25 | Barril: reexporta las 10 pantallas + `widgets.dart` | ⭐ | 🟢 |

Pantallas (`lib/ui/screens/`):

| Archivo | Líneas | Widget(s) | Consume | Imp. | Estado |
|---|---|---|---|---|---|
| [`apps.dart`](../../lib/ui/screens/apps.dart) | 354 | `AppsScreen`, `AppCard`, `FlaggedAppsScreen` | `List<AppRisk>` | ⭐⭐⭐ | 🟢 |
| [`history.dart`](../../lib/ui/screens/history.dart) | 324 | `HistoryScreen`, `_TrendPainter` | `List<HistoryRow>` | ⭐⭐ | 🟢 |
| [`settings.dart`](../../lib/ui/screens/settings.dart) | 324 | `SettingsScreen` | `AppConfig` | ⭐⭐⭐ | 🟢 |
| [`onboarding.dart`](../../lib/ui/screens/onboarding.dart) | 190 | `OnboardingScreen` | `AppStrings` | ⭐⭐ | 🟢 |
| [`nearby.dart`](../../lib/ui/screens/nearby.dart) | 146 | `NearbyScreen`, `NearbyStatus` | `NearbySession` | ⭐ | 🟢 |
| [`summary.dart`](../../lib/ui/screens/summary.dart) | 127 | `SummaryScreen` | `Snapshot`, `Verdict` | ⭐⭐⭐ | 🟢 |
| [`storage.dart`](../../lib/ui/screens/storage.dart) | 106 | `StorageScreen` | `StorageInfo` | ⭐⭐ | 🟢 |
| [`about.dart`](../../lib/ui/screens/about.dart) | 92 | `AboutScreen` | `Meta`, crashlog | ⭐ | 🟢 |
| [`network.dart`](../../lib/ui/screens/network.dart) | 66 | `NetworkScreen` | `NetworkStatus` | ⭐⭐ | 🟢 |
| [`device.dart`](../../lib/ui/screens/device.dart) | 63 | `DeviceScreen` | `DeviceInfo` | ⭐⭐ | 🟢 |

## 3. `android/` — plataforma Android

### 3.1 Código Kotlin

| Archivo | Líneas | Responsabilidad | Imp. | Estado |
|---|---|---|---|---|
| [`AndroidCollectors.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/AndroidCollectors.kt) | 476 | Lectura del estado real: memoria, almacenamiento, volúmenes, batería, red, apps, dispositivo, íconos, datos por uid | ⭐⭐⭐ | 🟢 |
| [`CollectorsChannel.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorsChannel.kt) | 306 | Registro del canal (Activity y engine headless), intents del sistema, caché, BLE, share | ⭐⭐⭐ | 🟢 |
| [`CollectorLogic.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorLogic.kt) | 188 | Decisiones sin dependencias de Android → testeable en JVM | ⭐⭐⭐ | 🟢 |
| [`RootCauseWidgetProvider.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/RootCauseWidgetProvider.kt) | 143 | Widget del launcher; lee la última línea del historial | ⭐ | 🟢 |
| [`MainActivity.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/MainActivity.kt) | 111 | Registro del canal, permisos en runtime, selector de archivos | ⭐⭐⭐ | 🟢 |
| [`BackgroundCaptureWorker.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/BackgroundCaptureWorker.kt) | 111 | `BackgroundCapture.configure` + Worker con engine headless | ⭐⭐ | 🟢 |
| [`NotificationHelper.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/NotificationHelper.kt) | 65 | Canal `rootcause-alerts` y notificación local | ⭐⭐ | 🟢 |
| [`RootCauseApplication.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/RootCauseApplication.kt) | 19 | WorkManager bajo demanda (`Configuration.Provider`) | ⭐⭐ | 🟢 |
| [`GeneratedPluginRegistrant.java`](../../android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java) | — | Generado por el tooling | ⭐ | ⚪ |

Funciones públicas de `CollectorLogic` (todas cubiertas por tests JVM):
`TRUSTED_INSTALLERS`, `DANGEROUS_PERMISSIONS`, `SU_PATHS`, `isSideloaded`,
`packagesFromFlattenedComponents`, `vendorSkin`, `rootIndicators`,
`directorySize`.

### 3.2 Configuración y recursos

| Archivo | Responsabilidad | Estado |
|---|---|---|
| [`AndroidManifest.xml` (main)](../../android/app/src/main/AndroidManifest.xml) | Permisos, Application, Activity, FileProvider, receiver del widget, `tools:node="remove"` del inicializador de WorkManager | 🟢 |
| `AndroidManifest.xml` (debug) | Añade `INTERNET` solo para el tooling de desarrollo | 🟢 |
| `AndroidManifest.xml` (profile) | Variante de perfilado | ⚪ |
| [`build.gradle.kts`](../../android/app/build.gradle.kts) | Namespace, Java 17, firma condicionada por entorno, R8, `sourceSets` de test, 2 dependencias runtime | 🟢 |
| [`settings.gradle.kts`](../../android/settings.gradle.kts) | AGP 9.0.1, Kotlin 2.3.20, carga del plugin de Flutter | 🟢 |
| [`proguard-rules.pro`](../../android/app/proguard-rules.pro) | Conserva la app propia, Room y `androidx.work.impl` — causa raíz documentada | ⭐⭐⭐ 🟢 |
| `gradle.properties` | Memoria de la JVM, AndroidX, flags de plantilla | ⚪ |
| `res/xml/file_paths.xml` | FileProvider limitado a `files-path` | 🟢 |
| `res/xml/rootcause_widget_info.xml` | Geometría y refresco (30 min) del widget | 🟢 |
| `res/layout/rootcause_widget.xml` | Layout del widget | 🟢 |
| `res/drawable/ic_stat_rootcause.xml` | Ícono de notificación | 🟢 |
| `res/mipmap-*/` (25 PNG) | Íconos generados por `make_app_icons.py` | ⚪ (generado) |
| `res/values*/colors.xml`, `styles.xml` | Temas de arranque claro/oscuro | ⚪ |
| `android/local.properties` | Rutas locales del SDK — **no versionado** | 🟢 |
| `android/gradlew`, `gradle-wrapper.*` | Wrapper — inyectado por `flutter build` | ⚪ |

## 4. `ios/` — plataforma iOS

| Archivo | Líneas | Responsabilidad | Imp. | Estado |
|---|---|---|---|---|
| [`AppDelegate.swift`](../../ios/Runner/AppDelegate.swift) | 242 | Registro del canal + `enum IosCollectors` con todos los colectores | ⭐⭐⭐ | 🔵 (compila en CI; distribución en pausa) |
| [`SceneDelegate.swift`](../../ios/Runner/SceneDelegate.swift) | 6 | `FlutterSceneDelegate` vacío | ⭐ | ⚪ |
| `Info.plist` | — | Bundle, orientaciones, escena | ⭐⭐ | ⚪ |
| `Runner.xcodeproj/*` | — | Proyecto Xcode | ⭐⭐ | ⚪ |
| `Assets.xcassets/AppIcon.appiconset/` | — | 15 PNG generados por `make_app_icons.py` | ⭐ | ⚪ |
| `RunnerTests/RunnerTests.swift` | — | Plantilla de tests XCTest **sin casos propios** | ⭐ | 🟡 |

Funciones de `IosCollectors`: `collect`, `memory`, `storage`,
`clearOwnCache`, `cacheSize`, `battery`, `network`, `vpnActive`, `device`,
`deviceModelIdentifier`, `jailbreakIndicators`.

> **Diferencia de contrato observada:** `IosCollectors.device()` no emite
> `vendorSkin` ni `usageAccessGranted`, y `storage()` no emite `volumes`.
> No es un defecto: `DeviceInfo.fromMap` y `StorageInfo.fromMap` degradan a
> `''`, `false` y `[]` respectivamente, y la UI omite esas filas.

## 5. `test/` e `integration_test/`

| Archivo | Tests | Cubre |
|---|---|---|
| [`rule_engine_test.dart`](../../test/rule_engine_test.dart) | 15 | Veredicto global, memoria, almacenamiento, batería, apps riesgosas, root, umbrales personalizados |
| [`features_v080_test.dart`](../../test/features_v080_test.dart) | 13 | `app-usage-anomaly`, `load-rising-suspect`, traducciones, `installedWithin` |
| [`usage_baseline_test.dart`](../../test/usage_baseline_test.dart) | 12 | Línea base de uso: mediana, suelos, muestreo, corrupción, iOS |
| [`features_v070_test.dart`](../../test/features_v070_test.dart) | 10 | `vendorSkin`, `AppRisk` v0.7.0, escalada de permisos, `viewMode`, gráfico en PDF |
| [`history_store_test.dart`](../../test/history_store_test.dart) | 8 | Append/recent, retención, línea corrupta, cadena de integridad |
| [`models_test.dart`](../../test/models_test.dart) | 8 | Degradación segura y política de puntaje |
| [`baseline_store_test.dart`](../../test/baseline_store_test.dart) | 7 | Ciclo de vida de apps y migraciones |
| [`strings_test.dart`](../../test/strings_test.dart) | 7 | `resolveLanguage`, `permissionLabel`, `flagLabel`, 5 idiomas |
| [`config_store_test.dart`](../../test/config_store_test.dart) | 6 | Round-trip, corrupción, migraciones de idioma, umbrales |
| [`patch_test.dart`](../../test/patch_test.dart) | 6 | `patch-old` y uso por app |
| [`trend_test.dart`](../../test/trend_test.dart) | 6 | `load-rising` en memoria y disco |
| [`nearby_test.dart`](../../test/nearby_test.dart) | 5 | Persistencia BLE y datos malformados |
| [`pdf_test.dart`](../../test/pdf_test.dart) | 5 | Cabecera, paginación, WinAnsi, `xref`, escapes |
| [`capture_service_test.dart`](../../test/capture_service_test.dart) | 4 | Transición a crítico y `new-apps` |
| [`sha256_test.dart`](../../test/sha256_test.dart) | 4 | Vectores FIPS 180-4 y UTF-8 |
| [`snapshot_json_test.dart`](../../test/snapshot_json_test.dart) | 4 | JSON válido, `schemaVersion`, línea compacta, escapes |
| [`volumes_test.dart`](../../test/volumes_test.dart) | 3 | Volúmenes SD/USB |
| [`device_info_test.dart`](../../test/device_info_test.dart) | 2 | `vendorSkin` presente y ausente |
| [`widget_test.dart`](../../test/widget_test.dart) | 2 | Arranque sin canal nativo y autodetección de idioma |
| [`helpers.dart`](../../test/helpers.dart) | — | `buildSnapshot`, `buildAppRisk` |
| [`integration_test/app_test.dart`](../../integration_test/app_test.dart) | 1 | End-to-end con canal nativo real |
| [`CollectorLogicTest.kt`](../../android/app/src/test/kotlin/com/rootcause/mobileinspector/CollectorLogicTest.kt) | 20 (JVM) | `isSideloaded`, componentes aplanados, `vendorSkin`, `rootIndicators`, `directorySize`, superficie de permisos |

## 6. `scripts/`

| Script | Responsabilidad | Ejecutado por | Estado |
|---|---|---|---|
| [`check-no-internet.sh`](../../scripts/check-no-internet.sh) | Verifica que ningún manifiesto fusionado de release declare `INTERNET`; falla si no revisó nada | `ci.yml` | ⭐⭐⭐ 🟢 |
| [`ci-local.sh`](../../scripts/ci-local.sh) / [`.ps1`](../../scripts/ci-local.ps1) | Réplica local de las puertas de CI | Desarrollador | 🟢 |
| [`emulador.ps1`](../../scripts/emulador.ps1) | Arranca AVD, descarga el último APK universal, instala y abre | Desarrollador (Windows) | 🟢 |
| [`make_app_icons.py`](../../scripts/make_app_icons.py) | Fuente de verdad del ícono: genera Android, iOS y landing | Manual | 🟢 |
| [`docs_to_pdf.py`](../../scripts/docs_to_pdf.py) | Genera los PDF de `docs/system-documentation/` | Manual | 🟢 (añadido con esta documentación) |

## 7. `.github/workflows/`

| Workflow | Disparo | Jobs | Estado |
|---|---|---|---|
| [`ci.yml`](../../.github/workflows/ci.yml) | push/PR a `main`, manual | `quality`, `build-android`, `build-ios` | 🟢 |
| [`release-android.yml`](../../.github/workflows/release-android.yml) | tag `v*`, manual | `release` | 🟢 |
| [`integration-android.yml`](../../.github/workflows/integration-android.yml) | cron `17 4 * * *`, manual | `emulator` | 🟢 |
| [`deploy-landing.yml`](../../.github/workflows/deploy-landing.yml) | push a `main` bajo `landing/**` | `deploy` | 🟢 |

## 8. Otros directorios

| Ruta | Contenido | Estado |
|---|---|---|
| `landing/` | `index.html`, `privacidad.html`, `assets/` (CSS, favicon SVG, 2 capturas, ícono 512) | 🟢 |
| `fastlane/metadata/android/{es,en-US}/` | `short_description.txt`, `full_description.txt` | 🟢 (preparado para F-Droid/IzzyOnDroid) |
| `docs/images/` | 8 capturas de pantalla usadas por el README y los manuales | 🟢 |
| `.idea/` | Configuración de IntelliJ — en `.gitignore` | ⚪ |
| `build/`, `.dart_tool/` | Artefactos de compilación — en `.gitignore` | ⚪ |

## 9. Elementos legado, duplicados o sin uso

Búsqueda deliberada de código muerto. Resultado: el repositorio está
**notablemente limpio**. Lo único que aparece:

| Elemento | Naturaleza | Valoración |
|---|---|---|
| `AppStrings.spanish` | Getter de compatibilidad («algún sitio aún razona en ¿es español?») | 🟡 Documentado como puntual; **sin llamadores** en `lib/` en el commit analizado |
| Migración de `spanish` (bool) → `languageCode` | Compatibilidad con configs de v0.1.x | 🟡 Necesaria; con test propio |
| Migración de `rootcause-language` (archivo suelto) | Compatibilidad con v0.1.x | 🟡 Necesaria; con test propio |
| `_Entry.permissions == null` | Baselines previos a v0.7.0 | 🟡 Necesaria; evita acusar de escalada sin referencia |
| `_Loaded.createdMillis == -1` | Baselines previos a v0.8.0 | 🟡 Necesaria; con test propio |
| `ios/RunnerTests/RunnerTests.swift` | Plantilla de Xcode sin casos propios | 🟡 Sin valor actual; ver [15](15-risks-and-technical-debt.md) |
| `_TrendPainter.shouldRepaint` | Compara `tempSeries` implícitamente vía las otras dos series | ❓ Menor; ver [15](15-risks-and-technical-debt.md) |

**No se encontró** ningún archivo huérfano, ninguna clase sin referencias,
ninguna función privada sin llamador, ni ninguna dependencia declarada y no
usada.

---

**Anterior:** [03 · Arquitectura](03-architecture.md) ·
**Siguiente:** [05 · Referencia técnica](05-technical-reference.md)
