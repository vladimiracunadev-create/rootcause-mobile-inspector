# 19 · Matriz de trazabilidad

> Permite seguir una funcionalidad desde la interfaz hasta el archivo donde
> se persiste y la prueba que la respalda. Todas las columnas contienen
> nombres literales del repositorio.

**Estado de validación:**
✅ Verificado (hay prueba automatizada que lo cubre y se ejecutó en este
análisis) · 🟡 Parcial (hay prueba, pero no cubre el flujo completo, o la
prueba existe y **no se ejecutó** aquí) · 🔴 Sin prueba automatizada ·
⚪ No aplica.

---

## 1. Matriz principal — reglas del motor

| Funcionalidad | Regla de negocio | Interfaz | Módulo | Función / clase | Persistencia | Prueba | Documento | Estado |
|---|---|---|---|---|---|---|---|---|
| Presión de memoria | Disponible < 20 % → advertencia; < 10 % o `lowMemory` → crítico | Resumen → tarjeta de hallazgo | `core/rule_engine.dart` | `RuleEngine._memory` | `memory` en el historial | `rule_engine_test` (3) | [06 §2.1](06-deep-code-explanation.md) | ✅ |
| Almacenamiento bajo | Libre < 15 % → advertencia; < 5 % → crítico | Resumen + botón «Liberar espacio» | `core/rule_engine.dart` | `RuleEngine._storage` | `storage` | `rule_engine_test` (2) | [06 §2.1](06-deep-code-explanation.md) | ✅ |
| Temperatura de batería | ≥ 40 °C advertencia; ≥ 45 °C crítico. **Omitida si `temperatureAvailable == false`** | Resumen + botón «Uso de batería» | `core/rule_engine.dart` | `RuleEngine._battery` | `battery` | `rule_engine_test` (3) | [06 §2.2](06-deep-code-explanation.md) | ✅ |
| Salud de batería | `healthy == false` → advertencia. Ausencia de dato ≠ enfermedad | Resumen | `core/rule_engine.dart` | `RuleEngine._battery` | `battery.healthLabel` | `rule_engine_test` | [06 §2.2](06-deep-code-explanation.md) | ✅ |
| Apps riesgosas | ≥ 1 app con puntaje ≥ 8 → advertencia; ≥ 5 → crítico | Resumen + Señaladas | `core/rule_engine.dart` | `RuleEngine._apps` | `apps[].riskScore` | `rule_engine_test` (3) | [06 §2.3](06-deep-code-explanation.md) | ✅ |
| Apps nuevas | ≥ 1 app instalada desde la captura anterior → advertencia. **Transitorio** | Resumen | `core/baseline_store.dart` + `rule_engine.dart` | `diffAndUpdate` → `_newApps` | `rootcause-apps-baseline.json` | `baseline_store_test` (7), `capture_service_test` (2) | [06 §4](06-deep-code-explanation.md) | ✅ |
| Escalada de permisos | Una app conocida gana permisos peligrosos → advertencia | Resumen | `core/baseline_store.dart` | `AppPermGain` → `_permEscalation` | `packages[].permissions` | `features_v070_test` (3) | [06 §2.5](06-deep-code-explanation.md) | ✅ |
| Consumo anómalo por app | ≥ 3× la mediana propia, sobre el suelo → advertencia; **+ capacidad activa → crítico** | Resumen | `core/usage_baseline.dart` | `updateAndDetect` → `_usageAnomaly` | `rootcause-usage-baseline.json` | `usage_baseline_test` (12), `features_v080_test` (4) | [06 §3](06-deep-code-explanation.md) | ✅ |
| Correlación temporal | Hay `load-rising` **y** ≥ 1 app instalada en 12 h → advertencia | Resumen | `core/rule_engine.dart` | `_trendSuspects` + `installedWithin` | `createdMillis`, `firstSeenMillis` | `features_v080_test` (4+4) | [06 §2.7](06-deep-code-explanation.md) | ✅ |
| Indicios de root | ≥ 1 indicador → advertencia. **Indicio, no prueba** | Resumen + Dispositivo | `CollectorLogic.kt` + `rule_engine.dart` | `rootIndicators` → `_rootIndicators` | `device.rootIndicators` | `rule_engine_test` (1), `CollectorLogicTest` (5, JVM) | [06 §16.5](06-deep-code-explanation.md) | 🟡 (los JVM no se ejecutaron aquí) |
| Parche antiguo | ≥ 180 días advertencia; ≥ 365 crítico. **Omitida si no parsea** | Resumen + botón «Actualizar sistema» | `core/rule_engine.dart` | `_patchAge` | `device.securityPatch` | `patch_test` (4) | [06 §2.8](06-deep-code-explanation.md) | ✅ |
| Carga en ascenso | Caída sostenida ≥ 15 pts en ≤ 6 h, con ≥ 4 puntos | Resumen + Historial | `core/rule_engine.dart` | `_trend` + `_sustainedDrop` | `rootcause-history.jsonl` | `trend_test` (6) | [06 §2.9](06-deep-code-explanation.md) | ✅ |

