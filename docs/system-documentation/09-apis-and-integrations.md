# 09 · APIs e integraciones

> **El sistema no expone ni consume ninguna API de red.** No hay endpoints
> HTTP, ni webhooks, ni proveedores externos en tiempo de ejecución. Las
> «APIs» del sistema son dos canales `MethodChannel` internos y las APIs
> públicas del sistema operativo.

## 1. Superficie de red: cero

| Comprobación | Resultado |
|---|---|
| Endpoints HTTP expuestos | Ninguno |
| Endpoints HTTP consumidos | Ninguno |
| Webhooks | Ninguno |
| Sockets, WebSocket, gRPC | Ninguno |
| SDK de analítica o *crash reporting* | Ninguno |
| Permiso `android.permission.INTERNET` | **No declarado** en release |
| Verificación automatizada | [`scripts/check-no-internet.sh`](../../scripts/check-no-internet.sh) en cada build de CI |

Sin ese permiso el sistema operativo **impide** cualquier socket saliente.
No es una promesa de la aplicación: es una restricción que hace cumplir el
SO, y el proyecto la verifica sobre el manifiesto **fusionado** de release,
que es el que se instala. Detalle en
[11 · Seguridad](11-security.md#5-el-claim-cero-red-y-su-guardián).

## 2. Canal `rootcause/collectors`

Es el contrato entre el núcleo Dart y cada plataforma. Una sola
implementación registrable en dos contextos (Activity y engine headless).

**Cliente:** [`PlatformCollectors`](../../lib/platform/collectors.dart) ·
**Servidores:**
[`CollectorsChannel`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorsChannel.kt) (Kotlin) y
[`AppDelegate`](../../ios/Runner/AppDelegate.swift) (Swift).

### 2.1 Tabla de métodos

| Método | Argumentos | Retorno | Android | iOS | Si falla |
|---|---|---|---|---|---|
| `collect` | — | `Map` de estado | ✅ | ✅ (parcial) | Snapshot neutro |
| `documentsPath` | — | `String` | ✅ | ✅ | `null` |
| `openSystemScreen` | `screen: String`, `packageName: String?` | `bool` | ✅ 6 pantallas | ⚠️ solo ajustes propios | `false` |
| `clearOwnCache` | — | `int` (bytes liberados) | ✅ | ✅ | `0` |
| `requestBlePermissions` | — | `bool` | ✅ | ❌ `false` | `false` |
| `bleScan` | `seconds: int` | `List<Map>` o `null` | ✅ | ❌ `nil` | `null` |
| `requestNotificationPermissions` | — | `bool` | ✅ | ❌ `false` | `false` |
| `notifyCritical` | `title: String`, `body: String` | `bool` | ✅ | ❌ `false` | `false` |
| `shareFile` | `path`, `mimeType`, `title` | `bool` | ✅ | ❌ `false` | `false` |
| `pickAndReadFile` | — | `String?` | ✅ | ❌ `nil` | `null` |
| `refreshWidget` | — | `null` | ✅ | ❌ (no implementado) | Silencio |
| `configureBackgroundCapture` | `enabled: bool`, `chargingOnly: bool` | `bool` | ✅ | ❌ `false` | `false` |

Un método desconocido devuelve `notImplemented()` en Android y
`FlutterMethodNotImplemented` en iOS; el cliente Dart lo recibe como
`MissingPluginException` y degrada.

### 2.2 Respuesta de `collect` — esquema completo

```jsonc
{
  "memory":  {
    "totalBytes": 8589934592,      // int
    "availableBytes": 3221225472,  // int
    "lowMemory": false             // bool
  },
  "storage": {
    "totalBytes": 128849018880,
    "freeBytes": 42949672960,
    "appCacheBytes": 1048576,
    "volumes": [                   // [] si no hay SD/USB (caso normal)
      { "label": "SD", "totalBytes": 0, "freeBytes": 0, "removable": true }
    ]
  },
  "battery": {
    "levelPercent": 82,            // -1 si no disponible
    "charging": false,
    "temperatureCelsius": 31.5,
    "temperatureAvailable": true,  // false en iOS → regla omitida
    "voltageMillivolts": 4012,
    "healthy": true,
    "healthLabel": "good"
  },
  "network": {
    "connected": true,
    "transport": "wifi",           // wifi|cellular|ethernet|bluetooth|other|none|unknown
    "vpnActive": false,
    "metered": false,
    "downstreamKbps": 0,
    "upstreamKbps": 0,
    "totalRxBytes": 0,
    "totalTxBytes": 0
  },
  "apps": [                        // [] en iOS
    {
      "packageName": "com.ejemplo.app",
      "label": "Ejemplo",
      "versionName": "1.2.3",      // "?" si no disponible
      "dangerousPermissions": ["CAMERA", "RECORD_AUDIO"],
      "grantedPermissions": ["CAMERA"],
      "specialFlags": ["overlay", "accessibility-service"],
      "sideloaded": false,
      "foregroundMillis24h": -1,   // -1 sin acceso de uso
      "rxBytes24h": -1,
      "txBytes24h": -1,
      "iconBase64": ""             // PNG 48px sin prefijo data:
    }
  ],
  "device": {
    "manufacturer": "Ejemplo",
    "model": "Modelo-X",
    "osVersion": "14",
    "sdkInt": 34,                  // 0 en iOS
    "securityPatch": "2026-06-01", // "iOS 17.4" en iOS
    "cpuCores": 8,
    "uptimeMillis": 3600000,
    "rootIndicators": [],
    "appsAuditSupported": true,    // false en iOS
    "vendorSkin": "One UI 8.5",    // "" si Android puro
    "usageAccessGranted": false
  }
}
```

### 2.3 Reglas del contrato

1. **Campos siempre presentes con defaults seguros.** El cliente Dart valida
   tipos y degrada a neutros; nunca crashea por culpa del nativo.
2. **Lo que no se puede observar se declara.** `appsAuditSupported=false`,
   `temperatureAvailable=false`, `-1`, `""`, `[]`.
3. **El nativo entrega evidencia cruda.** Ni `riskScore` ni `severity`
   viajan por el canal: se calculan en Dart.
4. **Un campo añadido no rompe nada.** El cliente ignora lo desconocido.

### 2.4 Diferencias reales de implementación observadas

| Campo | Android | iOS | Efecto |
|---|---|---|---|
| `storage.volumes` | Presente | **Ausente** | `StorageInfo.fromMap` → `[]` |
| `device.vendorSkin` | Presente | **Ausente** | `DeviceInfo.fromMap` → `""` |
| `device.usageAccessGranted` | Presente | **Ausente** | `DeviceInfo.fromMap` → `false` |
| `battery.levelPercent` | Calculado con `level`/`scale` | `batteryLevel × 100`, `-1` si negativo | Equivalente |
| `network.transport` | Detectado | Siempre `"unknown"` | Fila menos informativa |
| `network.totalRx/TxBytes` | `TrafficStats` | Siempre `0` | Fila en `0 B` |

Las tres primeras son ausencias que el contrato absorbe por diseño, no
defectos. Están listadas aquí porque un auditor que compare ambas
implementaciones las encontrará.

## 3. Canal `rootcause/background`

Canal de control **unidireccional** entre el entrypoint Dart headless y el
Worker de Android.

| Método | Dirección | Argumentos | Retorno | Efecto |
|---|---|---|---|---|
| `done` | Dart → Kotlin | — | `null` | Libera el `CountDownLatch`; el Worker destruye el engine y devuelve `Result.success()` |

Se invoca desde un bloque `finally`, de modo que se señaliza **completado**
aunque la captura falle. Si el Worker ya expiró (90 s), el `invokeMethod`
lanza `PlatformException`, que se captura y se ignora.

## 4. APIs del sistema operativo consumidas

### 4.1 Android

| API | Para qué | Requiere |
|---|---|---|
| `ActivityManager.getMemoryInfo` | Memoria total, disponible, `lowMemory` | — |
| `StatFs` sobre `Environment.getDataDirectory()` | Almacenamiento interno | — |
| `StorageManager.getStorageVolume` + `getExternalFilesDirs` | Volúmenes SD/USB | — |
| `Intent.ACTION_BATTERY_CHANGED` (*sticky*) | Nivel, estado, temperatura, voltaje, salud | — |
| `ConnectivityManager` + `NetworkCapabilities` | Transporte, VPN, red medida, ancho de banda | `ACCESS_NETWORK_STATE` |
| `TrafficStats.getTotalRx/TxBytes` | Tráfico acumulado del dispositivo | — |
| `PackageManager.getInstalledPackages(GET_PERMISSIONS)` | Apps y permisos solicitados | `QUERY_ALL_PACKAGES` |
| `PackageInfo.requestedPermissionsFlags` | Permisos **concedidos** | — |
| `PackageManager.getInstallSourceInfo` / `getInstallerPackageName` | Detección de *sideload* | — |
| `ApplicationInfo.loadIcon` + `Bitmap` + `Base64` | Ícono 48 px | — |
| `Settings.Secure` (`ENABLED_ACCESSIBILITY_SERVICES`, `enabled_notification_listeners`) | Capacidades activas | — |
| `DevicePolicyManager.activeAdmins` | Administradores activos | — |
| `AppOpsManager.unsafeCheckOpNoThrow(GET_USAGE_STATS)` | ¿Hay acceso de uso? | — |
| `UsageStatsManager.queryAndAggregateUsageStats` | Tiempo en primer plano 24 h | `PACKAGE_USAGE_STATS` (opt-in) |
| `NetworkStatsManager.queryDetailsForUid` | Datos por app 24 h | Ídem |
| `Build.*` y `android.os.SystemProperties` (reflexión) | Dispositivo, parche, capa de fabricante, *verified boot* | — |
| `BluetoothManager` + `BluetoothLeScanner` | Escaneo BLE | `BLUETOOTH_SCAN` (o ubicación ≤ API 30) |
| `NotificationManager` + `NotificationCompat` | Notificación local | `POST_NOTIFICATIONS` (API 33+) |
| `WorkManager` | Captura periódica | — |
| `AppWidgetManager` + `RemoteViews` | Widget del launcher | — |
| `FileProvider` + `Intent.ACTION_SEND` | Compartir informes | — |
| `Intent.ACTION_OPEN_DOCUMENT` | Selección de backup | — |

> `SystemProperties` se accede por **reflexión** (`Class.forName`), con
> `catch (Throwable)` y devolviendo `null` si falla. Es API oculta: puede
> desaparecer, y el código lo asume — la capa de fabricante es informativa y
> su ausencia solo omite una fila.

### 4.2 iOS

| API | Para qué |
|---|---|
| `ProcessInfo.physicalMemory` · `os_proc_available_memory()` | Memoria |
| `URLResourceValues.volumeTotalCapacity` / `volumeAvailableCapacityForImportantUsage` | Almacenamiento |
| `FileManager` (`cachesDirectory`, enumerador) | Caché propia |
| `UIDevice.batteryLevel` / `batteryState` | Batería |
| `CFNetworkCopySystemProxySettings()["__SCOPED__"]` | Detección de VPN |
| `uname()` + `Mirror` | Identificador de modelo |
| `FileManager.fileExists` + escritura de sonda en `/private/` | Indicios de jailbreak |
| `UIApplication.openSettingsURLString` | Abrir ajustes de la propia app |

## 5. Integraciones de desarrollo y distribución

### 5.1 GitHub Actions

| Workflow | Disparo | Permisos | Qué integra |
|---|---|---|---|
| `ci.yml` | push/PR a `main`, manual | `contents: read` | `actions/checkout`, `actions/setup-java`, `actions/upload-artifact` |
| `release-android.yml` | tag `v*`, manual | `contents: write` | Ídem + `gh release create` |
| `integration-android.yml` | cron `17 4 * * *`, manual | `contents: read` | Ídem + SDK de Android oficial |
| `deploy-landing.yml` | push bajo `landing/**` | `contents: read`, `pages: write`, `id-token: write` | `configure-pages`, `upload-pages-artifact`, `deploy-pages` |

**Todas las *actions* están pinneadas a commit SHA**, no a tags móviles:

| Action | SHA | Versión |
|---|---|---|
| `actions/checkout` | `08eba0b2…` | v4.3.0 |
| `actions/setup-java` | `c5195efe…` | v4.7.1 |
| `actions/upload-artifact` | `ea165f8d…` | v4.6.2 |
| `actions/configure-pages` | `983d7736…` | v5.0.0 |
| `actions/upload-pages-artifact` | `56afc609…` | v3.0.1 |
| `actions/deploy-pages` | `d6db9016…` | v4.0.5 |

Flutter **no** se instala con una action de terceros: se clona el tag exacto
del SDK. Es una reducción deliberada de la cadena de suministro.

### 5.2 GitHub Releases

Artefactos publicados por cada tag `v*`:

| Archivo | Contenido |
|---|---|
| `RootCause-Mobile-Inspector-<v>-android-arm64-v8a.apk` | 64 bits (recomendado) |
| `RootCause-Mobile-Inspector-<v>-android-armeabi-v7a.apk` | 32 bits |
| `RootCause-Mobile-Inspector-<v>-android-universal.apk` | Todas las ABIs |
| `SHA256SUMS.txt` | Hashes de integridad |

Las notas del release las genera el propio workflow, incluyendo el
`SIGNING_MODE` efectivo (`release-key` o `ephemeral-ci-key`).

### 5.3 GitHub Pages

`landing/` se publica como sitio estático. Contiene `index.html`,
`privacidad.html` y `assets/` (CSS, favicon SVG, dos capturas, ícono 512).
Sin scripts de terceros ni recursos externos.

### 5.4 Fastlane *metadata*

`fastlane/metadata/android/{es,en-US}/` con `short_description.txt` y
`full_description.txt`. **No hay `Fastfile` ni automatización de publicación**:
son los textos que exigen F-Droid e IzzyOnDroid, preparados por adelantado
(ver [`docs/DISTRIBUCION.md`](../DISTRIBUCION.md)).

## 6. Reintentos, límites y tiempos de espera

| Operación | Límite / espera | Reintento |
|---|---|---|
| Escaneo BLE | 15 s por defecto, acotado a 1–60 | No |
| Captura en segundo plano | 90 s de espera del latch | `Result.retry()` de WorkManager |
| Periodo del Worker | 15 min (mínimo del SO) | Lo gestiona WorkManager |
| Lectura de archivo elegido | 20 MB | No |
| Refresco del widget | 30 min de respaldo del launcher | Push tras cada captura |
| Auto-captura en primer plano | 1 / 5 / 15 min | No |
| Job `quality` de CI | 30 min | No |
| Job `build-android` de CI | 40 min | No |
| Job `build-ios` de CI | 45 min | No |
| Job de release | 45 min | No |
| Job de integración | 60 min · `adb wait-for-device` acotado a 5 min · boot a 10 min | No |
| Job de landing | 10 min | No |

Los tres *timeouts* del job de integración están comentados en el propio
workflow: sin ellos, un emulador que no arrancaba consumía los 60 minutos
completos sin decir nada.

## 7. Manejo de errores en las integraciones

| Frontera | Error | Tratamiento |
|---|---|---|
| Canal Dart→nativo | `PlatformException` | Valor neutro |
| Canal Dart→nativo | `MissingPluginException` | Valor neutro (caso de test sin nativo) |
| Canal nativo | Método desconocido | `notImplemented()` |
| Colector Android | `Throwable` por sección | `null` → default |
| `openSystemScreen` | `ActivityNotFoundException` | `false` → snackbar «acción no disponible» |
| `shareFile` | `Throwable` | `false` → snackbar |
| BLE | Bluetooth apagado / sin permiso | `null` → estado visible en la UI |
| BLE | `SecurityException` a mitad de escaneo | Se entrega lo visto |
| Notificación | `Throwable` | `false`; el Worker sigue |
| Widget | `Throwable` | No se actualiza; no afecta nada más |
| CI: tag ≠ pubspec | — | El workflow **falla** con `::error::` |
| CI: sin secretos de firma | — | Keystore efímero + `::warning::` |
| CI: sin manifiesto que revisar | — | `check-no-internet.sh` sale con código 2 |
| CI: AVD no creado | — | `::error::` explícito (el `exit 0` de `avdmanager` no se acepta como éxito) |

## 8. Dependencias de proveedores externos

| Proveedor | Para qué | Criticidad | Alternativa |
|---|---|---|---|
| **GitHub** | Código, CI/CD, releases, Pages | Alta para el proyecto, **nula para la app instalada** | Cualquier forja + hospedaje estático |
| **Google (Android SDK / Play Services de la imagen de CI)** | Compilación y emulador | Media | Ninguna práctica |
| **Apple (Xcode)** | Compilación iOS | Media | Ninguna |
| **Maven Central / Google Maven** | `androidx.core-ktx`, `androidx.work` | Media | — |
| **pub.dev** | Solo `flutter_lints` (dev) | Baja | — |

> Una vez instalada, la app **no depende de ningún proveedor**. No hay
> servicio que pueda caerse, licencia que pueda expirar ni endpoint que
> pueda cambiar. Es la consecuencia directa de no tener red.

---

**Anterior:** [08 · Flujo de datos](08-data-flow.md) ·
**Siguiente:** [10 · Configuración](10-configuration.md)
