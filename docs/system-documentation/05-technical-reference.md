# 05 · Referencia técnica

> Catálogo de símbolos para consulta puntual. Todos los nombres son
> literales del código, buscables con `grep`.

## Índice

1. [Constantes del producto](#1-constantes-del-producto)
2. [Constantes y umbrales del motor de reglas](#2-constantes-y-umbrales-del-motor-de-reglas)
3. [Constantes de las líneas base](#3-constantes-de-las-líneas-base)
4. [Constantes de la capa nativa](#4-constantes-de-la-capa-nativa)
5. [Tipos de datos y estructuras](#5-tipos-de-datos-y-estructuras)
6. [Enumeraciones y estados](#6-enumeraciones-y-estados)
7. [Catálogo de funciones y métodos](#7-catálogo-de-funciones-y-métodos)
8. [Ids de hallazgo](#8-ids-de-hallazgo-catálogo-completo)
9. [Señales especiales por app](#9-señales-especiales-specialflags)
10. [Rutas, canales y métodos](#10-rutas-canales-y-métodos)
11. [Archivos de configuración y datos](#11-archivos-de-configuración-y-datos)
12. [Variables de entorno](#12-variables-de-entorno)
13. [Comandos](#13-comandos)
14. [Códigos de error y salida](#14-códigos-de-error-y-salida)

---

## 1. Constantes del producto

Archivo: [`lib/meta.dart`](../../lib/meta.dart) · clase `Meta`

| Constante | Tipo | Valor |
|---|---|---|
| `Meta.productName` | `String` | `RootCause Mobile Inspector` |
| `Meta.version` | `String` | `0.8.0` |
| `Meta.author` | `String` | `Vladimir Acuña` |
| `Meta.repository` | `String` | URL del repositorio en GitHub |
| `Meta.license` | `String` | `Apache-2.0` |

Otras constantes de identidad:

| Constante | Dónde | Valor |
|---|---|---|
| `applicationId` / `namespace` | `android/app/build.gradle.kts` | `com.rootcause.mobileinspector` |
| `version` | `pubspec.yaml` | `0.8.0+10` (semver + build number) |
| `SnapshotJson.schemaVersion` | `lib/core/snapshot_json.dart` | `1` |
| `EvidenceService.backupFormatVersion` | `lib/platform/evidence_service.dart` | `1` |

> **Riesgo de deriva:** la versión aparece en `pubspec.yaml`, `lib/meta.dart`,
> el banner del README y varios badges. El workflow de release solo verifica
> `pubspec.yaml` contra el tag. Ver [15 · Riesgos](15-risks-and-technical-debt.md).

## 2. Constantes y umbrales del motor de reglas

Archivo: [`lib/core/rule_engine.dart`](../../lib/core/rule_engine.dart)

### `RuleThresholds` — configurable por el usuario

| Campo | Tipo | Valor por defecto | Configurable en UI |
|---|---|---|---|
| `memoryWarningRatio` | `double` | `0.20` | Sí (1–50 %) |
| `memoryCriticalRatio` | `double` | `0.10` | Sí (1 % … warning−1) |
| `storageWarningRatio` | `double` | `0.15` | Sí (1–50 %) |
| `storageCriticalRatio` | `double` | `0.05` | Sí (1 % … warning−1) |
| `batteryTempWarningCelsius` | `double` | `40.0` | Sí (30 °C … crítico−1) |
| `batteryTempCriticalCelsius` | `double` | `45.0` | Sí (warning+1 … 60 °C) |
| `riskyAppScoreThreshold` | `int` | `8` | No |
| `riskyAppsCriticalCount` | `int` | `5` | No |
| `patchWarningDays` | `int` | `180` | No |
| `patchCriticalDays` | `int` | `365` | No |

### Constantes estáticas de `RuleEngine`

| Constante | Tipo | Valor | Para qué |
|---|---|---|---|
| `installCorrelationWindow` | `Duration` | 12 h | Ventana de correlación de `load-rising-suspect` |
| `trendMinPoints` | `int` | `4` | Puntos mínimos de la serie de tendencia |
| `trendWindow` | `Duration` | 6 h | Antigüedad máxima de las capturas de la serie |
| `trendStepTolerancePct` | `int` | `2` | Mejora máxima tolerada por paso (ruido) |
| `trendDropPct` | `int` | `15` | Caída total mínima, en puntos porcentuales |

### Pesos del puntaje

Método `_weight`: `normal → 0`, `warning → 3`, `critical → 10`.
El puntaje del veredicto es la suma; la severidad es el **máximo**.

### Puntaje de riesgo por app

Calculado en `AppRisk.fromMap` ([`models.dart`](../../lib/core/models.dart)):

| Condición | Suma |
|---|---|
| Cada permiso peligroso **solicitado** | +1 |
| `specialFlags` contiene `overlay` | +3 |
| `specialFlags` contiene `installs-packages` | +3 |
| `specialFlags` contiene `device-admin` (declarado) | +2 |
| `sideloaded == true` | +2 |
| `specialFlags` contiene `accessibility-service` (**activo**) | +4 |
| `specialFlags` contiene `notification-listener` (**activo**) | +3 |
| `specialFlags` contiene `device-admin-active` (**activo**) | +4 |

Umbrales derivados: `score >= 12` → `critical`; `score >= 8` → `warning`;
resto → `normal`.

## 3. Constantes de las líneas base

Archivo: [`lib/core/usage_baseline.dart`](../../lib/core/usage_baseline.dart)

| Constante | Tipo | Valor | Justificación en el código |
|---|---|---|---|
| `baselineLag` | `Duration` | 24 h | Las ventanas del SO son móviles de 24 h; solo lo anterior es independiente |
| `minBaselineSamples` | `int` | `3` | Sin 3 muestras independientes la regla se omite |
| `anomalyFactor` | `double` | `3.0` | Multiplicador mínimo sobre la mediana propia |
| `dataFloorBytes` | `int` | 50 MB | Por debajo, un múltiplo alto es ruido |
| `screenFloorMillis` | `int` | 30 min | Ídem para tiempo en pantalla |
| `sampleInterval` | `Duration` | 1 h (parámetro) | Evita engordar el archivo con auto-captura de 5 min |
| `maxSamplesPerApp` | `int` | `48` (parámetro) | 48 h de cobertura |

Otras retenciones:

| Constante | Archivo | Valor |
|---|---|---|
| `HistoryStore.maxRows` | `history_store.dart` | `500` capturas |
| `NearbyStore.maxDevices` | `nearby_store.dart` | `300` dispositivos |
| `CrashLog.maxEntries` | `crash_log.dart` | `20` entradas |
| `NearbySession.persistentMinScans` | `nearby.dart` | `3` escaneos |
| `NearbySession.persistentMinSpan` | `nearby.dart` | 10 minutos |
| `HistoryStore.recent(limit:)` | `history_store.dart` | `60` por defecto |

## 4. Constantes de la capa nativa

Archivo: [`CollectorLogic.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorLogic.kt)

| Constante | Tipo | Contenido |
|---|---|---|
| `TRUSTED_INSTALLERS` | `Set<String>` | 6 instaladores: `com.android.vending`, `com.google.android.feedback`, `com.amazon.venezia`, `com.huawei.appmarket`, `com.sec.android.app.samsungapps`, `org.fdroid.fdroid` |
| `DANGEROUS_PERMISSIONS` | `Set<String>` | 32 permisos peligrosos de Android (cámara, micrófono, ubicación, contactos, SMS, llamadas, almacenamiento, media, sensores, calendario, Bluetooth, notificaciones) |
| `SU_PATHS` | `List<String>` | 7 rutas donde suele quedar el binario `su` |

Otras constantes nativas:

| Constante | Archivo | Valor |
|---|---|---|
| `CollectorsChannel.NAME` | `CollectorsChannel.kt` | `rootcause/collectors` |
| `CollectorsChannel.BLE_REQUEST_CODE` | idem | `7401` |
| `CollectorsChannel.NOTIF_REQUEST_CODE` | idem | `7402` |
| `NotificationHelper.CHANNEL_ID` | `NotificationHelper.kt` | `rootcause-alerts` |
| `NotificationHelper.NOTIFICATION_ID` | idem | `7403` |
| `MainActivity.PICK_FILE_REQUEST` | `MainActivity.kt` | `7404` |
| `MainActivity.PICK_MAX_BYTES` | idem | 20 MB |
| `BackgroundCapture.WORK_NAME` | `BackgroundCaptureWorker.kt` | `rootcause-background-capture` |
| Periodo del Worker | idem | 15 minutos (mínimo del SO) |
| Espera del `CountDownLatch` | idem | 90 segundos |
| Canal de control del Worker | `main.dart` / `BackgroundCaptureWorker.kt` | `rootcause/background` |
| `updatePeriodMillis` del widget | `rootcause_widget_info.xml` | `1800000` (30 min) |
| Tamaño del ícono de app en el canal | `AndroidCollectors.kt` | 48 × 48 px PNG Base64 |
| Duración por defecto del escaneo BLE | `collectors.dart` / `CollectorsChannel.kt` | 15 s (acotado a 1–60) |

### Geometría del PDF

Archivo: [`lib/ui/pdf.dart`](../../lib/ui/pdf.dart)

| Constante | Valor | Nota |
|---|---|---|
| `PdfDocument.pageWidth` | `595` pt | A4 |
| `PdfDocument.pageHeight` | `842` pt | A4 |
| `PdfDocument.margin` | `50` pt | — |

Tamaños de texto: título 20, encabezado 14, párrafo 11, regla 9.

### Paleta del semáforo

Archivo: [`lib/ui/theme.dart`](../../lib/ui/theme.dart)

| Constante | Valor | Uso |
|---|---|---|
| `severityGreen` | `0xFF2E9E5B` | `Severity.normal` |
| `severityYellow` | `0xFFC9A227` | `Severity.warning` |
| `severityRed` | `0xFFC0392B` | `Severity.critical` |

El widget nativo del launcher usa su propia paleta equivalente:
`0x43A047` / `0xFB8C00` / `0xE53935`.

## 5. Tipos de datos y estructuras

### `Snapshot` — [`models.dart`](../../lib/core/models.dart)

| Campo | Tipo | Origen |
|---|---|---|
| `timestampMillis` | `int` | Reloj de Dart al invocar `collect` |
| `memory` | `MemoryInfo` | `map['memory']` |
| `storage` | `StorageInfo` | `map['storage']` |
| `battery` | `BatteryInfo` | `map['battery']` |
| `network` | `NetworkStatus` | `map['network']` |
| `apps` | `List<AppRisk>` | `map['apps']` |
| `device` | `DeviceInfo` | `map['device']` |

### `MemoryInfo`

| Campo | Tipo | Derivados |
|---|---|---|
| `totalBytes`, `availableBytes` | `int` | `usedBytes` (nunca negativo), `availableRatio` (0.0 si total = 0) |
| `lowMemory` | `bool` | Fuerza `mem-pressure` crítico |

### `StorageInfo` y `VolumeInfo`

| Campo | Tipo | Nota |
|---|---|---|
| `totalBytes`, `freeBytes`, `appCacheBytes` | `int` | `freeRatio` derivado |
| `volumes` | `List<VolumeInfo>` | Vacío si no hay SD/USB — caso normal |
| `VolumeInfo.label` | `String` | Default `'SD'` |
| `VolumeInfo.removable` | `bool` | — |

### `BatteryInfo`

| Campo | Tipo | Nota |
|---|---|---|
| `levelPercent` | `int` | `-1` si el SO no lo entrega |
| `charging` | `bool` | `CHARGING` o `FULL` |
| `temperatureCelsius` | `double` | Décimas de grado ÷ 10 |
| `temperatureAvailable` | `bool` | **`false` en iOS** → regla omitida |
| `voltageMillivolts` | `int` | — |
| `healthy` | `bool` | `true` ante `null` (ausencia ≠ enfermedad) |
| `healthLabel` | `String` | `good`, `overheat`, `dead`, `over-voltage`, `failure`, `cold`, `unknown` |

### `NetworkStatus`

| Campo | Tipo | Valores |
|---|---|---|
| `connected` | `bool` | — |
| `transport` | `String` | `wifi`, `cellular`, `ethernet`, `bluetooth`, `other`, `none`, `unknown` (iOS) |
| `vpnActive`, `metered` | `bool` | — |
| `downstreamKbps`, `upstreamKbps` | `int` | Estimación del SO |
| `totalRxBytes`, `totalTxBytes` | `int` | Acumulado del dispositivo (`TrafficStats`); `0` en iOS |

### `AppRisk`

| Campo | Tipo | Nota |
|---|---|---|
| `packageName`, `label`, `versionName` | `String` | Default `'?'` |
| `dangerousPermissions` | `List<String>` | Sin prefijo `android.permission.` |
| `grantedPermissions` | `List<String>` | Subconjunto **concedido ahora** |
| `specialFlags` | `List<String>` | Ver §9 |
| `sideloaded` | `bool` | Añade el flag `sideloaded` si faltaba |
| `riskScore` | `int` | Calculado en Dart |
| `severity` | `Severity` | Derivada del puntaje |
| `foregroundMillis24h` | `int` | `-1` sin acceso de uso |
| `rxBytes24h`, `txBytes24h` | `int` | `-1` sin acceso de uso |
| `iconBase64` | `String` | PNG 48 px, sin prefijo `data:`; `''` si no hay |
| `dataBytes24h` | `int` (getter) | `rx + tx`, o `-1` si alguno falta |
| `activeCapabilities` | `List<String>` (getter) | Las tres capacidades activas presentes |

### `DeviceInfo`

| Campo | Tipo | Nota |
|---|---|---|
| `manufacturer`, `model`, `osVersion` | `String` | — |
| `sdkInt` | `int` | `0` en iOS |
| `securityPatch` | `String` | `YYYY-MM-DD` en Android; `iOS <versión>` en iOS |
| `cpuCores`, `uptimeMillis` | `int` | — |
| `rootIndicators` | `List<String>` | Vacío = sin indicios |
| `appsAuditSupported` | `bool` | **`false` en iOS** |
| `vendorSkin` | `String` | `''` si Android puro o no disponible |
| `usageAccessGranted` | `bool` | `false` si no se concedió |

### `Finding` y `Verdict`

| Clase | Campo | Tipo | Nota |
|---|---|---|---|
| `Finding` | `id` | `String` | Clave estable, neutral al idioma |
| | `severity` | `Severity` | — |
| | `args` | `List<String>` | Evidencia posicional; ver §8 |
| `Verdict` | `severity` | `Severity` | Máximo de los hallazgos |
| | `score` | `int` | Suma de pesos |
| | `findings` | `List<Finding>` | En el orden de evaluación |

### `AppConfig` — [`config_store.dart`](../../lib/core/config_store.dart)

| Campo | Tipo | Default | Efecto |
|---|---|---|---|
| `languageCode` | `String` | `''` | `''` = automático; `es`/`en`/`pt`/`it`/`fr` |
| `viewMode` | `String` | `'simple'` | `simple` / `normal` / `advanced`; un valor inválido cae al default |
| `autoRefreshMinutes` | `int` | `5` | `0` apaga la auto-captura |
| `backgroundCapture` | `bool` | `false` | Programa/cancela el Worker |
| `backgroundChargingOnly` | `bool` | `true` | Restringe el Worker a «cargando» |
| `notifyCritical` | `bool` | `true` | Habilita la notificación local |
| `nearbyHistory` | `bool` | `false` | Persiste el histórico BLE por días |
| `onboardingSeen` | `bool` | `false` | Oculta la introducción |
| `memoryWarningPct` | `int` | `20` | → `RuleThresholds` |
| `memoryCriticalPct` | `int` | `10` | → `RuleThresholds` |
| `storageWarningPct` | `int` | `15` | → `RuleThresholds` |
| `storageCriticalPct` | `int` | `5` | → `RuleThresholds` |
| `batteryTempWarningCelsius` | `int` | `40` | → `RuleThresholds` |
| `batteryTempCriticalCelsius` | `int` | `45` | → `RuleThresholds` |

### Estructuras de las líneas base y el historial

| Clase | Campos |
|---|---|
| `HistoryRow` | `timestampMillis`, `severity`, `score`, `memAvailablePct`, `storageFreePct`, `riskyApps`, `batteryTempC` (`-1` = no disponible) |
| `ChainReport` | `total`, `sealed`, `intact` |
| `BaselineDiff` | `newApps`, `updatedApps`, `removedPackages`, `permissionGains`, `isEmpty` |
| `AppPermGain` | `app` (`AppRisk`), `gained` (`List<String>`) |
| `AppUsageAnomaly` | `app`, `metric`, `baselineValue`, `currentValue`, `factor` (getter), `hasActiveCapability` (getter) |
| `CaptureOutcome` | `snapshot`, `verdict`, `history`, `wentCritical`, `baselineDiff`, `riskyNewApps` (getter) |
| `NearbyDevice` | `address`, `name`, `rssi`, `seenScans`, `firstSeenMillis`, `lastSeenMillis` |
| `NearbyDayRecord` | `address`, `name`, `daysSeen`, `lastSeenMillis` |

## 6. Enumeraciones y estados

| Enum | Archivo | Valores | Nota |
|---|---|---|---|
| `Severity` | `models.dart` | `normal`, `warning`, `critical` | El orden importa: se compara por `.index` |
| `UsageMetric` | `usage_baseline.dart` | `data`, `screen` | `data` tiene prioridad al detectar |
| `AppLang` | `strings.dart` | `es`, `en`, `pt`, `it`, `fr` | El orden es el del selector |
| `NearbyStatus` | `screens/nearby.dart` | `idle`, `scanning`, `denied`, `unsupported` | Denegado y no-soportado son visibles, no silencios |

Estados representados como cadenas (no enums):

| Concepto | Valores válidos | Dónde se valida |
|---|---|---|
| `viewMode` | `simple`, `normal`, `advanced` | `AppConfig.fromMap` y `_visibleTabs` |
| `screen` de `openSystemScreen` | `free-space`, `battery`, `app-details`, `usage-access`, `system-update`, `settings` | `CollectorsChannel.openSystemScreen` |
| `transport` | ver §5 | Producido por el nativo |
| `healthLabel` | ver §5 | `AndroidCollectors.healthLabel` |

## 7. Catálogo de funciones y métodos

### 7.1 `RuleEngine.evaluate`

| Campo | Detalle |
|---|---|
| **Archivo** | [`lib/core/rule_engine.dart`](../../lib/core/rule_engine.dart) |
| **Firma** | `Verdict evaluate(Snapshot snapshot, {List<HistoryRow> history = const [], List<AppRisk> newApps = const [], List<AppPermGain> permGains = const [], List<AppUsageAnomaly> usageAnomalies = const [], Set<String> recentInstalls = const {}})` |
| **Propósito** | Única entrada pública del motor: aplica las 11 familias y compone el veredicto |
| **Parámetros** | `snapshot`: estado actual · `history`: capturas previas, la más reciente primero · `newApps`: apps nuevas del baseline · `permGains`: escaladas de permisos · `usageAnomalies`: anomalías de consumo · `recentInstalls`: paquetes instalados en la ventana de correlación |
| **Retorna** | `Verdict` con severidad máxima, puntaje acumulado y hallazgos |
| **Excepciones** | Ninguna. Función total: cualquier entrada produce un `Verdict` |
| **Efectos secundarios** | **Ninguno**. Es pura y síncrona |
| **Invocada por** | `CaptureService.capture`, `_InspectorHomeState._updateConfig` |
| **Invoca** | `_memory`, `_storage`, `_battery`, `_apps`, `_newApps`, `_permEscalation`, `_usageAnomaly`, `_rootIndicators`, `_patchAge`, `_trend`, `_trendSuspects`, `_weight` |
| **Ejemplo** | `final v = RuleEngine(thresholds: config.thresholds).evaluate(snapshot, history: prior);` |
| **Riesgos al modificar** | Cambiar el orden de los hallazgos cambia el orden en la UI y en el JSON. Cambiar `_weight` invalida la comparabilidad histórica del puntaje. Añadir un id nuevo exige añadirlo a `findings.dart` en **los 5 idiomas** o el texto caerá al fallback |

### 7.2 `CaptureService.capture`

| Campo | Detalle |
|---|---|
| **Archivo** | [`lib/platform/capture_service.dart`](../../lib/platform/capture_service.dart) |
| **Firma** | `Future<CaptureOutcome> capture({required AppConfig config, String? directoryPath})` |
| **Propósito** | Ciclo completo: colectar → baselines → reglas → persistir → detectar transición a crítico |
| **Parámetros** | `config`: umbrales e idioma · `directoryPath`: sandbox; con `null` se evalúa en vivo **sin** persistir |
| **Retorna** | `CaptureOutcome` |
| **Excepciones** | Ninguna hacia fuera; `FileSystemException` se captura internamente |
| **Efectos secundarios** | Escribe historial, baseline de apps y línea base de uso |
| **Invocada por** | `_InspectorHomeState._refresh` y `backgroundCapture()` |
| **Riesgos al modificar** | Es el punto que garantiza «una sola política». Duplicar esta lógica en el Worker reintroduciría la divergencia que el diseño evita. El orden `diffAndUpdate` → `installedWithin` es obligatorio |

### 7.3 `HistoryStore.append` / `verifyChain` / `recent`

| Método | Firma | Efectos | Riesgos al modificar |
|---|---|---|---|
| `append` | `Future<void> append(Map<String, Object?> capture)` | Crea el directorio, lee el hash previo, sella, anexa y recorta a `maxRows` | El hash es de `jsonEncode` del mapa: **cualquier cambio en el orden de claves rompe la verificación de capturas anteriores** |
| `verifyChain` | `Future<ChainReport> verifyChain()` | Solo lectura | Las líneas previas a v0.5.0 (sin `hash`) cuentan como no selladas y reinician el encadenado |
| `recent` | `Future<List<HistoryRow>> recent({int limit = 60})` | Solo lectura | Devuelve **la más reciente primero**; invertirlo rompería `_trend` y la comparación A→B |

### 7.4 `BaselineStore.diffAndUpdate` / `installedWithin`

| Método | Firma | Comportamiento clave |
|---|---|---|
| `diffAndUpdate` | `Future<BaselineDiff> diffAndUpdate(List<AppRisk> current, {required int nowMillis, required bool auditSupported})` | Con `auditSupported == false` devuelve diff vacío. La **primera** ejecución inicializa en silencio y marca `createdMillis` |
| `installedWithin` | `Future<Set<String>> installedWithin(Duration window, {required int nowMillis})` | Excluye las entradas cuyo `firstSeenMillis == createdMillis` (inicialización) |

### 7.5 `UsageBaselineStore.updateAndDetect`

| Campo | Detalle |
|---|---|
| **Firma** | `Future<List<AppUsageAnomaly>> updateAndDetect(List<AppRisk> apps, {required int nowMillis, required bool auditSupported})` |
| **Retorna** | Anomalías ordenadas: primero las que tienen capacidad activa, luego por consumo actual descendente |
| **Efectos** | Reescribe `rootcause-usage-baseline.json` con **solo** las apps de la captura actual |
| **Nunca lanza** | Devuelve lista vacía si no hay soporte, no hay apps o falla el disco |
| **Riesgos al modificar** | Reducir `baselineLag` por debajo de 24 h contaminaría la línea base con la propia ventana medida; bajar `minBaselineSamples` produciría falsos positivos en teléfonos recién instalados |

### 7.6 `PlatformCollectors` — los 12 métodos del puente

| Método | Firma | Devuelve si falla |
|---|---|---|
| `collect` | `Future<Snapshot> collect()` | Snapshot neutro con `timestampMillis` real |
| `documentsPath` | `Future<String?> documentsPath()` | `null` |
| `openSystemScreen` | `Future<bool> openSystemScreen(String screen, {String? packageName})` | `false` |
| `clearOwnCache` | `Future<int> clearOwnCache()` | `0` |
| `requestBlePermissions` | `Future<bool> requestBlePermissions()` | `false` |
| `bleScan` | `Future<List<Object?>?> bleScan({int seconds = 15})` | `null` |
| `requestNotificationPermissions` | `Future<bool> requestNotificationPermissions()` | `false` |
| `notifyCritical` | `Future<bool> notifyCritical({required String title, required String body})` | `false` |
| `shareFile` | `Future<bool> shareFile({required String path, required String mimeType, required String title})` | `false` |
| `pickAndReadFile` | `Future<String?> pickAndReadFile()` | `null` |
| `refreshWidget` | `Future<void> refreshWidget()` | Silencio |
| `configureBackgroundCapture` | `Future<bool> configureBackgroundCapture({required bool enabled, required bool chargingOnly})` | `false` |

Todos capturan `PlatformException` y `MissingPluginException`. **Ninguno
propaga excepciones**: es lo que permite que los tests de widget corran sin
canal nativo.

### 7.7 `CollectorLogic` (Kotlin) — lógica testeable en JVM

| Función | Firma | Comportamiento |
|---|---|---|
| `isSideloaded` | `fun isSideloaded(installer: String?): Boolean` | `true` si el instalador es nulo, vacío o no está en `TRUSTED_INSTALLERS` |
| `packagesFromFlattenedComponents` | `fun packagesFromFlattenedComponents(raw: String?): Set<String>` | Parte por `:`, toma lo anterior a `/`, descarta vacíos. Nunca devuelve `null` |
| `vendorSkin` | `fun vendorSkin(prop: (String) -> String?): String` | Decodifica One UI (`mayor*10000 + menor*100`), MIUI, ColorOS, EMUI, OxygenOS. `""` si no reconoce |
| `rootIndicators` | `fun rootIndicators(suPathExists, buildTags, verifiedBootState, bootloaderFlashLocked): List<String>` | Rutas `su`, `build:test-keys`, `verifiedboot:<estado>` si no es verde, `bootloader-unlocked` si `flash.locked == "0"` |
| `directorySize` | `fun directorySize(dir: File): Long` | Recorrido **iterativo** con `ArrayDeque` (una caché profunda no debe agotar la pila); un directorio ilegible aporta 0 |

### 7.8 Funciones de presentación

| Función | Archivo | Firma | Nota |
|---|---|---|---|
| `formatBytes` | `widgets.dart` | `String formatBytes(int bytes)` | B / KB / MB / GB / TB, 1 decimal |
| `formatUptime` | `widgets.dart` | `String formatUptime(int millis)` | `Nd Hh Mm` o `Hh Mm` |
| `formatTimestamp` | `widgets.dart` | `String formatTimestamp(int millis)` | `YYYY-MM-DD HH:MM:SS`, hora local |
| `severityColor` | `theme.dart` | `Color severityColor(Severity s)` | Paleta del semáforo |
| `resolveLanguage` | `strings.dart` | `AppLang resolveLanguage(String code, {required String deviceLanguageCode})` | Código explícito → idioma del equipo → inglés |
| `languageCodeOf` / `languageNativeName` | `strings.dart` | `String …(AppLang)` | ISO 639-1 / nombre en su propia lengua |
| `findingTitle` / `findingDetail` / `findingReco` | `strings/findings.dart` | `String …(Finding f)` | Traducen por `f.id`; el fallback de `detail` es `args.join(', ')` |
| `permissionLabel` / `flagLabel` | `strings/permissions.dart` | `String …(String)` | Constante Android → lenguaje humano |
| `buildForensicReportPdf` | `report.dart` | `Uint8List buildForensicReportPdf({strings, snapshot, verdict, history, chain})` | Informe completo listo para compartir |
| `sha256Hex` | `sha256.dart` | `String sha256Hex(String input)` | UTF-8 → hex minúscula |

### 7.9 API de `PdfDocument`

`title`, `heading`, `paragraph({bold})`, `bullet`, `spacer([height])`,
`rule`, `chart(series, colors)`, `table(headers, rows)`, `build()`.

`build()` devuelve `Uint8List` con un PDF 1.4 válido: catálogo, páginas,
fuentes estándar-14 (Helvetica y Helvetica-Bold, no embebidas), contenidos,
tabla `xref` y `trailer`. Codificación WinAnsi; los glifos fuera de ese
juego que usa el informe (`→`, `≥`, `≤`) se sustituyen por su equivalente
ASCII.

## 8. Ids de hallazgo (catálogo completo)

Los ids son **estables y neutrales al idioma**: viajan sin traducir al JSON
forense para que la evidencia sea comparable entre dispositivos y con la
edición Windows.

| id | Severidades | `args[0]` | `args[1]` | `args[2]` | Regla |
|---|---|---|---|---|---|
| `mem-pressure` | warning · critical | % disponible | — | — | `_memory` |
| `storage-low` | warning · critical | % libre | — | — | `_storage` |
| `battery-temp` | warning · critical | °C con 1 decimal | — | — | `_battery` |
| `battery-health` | warning | `healthLabel` | — | — | `_battery` |
| `risky-apps` | warning · critical | nº de apps | hasta 3 nombres | — | `_apps` |
| `new-apps` | warning | nº de apps | hasta 3 nombres | nº riesgosas | `_newApps` |
| `perm-escalation` | warning | nº de apps | `App (+n)` × 3 | — | `_permEscalation` |
| `app-usage-anomaly` | warning · critical | nº de apps | `App (×n)` × 3 | `1` si hay capacidad activa | `_usageAnomaly` |
| `load-rising-suspect` | warning | nº de apps | hasta 3 nombres | — | `_trendSuspects` |
| `root-indicators` | warning | nº de indicadores | lista separada por comas | — | `_rootIndicators` |
| `patch-old` | warning · critical | días de antigüedad | fecha del parche | — | `_patchAge` |
| `load-rising` | warning | `memory` o `storage` | % inicial | % final | `_trend` |

> **Nota sobre el conteo.** Son **12 ids** producidos por **11 familias**:
> `load-rising` puede emitirse dos veces en una misma captura (memoria y
> almacenamiento) porque las series son independientes.

Notación de `app-usage-anomaly`: `×n` con el múltiplo redondeado cuando el
factor es ≥ 2; `×∞` cuando la línea base era cero — «no lo hacía antes».

## 9. Señales especiales (`specialFlags`)

| Flag | Origen | Puntos | Significado |
|---|---|---|---|
| `overlay` | Declara `SYSTEM_ALERT_WINDOW` | +3 | Puede dibujar sobre otras apps |
| `installs-packages` | Declara `REQUEST_INSTALL_PACKAGES` | +3 | Puede instalar otras apps |
| `device-admin` | Declara `BIND_DEVICE_ADMIN` | +2 | Declara capacidad de administrador |
| `sideloaded` | Instalador no confiable o ausente | +2 | Fuera de una tienda conocida |
| `accessibility-service` | Está en `ENABLED_ACCESSIBILITY_SERVICES` | **+4** | **Activo**: puede leer la pantalla |
| `notification-listener` | Está en `enabled_notification_listeners` | **+3** | **Activo**: puede leer notificaciones |
| `device-admin-active` | Está en `DevicePolicyManager.activeAdmins` | **+4** | **Activo**: administra el dispositivo |

Los tres últimos son `activeCapabilities`: capacidades **concedidas y en
uso**, no simples declaraciones de manifiesto. Son el vector clásico de
stalkerware y por eso pesan más y se muestran en rojo y arriba en la
tarjeta de la app.

## 10. Rutas, canales y métodos

**No hay endpoints HTTP ni rutas de red.** La app no declara `INTERNET`.

### Canal `rootcause/collectors`

Ver el contrato completo en
[09 · APIs e integraciones](09-apis-and-integrations.md) y en
[`docs/ARCHITECTURE.md`](../ARCHITECTURE.md#el-contrato-del-methodchannel).

### Canal `rootcause/background`

| Método | Dirección | Payload | Respuesta |
|---|---|---|---|
| `done` | Dart → Kotlin | — | `null`; libera el `CountDownLatch` del Worker |

### Pantallas del sistema (`openSystemScreen`)

| `screen` | Intent Android | iOS |
|---|---|---|
| `free-space` | `StorageManager.ACTION_MANAGE_STORAGE` | No disponible |
| `battery` | `Intent.ACTION_POWER_USAGE_SUMMARY` | No disponible |
| `app-details` | `Settings.ACTION_APPLICATION_DETAILS_SETTINGS` + `package:` | No disponible |
| `usage-access` | `Settings.ACTION_USAGE_ACCESS_SETTINGS` | No disponible |
| `system-update` | `android.settings.SYSTEM_UPDATE_SETTINGS` | No disponible |
| `settings` | `Settings.ACTION_SETTINGS` | Ajustes de la propia app |

En iOS **solo** se puede abrir la pantalla de ajustes de la propia app; el
resto devuelve `false` y la UI muestra `strings.actionUnavailable`.

### Rutas de navegación de la app

No hay `Navigator` con rutas nombradas. La navegación es un `TabBarView`
gobernado por `_visibleTabs`; el único cambio de pantalla completa es la
introducción de primera vez.

## 11. Archivos de configuración y datos

### Del repositorio

| Archivo | Qué configura |
|---|---|
| `pubspec.yaml` | Nombre, descripción, versión, SDK, dependencias |
| `analysis_options.yaml` | `flutter_lints`, sin reglas personalizadas activas |
| `.markdownlint-cli2.jsonc` | Reglas de linting de Markdown |
| `android/app/build.gradle.kts` | Namespace, Java 17, firma, R8, dependencias, `sourceSets` de test |
| `android/settings.gradle.kts` | AGP 9.0.1, Kotlin 2.3.20 |
| `android/gradle.properties` | Memoria de la JVM, AndroidX |
| `android/app/proguard-rules.pro` | Reglas R8 (causa raíz del crash de v0.2.0) |
| `android/local.properties` | Rutas locales del SDK — **no versionado** |
| `AndroidManifest.xml` × 3 | Permisos y componentes por variante |
| `ios/Runner/Info.plist` | Bundle, orientaciones, escena |
| `.github/workflows/*.yml` | CI/CD |
| `.gitignore` | Incluye `*.jks`, `*.keystore`, `key.properties` |

### Del dispositivo (sandbox)

| Archivo | Formato | Contenido | En backup | Se borra con «Borrar evidencia» |
|---|---|---|---|---|
| `rootcause-config.json` | JSON | `AppConfig` | ✅ | ❌ (deliberado: borrar evidencia no es resetear) |
| `rootcause-history.jsonl` | JSON Lines | Capturas selladas | ✅ | ✅ |
| `rootcause-apps-baseline.json` | JSON | Apps conocidas | ✅ | ✅ |
| `rootcause-usage-baseline.json` | JSON | Series de consumo por app | ✅ | ✅ |
| `rootcause-nearby.json` | JSON | Histórico BLE por días | ✅ | ✅ |
| `rootcause-crashlog.txt` | Texto | Últimos 20 errores | ✅ | ✅ |
| `rootcause-snapshot-<ts>.json` | JSON | Export forense | ❌ | ✅ (por prefijo) |
| `rootcause-informe-<ts>.pdf` | PDF | Informe forense | ❌ | ✅ (por prefijo) |
| `rootcause-backup-<ts>.json` | JSON | Backup | ❌ | ✅ (por prefijo) |
| `rootcause-language` | Texto | Idioma de v0.1.x | ❌ | ❌ (se borra al guardar config) |

Detalle campo a campo en [07 · Base de datos](07-database.md).

## 12. Variables de entorno

**En ejecución: ninguna.** La app no lee variables de entorno.

### De build (Android release)

Leídas en `android/app/build.gradle.kts`:

| Variable | Obligatoria | Valor de ejemplo (ficticio) | Efecto si falta |
|---|---|---|---|
| `ANDROID_KEYSTORE_PATH` | No | `/tmp/release.jks` | Se usa la firma **debug** |
| `ANDROID_KEYSTORE_PASSWORD` | Con la anterior | `********` | Firma inválida |
| `ANDROID_KEY_ALIAS` | Con la anterior | `rootcause` | Firma inválida |
| `ANDROID_KEY_PASSWORD` | Con la anterior | `********` | Firma inválida |

### De CI

| Variable | Dónde | Valor |
|---|---|---|
| `FLUTTER_VERSION` | `ci.yml`, `release-android.yml`, `integration-android.yml` | `3.44.6` |
| `ANDROID_API` | `integration-android.yml` | `34` |
| `ANDROID_HOME` / `ANDROID_SDK_ROOT` / `ANDROID_AVD_HOME` | `integration-android.yml` | Resueltos por búsqueda, no por ruta fija |
| `SIGNING_MODE` | `release-android.yml` | `release-key` o `ephemeral-ci-key` |
| `RELEASE_VERSION` | `release-android.yml` | Derivada del tag o del `pubspec.yaml` |
| `GH_TOKEN` | `release-android.yml` | `${{ github.token }}` |

### Secretos de GitHub (nunca en el repositorio)

`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`. Si no están configurados, el
workflow genera un keystore **efímero** (RSA 4096, 3650 días) y avisa con
`::warning::`.

## 13. Comandos

| Comando | Qué hace |
|---|---|
| `flutter pub get` | Resuelve dependencias |
| `dart format --output=none --set-exit-if-changed lib test` | Puerta de formato |
| `flutter analyze` | Análisis estático |
| `flutter test` | 139 tests unitarios y de widget |
| `flutter test integration_test` | Test end-to-end con canal nativo |
| `flutter run` | Ejecuta en dispositivo/emulador |
| `flutter build apk --release` | APK universal |
| `flutter build apk --release --split-per-abi` | APKs por arquitectura |
| `flutter build ios --release --no-codesign` | Build iOS sin firma |
| `cd android && ./gradlew :app:testDebugUnitTest` | 20 tests JVM de la capa nativa |
| `bash scripts/check-no-internet.sh` | Guardián del claim «cero red» |
| `./scripts/ci-local.sh` · `.\scripts\ci-local.ps1` | Réplica local de CI |
| `.\scripts\emulador.ps1` | Emulador + APK del último release |
| `python scripts/make_app_icons.py` | Regenera los íconos |
| `python scripts/docs_to_pdf.py` | Regenera los PDF de esta documentación |

Referencia ampliada (incluye `adb` y `gh`) en
[`docs/COMMANDS.md`](../COMMANDS.md).

## 14. Códigos de error y salida

El sistema **no define códigos de error de aplicación**: los fallos degradan
a valores neutros. Los únicos códigos formales son de herramientas.

| Código | Origen | Significado |
|---|---|---|
| `0` | `check-no-internet.sh` | Ningún manifiesto de release declara `INTERNET` |
| `1` | `check-no-internet.sh` | **Se encontró `INTERNET`** — el claim está roto |
| `2` | `check-no-internet.sh` | No había manifiesto que revisar (no se aprueba lo que no se revisó) |
| `1` | `release-android.yml` | El tag no coincide con `pubspec.yaml` |
| `1` | `integration-android.yml` | SDK/AVD/emulador no disponibles |
| `Result.retry()` | `BackgroundCaptureWorker` | La captura no completó en 90 s |
| `MissingPluginException` | Canal Dart | No hay lado nativo (tests de widget) |
| `PlatformException` | Canal Dart | El nativo devolvió error |
| `notImplemented()` | `CollectorsChannel` | Método desconocido del canal |

Valores centinela usados como «no disponible»:

| Valor | Dónde | Significado |
|---|---|---|
| `-1` | `foregroundMillis24h`, `rxBytes24h`, `txBytes24h`, `batteryTempC`, `levelPercent` | El SO no lo entregó |
| `''` | `vendorSkin`, `iconBase64` | No disponible; la UI omite la fila |
| `'?'` | `label`, `versionName`, nombre BLE | Valor por defecto de `_asString` |
| `false` | `appsAuditSupported`, `temperatureAvailable`, `usageAccessGranted` | Capacidad ausente en la plataforma |
| `[]` | `volumes`, `rootIndicators`, `apps` | Vacío legítimo, no error |
| `-1` | `_Loaded.createdMillis` | Baseline previo a v0.8.0 |
| `null` | `_Entry.permissions` | Baseline previo a v0.7.0 |

---

**Anterior:** [04 · Mapa del código](04-code-map.md) ·
**Siguiente:** [06 · Explicación profunda del código](06-deep-code-explanation.md)