## 2. Matriz — captura y persistencia

| Funcionalidad | Regla de negocio | Interfaz | Módulo | Función | Persistencia | Prueba | Documento | Estado |
|---|---|---|---|---|---|---|---|---|
| Captura manual | Colecta → baselines → reglas → persiste | Botón ↻ | `platform/capture_service.dart` | `capture` | 3 archivos | `capture_service_test` (7) | [06 §7](06-deep-code-explanation.md) | ✅ |
| Auto-captura | Temporizador de N minutos; `0` lo apaga | Configuración | `main.dart` | `_applyAutoRefresh` | `autoRefreshMinutes` | 🔴 | [06 §13](06-deep-code-explanation.md) | 🔴 |
| Captura en segundo plano | WorkManager ≥ 15 min, opcional solo-cargando | Configuración | `BackgroundCaptureWorker.kt` + `main.dart` | `configure`, `backgroundCapture()` | Los mismos 3 archivos | 🔴 | [06 §16.7](06-deep-code-explanation.md) | 🔴 |
| Transición a crítico | Alerta solo si la captura anterior **no** era crítica | Notificación | `platform/capture_service.dart` | `wentCritical` | — | `capture_service_test` (2) | [06 §7](06-deep-code-explanation.md) | ✅ |
| Reevaluar tras cambiar un ajuste | Aplica los umbrales nuevos **sin** recapturar y **sin** perder el contexto de la captura | Configuración | `platform/capture_service.dart` + `main.dart` | `CaptureOutcome.reevaluate`, `_updateConfig` | — | `capture_service_test` (3) | [15 · R-02](15-risks-and-technical-debt.md) | ✅ |
| Alerta de app nueva riesgosa | App nueva con severidad ≠ normal o *sideload* | Notificación | `capture_service.dart` + `main.dart` | `riskyNewApps` | — | 🟡 indirecto | [06 §13.2](06-deep-code-explanation.md) | 🟡 |
| Historial local | Retención de 500 capturas, la más reciente primero | Historial | `core/history_store.dart` | `append`, `recent`, `_trim` | `rootcause-history.jsonl` | `history_store_test` (4) | [06 §5](06-deep-code-explanation.md) | ✅ |
| Cadena de integridad | `hash = SHA-256(contenido + prevHash)` | Informe PDF | `core/history_store.dart` + `core/sha256.dart` | `_sealHash`, `verifyChain`, `sha256Hex` | `hash`, `prevHash` | `history_store_test` (4), `sha256_test` (4) | [06 §5–6](06-deep-code-explanation.md) | ✅ |
| Baseline de apps | Primera captura en silencio; poda de desinstaladas | (implícito) | `core/baseline_store.dart` | `diffAndUpdate` | `rootcause-apps-baseline.json` | `baseline_store_test` (7) | [06 §4](06-deep-code-explanation.md) | ✅ |
| Línea base de uso | Solo muestras > 24 h; mínimo 3; mediana | (implícito) | `core/usage_baseline.dart` | `updateAndDetect`, `_median` | `rootcause-usage-baseline.json` | `usage_baseline_test` (12) | [06 §3](06-deep-code-explanation.md) | ✅ |
| Configuración persistente | Defaults seguros; config corrupto no crashea | Configuración | `core/config_store.dart` | `load`, `save`, `fromMap` | `rootcause-config.json` | `config_store_test` (6) | [06 §9](06-deep-code-explanation.md) | ✅ |
| Registro local de errores | Últimas 20 entradas; nunca se envía | Acerca | `core/crash_log.dart` | `record`, `read`, `clear` | `rootcause-crashlog.txt` | 🔴 | [06 §13.1](06-deep-code-explanation.md) | 🔴 |

## 3. Matriz — evidencia y export

| Funcionalidad | Regla de negocio | Interfaz | Módulo | Función | Persistencia | Prueba | Documento | Estado |
|---|---|---|---|---|---|---|---|---|
| Export JSON forense | Ids neutrales al idioma; `schemaVersion`; sin ícono | Botón exportar | `core/snapshot_json.dart` | `toMap`, `toJson` | `rootcause-snapshot-<ts>.json` + portapapeles | `snapshot_json_test` (4), `volumes_test` (1) | [06 §10](06-deep-code-explanation.md) | ✅ |
| Informe forense PDF | Veredicto, hallazgos, métricas, tendencia, integridad | Configuración → Evidencia | `ui/report.dart` + `ui/pdf.dart` | `buildForensicReportPdf`, `PdfDocument` | `rootcause-informe-<ts>.pdf` | `pdf_test` (5), `features_v070_test` (1) | [06 §14](06-deep-code-explanation.md) | ✅ |
| Copia de seguridad | Configuración + los 5 archivos de evidencia, en un JSON con versión de formato | Configuración → Evidencia | `platform/evidence_service.dart` | `writeBackup` | `rootcause-backup-<ts>.json` | `evidence_service_test` (3) | [06 §11](06-deep-code-explanation.md) | ✅ |
| Restauración | Valida **antes** de escribir; rutas de destino fijas | Configuración → Evidencia | `platform/evidence_service.dart` | `restoreBackup` | Los 6 archivos | `evidence_service_test` (3) | [06 §11](06-deep-code-explanation.md) | ✅ |
| Borrado de evidencia | Exige confirmación; **conserva** la configuración | Configuración → Evidencia | `platform/evidence_service.dart` + `main.dart` | `wipeEvidence`, `_wipe` | Borra 5 archivos + 3 prefijos | `evidence_service_test` (4) | [06 §11](06-deep-code-explanation.md) | ✅ |
| Compartir por el sistema | Comparte el SO, no la app; `FileProvider` limitado | *Share sheet* | `CollectorsChannel.kt` | `shareFile` | — | 🔴 | [09 §2](09-apis-and-integrations.md) | 🔴 |

## 4. Matriz — colectores y contrato del canal

| Dato | Origen Android | Origen iOS | Modelo Dart | Prueba | Estado |
|---|---|---|---|---|---|
| Memoria | `ActivityManager.getMemoryInfo` | `ProcessInfo` + `os_proc_available_memory` | `MemoryInfo` | `models_test` | 🟡 (iOS sin prueba) |
| Almacenamiento | `StatFs` sobre `getDataDirectory` | `URLResourceValues` | `StorageInfo` | `models_test` | 🟡 |
| Volúmenes SD/USB | `StorageManager.getStorageVolume` | **No emitido** → `[]` | `VolumeInfo` | `volumes_test` (3) | ✅ |
| Batería | `ACTION_BATTERY_CHANGED` | `UIDevice.battery*` | `BatteryInfo` | `models_test`, `rule_engine_test` | 🟡 |
| Red | `ConnectivityManager` + `TrafficStats` | `CFNetworkCopySystemProxySettings` | `NetworkStatus` | `models_test` | 🟡 |
| Apps y permisos | `PackageManager.getInstalledPackages` | **No soportado** → `[]` | `AppRisk` | `models_test` (5) | ✅ |
| Permisos concedidos | `requestedPermissionsFlags` | ⚪ | `grantedPermissions` | `features_v070_test` (2) | ✅ |
| Capacidades activas | `Settings.Secure` + `DevicePolicyManager` | ⚪ | `activeCapabilities` | `features_v070_test`, `CollectorLogicTest` (3, JVM) | 🟡 |
| *Sideload* | `getInstallSourceInfo` | ⚪ | `sideloaded` | `models_test`, `CollectorLogicTest` (3, JVM) | 🟡 |
| Tiempo en pantalla 24 h | `UsageStatsManager` | ⚪ | `foregroundMillis24h` | `patch_test` (2) | ✅ |
| Datos por app 24 h | `NetworkStatsManager` | ⚪ | `rxBytes24h`, `txBytes24h` | `features_v070_test` (2) | ✅ |
| Ícono de app | `loadIcon` → PNG → Base64 | ⚪ | `iconBase64` | 🔴 | 🔴 |
| Capa del fabricante | `SystemProperties` (reflexión) | **No emitido** → `""` | `vendorSkin` | `device_info_test` (2), `CollectorLogicTest` (4, JVM) | ✅ |
| Parche de seguridad | `Build.VERSION.SECURITY_PATCH` | `"iOS <versión>"` | `securityPatch` | `patch_test` (4) | ✅ |
| Indicios de root | `su` + `test-keys` + *verified boot* | Rutas + escritura fuera del sandbox | `rootIndicators` | `CollectorLogicTest` (5, JVM) | 🟡 |
| Acceso de uso | `AppOpsManager` | **No emitido** → `false` | `usageAccessGranted` | `patch_test` (1) | ✅ |
| Escaneo BLE | `BluetoothLeScanner` | **No soportado** → `nil` | `NearbyDevice` | `nearby_test` (5) | ✅ |

## 5. Matriz — interfaz

| Pestaña | Modos | Widget | Datos que consume | Prueba | Estado |
|---|---|---|---|---|---|
| Resumen | simple · normal · avanzado | `SummaryScreen` | `Snapshot`, `Verdict` | `app_test` (integración) | 🟡 |
| Apps | normal · avanzado | `AppsScreen`, `AppCard` | `List<AppRisk>` | 🔴 | 🔴 |
| Señaladas | simple · normal · avanzado | `FlaggedAppsScreen` | `List<AppRisk>` | `app_test` | 🟡 **R-13** |
| Red | normal · avanzado | `NetworkScreen` | `NetworkStatus` | 🔴 | 🔴 |
| Almacenamiento | normal · avanzado | `StorageScreen` | `StorageInfo` | 🔴 | 🔴 |
| Dispositivo | normal · avanzado | `DeviceScreen` | `DeviceInfo` | 🔴 | 🔴 |
| Cercanía | avanzado | `NearbyScreen` | `NearbySession` | 🟡 (núcleo sí) | 🟡 |
| Historial | normal · avanzado | `HistoryScreen`, `_TrendPainter` | `List<HistoryRow>` | 🔴 | 🔴 |
| Configuración | simple · normal · avanzado | `SettingsScreen` | `AppConfig` | `app_test` | 🟡 |
| Acerca | normal · avanzado | `AboutScreen` | `Meta`, crashlog | 🔴 | 🔴 |
| Introducción | primera vez | `OnboardingScreen` | `AppStrings` | 🟡 vía `app_test` | 🟡 |
| Widget del launcher | ⚪ | `RootCauseWidgetProvider` | Última línea del historial | 🔴 | 🔴 **R-06** |

## 6. Matriz — requisitos no funcionales

| Requisito | Cómo se cumple | Verificación | Estado |
|---|---|---|---|
| **Cero red saliente** | El manifiesto no declara `INTERNET` | `check-no-internet.sh` sobre el manifiesto fusionado, en cada build de CI | 🟡 (control presente; **no ejecutado** en este análisis) |
| **Cero dependencias de producción** | `pubspec.yaml` sin dependencias externas | Inspección | ✅ |
| **Nunca crashea por el nativo** | Degradación en 3 barreras | `models_test` (2), `widget_test` (1) | ✅ |
| **Evidencia verificable** | Cadena SHA-256 | `history_store_test` (4), `sha256_test` (4) | ✅ |
| **5 idiomas con autodetección** | `AppStrings` + `resolveLanguage` | `strings_test` (7), `widget_test` (1) | ✅ |
| **Una sola política de captura** | `CaptureService` compartido | `capture_service_test` (7) | ✅ |
| **Compatibilidad hacia atrás de los datos** | Migración al leer en cada *store* | 6 tests de migración | ✅ |
| **Retención acotada** | 500 / 48 / 300 / 20 | `history_store_test`, `usage_baseline_test` | 🟡 (cercanía y crashlog sin prueba) |
| **Permisos sensibles opt-in** | Apagados por defecto; se piden al activar | Inspección | 🟡 |
| **Accesibilidad** | `Semantics` en el veredicto, el gráfico y las tarjetas de app | 🔴 | 🔴 |
| **Formato y análisis limpios** | Puertas de CI | `dart format`, `flutter analyze` — **ejecutados** | ✅ |

## 7. Trazabilidad inversa: de un archivo a lo que sostiene

| Si tocas… | Puedes romper | Ejecuta como mínimo |
|---|---|---|
| `core/models.dart` | Todas las reglas y el export | `flutter test` completo |
| `core/rule_engine.dart` | Veredictos y comparabilidad histórica | `rule_engine_test`, `trend_test`, `patch_test`, `features_v0*` |
| `core/snapshot_json.dart` | **La verificación de TODO el historial ya escrito** | `snapshot_json_test`, `history_store_test` |
| `core/history_store.dart` | Historial, tendencia, widget, informe | `history_store_test`, `trend_test` |
| `core/usage_baseline.dart` | `app-usage-anomaly` | `usage_baseline_test`, `features_v080_test` |
| `core/baseline_store.dart` | `new-apps`, `perm-escalation`, `load-rising-suspect` | `baseline_store_test`, `features_v0*` |
| `core/config_store.dart` | Umbrales, idioma, modos | `config_store_test`, `features_v070_test` |
| `platform/capture_service.dart` | La captura completa, en primer y segundo plano | `capture_service_test` + integración |
| `ui/strings*.dart` | Textos de todos los hallazgos | `strings_test`, `features_v080_test` |
| `AndroidCollectors.kt` | Todos los datos de Android | Integración en emulador |
| `CollectorLogic.kt` | *Sideload*, root, capa, capacidades activas | `CollectorLogicTest` (JVM) |
| `proguard-rules.pro` | **El arranque de la app en release** | Instalar un APK release real |
| `AndroidManifest.xml` | Permisos y el claim central | `check-no-internet.sh` |

## 8. Cobertura de la matriz — resumen

| Bloque | Filas | ✅ | 🟡 | 🔴 |
|---|---|---|---|---|
| Reglas del motor | 12 | 11 | 1 | 0 |
| Captura y persistencia | 12 | 8 | 1 | 3 |
| Evidencia y export | 6 | 5 | 0 | 1 |
| Colectores | 17 | 8 | 8 | 1 |
| Interfaz | 12 | 0 | 5 | 7 |
| No funcionales | 11 | 7 | 3 | 1 |
| **Total** | **70** | **39** | **18** | **13** |

**Lectura del resultado.** El **91 %** de las reglas del motor está
plenamente verificado, frente al **0 %** de la interfaz. La cobertura no es
uniforme por descuido: sigue deliberadamente el valor de decisión de cada
módulo.

El dato que conviene retener es la coincidencia entre esta matriz y
[15 · Riesgos](15-risks-and-technical-debt.md): **los dos hallazgos de
prioridad 1 (R-01 y R-02) caían exactamente sobre filas marcadas 🔴**. Donde
había pruebas no aparecieron defectos; donde no las había, aparecieron los
dos únicos que importaban.

Esa correlación se usó como criterio al corregirlos: el bloque de evidencia
pasa del **33 %** al **83 %** de filas plenamente verificadas, y las tres
filas que cambiaron de 🔴 a ✅ —copia de seguridad, restauración y borrado—
son justo las que sostienen los derechos de supresión y portabilidad del
usuario.

---

**Anterior:** [18 · Guía para un nuevo desarrollador](18-new-developer-guide.md) ·
**Volver al índice:** [README](README.md)
