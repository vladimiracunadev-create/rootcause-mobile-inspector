# 07 · Base de datos y persistencia

> **El sistema NO utiliza una base de datos.** No hay SQLite, ni Room, ni
> `sqflite`, ni `SharedPreferences`, ni ningún SGBD local o remoto. Este
> documento describe el mecanismo de persistencia que sí existe, con el mismo
> nivel de detalle que se esperaría de un esquema relacional.

## 1. Motor de persistencia

| Aspecto | Realidad del sistema |
|---|---|
| Motor | **Archivos planos** (JSON, JSON Lines y texto) sobre `dart:io` |
| Ubicación | Sandbox privado de la app: `context.filesDir` (Android) · *Documents* (iOS) |
| Obtención de la ruta | Método `documentsPath` del canal `rootcause/collectors` — evita depender del plugin `path_provider` |
| Concurrencia | Escritor único por archivo dentro de un mismo proceso |
| Transacciones | No hay. Escrituras atómicas a nivel de llamada (`writeAsString(..., flush: true)`) |
| Cifrado en reposo | Ninguno propio; se delega en el cifrado del dispositivo |
| Backup del SO | No se declaran reglas de `allowBackup`; se usa el comportamiento por defecto de Android |
| Acceso remoto | Imposible: la app no declara `INTERNET` |

### Por qué no hay SGBD

Decisión documentada en [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md):

> «JSON Lines vs sqflite → Cero deps nativas extra; el volumen (500 capturas)
> no justifica SQL.»

Consecuencias reales, en ambos sentidos:

| A favor | En contra |
|---|---|
| Cero dependencias nativas adicionales | Sin consultas: filtrar exige releer el archivo |
| Formato inspeccionable con cualquier editor | Sin índices ni transacciones multi-archivo |
| Un backup es copiar texto | Sin control de concurrencia entre procesos |
| El widget nativo lee la última línea sin librerías | El coste de lectura crece con la retención |

## 2. Configuración necesaria

**Ninguna.** No hay cadena de conexión, credenciales, puerto, esquema a
crear ni migración a ejecutar. Los archivos se crean cuando hacen falta
(`await file.parent.create(recursive: true)`), y si no existen, cada *store*
devuelve su valor por defecto.

## 3. Inventario de archivos («tablas»)

| Archivo | Formato | Escrito por | Leído por | Retención |
|---|---|---|---|---|
| `rootcause-config.json` | JSON | `ConfigStore.save` | `ConfigStore.load`, `RootCauseWidgetProvider.widgetLang` | Sin límite (1 objeto) |
| `rootcause-history.jsonl` | JSON Lines | `HistoryStore.append` | `HistoryStore.recent` / `verifyChain`, `RootCauseWidgetProvider.lastCapture` | 500 líneas |
| `rootcause-apps-baseline.json` | JSON | `BaselineStore._save` | `BaselineStore._load` | Apps instaladas actuales |
| `rootcause-usage-baseline.json` | JSON | `UsageBaselineStore._save` | `UsageBaselineStore._load` | 48 muestras por app |
| `rootcause-nearby.json` | JSON | `NearbyStore._save` | `NearbyStore.load` | 300 dispositivos |
| `rootcause-crashlog.txt` | Texto | `CrashLog.record` | `CrashLog.read`, pestaña Acerca | 20 entradas |
| `rootcause-snapshot-<ts>.json` | JSON | `_export` | El usuario | Sin límite (se borran con «Borrar evidencia») |
| `rootcause-informe-<ts>.pdf` | PDF | `_generateReport` | El usuario | Ídem |
| `rootcause-backup-<ts>.json` | JSON | `EvidenceService.writeBackup` | `restoreBackup` | Ídem |
| `rootcause-language` | Texto | *(ninguno)* | `ConfigStore.load` (migración) | Legado v0.1.x; se borra al guardar |

## 4. Diccionario de datos

### 4.1 `rootcause-config.json`

Objeto único. Producido por `AppConfig.toMap`; consumido por
`AppConfig.fromMap`.

| Clave | Tipo | Nulo | Default | Validación | Descripción |
|---|---|---|---|---|---|
| `languageCode` | string | No | `""` | Se acepta cualquier string; `resolveLanguage` filtra | `""` = automático |
| `viewMode` | string | No | `"simple"` | Debe estar en `{simple, normal, advanced}`; si no, default | Modo de visualización |
| `autoRefreshMinutes` | int | No | `5` | Numérico; UI ofrece 0/1/5/15 | `0` apaga la auto-captura |
| `backgroundCapture` | bool | No | `false` | — | Programa el Worker |
| `backgroundChargingOnly` | bool | No | `true` | — | Restringe el Worker a «cargando» |
| `notifyCritical` | bool | No | `true` | — | Notificación local |
| `nearbyHistory` | bool | No | `false` | — | Persiste el histórico BLE |
| `onboardingSeen` | bool | No | `false` | — | Introducción ya mostrada |
| `memoryWarningPct` | int | No | `20` | UI: 1–50, siempre > crítico | Umbral |
| `memoryCriticalPct` | int | No | `10` | UI: 1 … warning−1 | Umbral |
| `storageWarningPct` | int | No | `15` | UI: 1–50, siempre > crítico | Umbral |
| `storageCriticalPct` | int | No | `5` | UI: 1 … warning−1 | Umbral |
| `batteryTempWarningCelsius` | int | No | `40` | UI: 30 … crítico−1 | Umbral |
| `batteryTempCriticalCelsius` | int | No | `45` | UI: warning+1 … 60 | Umbral |

Clave legada aceptada en lectura: `spanish` (bool) → `languageCode`.

> **Nota de integridad.** Los rangos de los umbrales los impone la **UI**
> (`SettingsScreen._stepper`), no `AppConfig.fromMap`. Un archivo editado a
> mano con `memoryCriticalPct > memoryWarningPct` se carga sin error; el
> motor seguiría funcionando (la rama crítica gana por precedencia), pero la
> semántica quedaría invertida. Riesgo R-07 en
> [15](15-risks-and-technical-debt.md).

### 4.2 `rootcause-history.jsonl`

**Una captura por línea.** Cada línea es el mapa de `SnapshotJson.toMap`
más `prevHash` y `hash`.

#### Nivel raíz

| Clave | Tipo | Descripción |
|---|---|---|
| `schemaVersion` | int | `1` |
| `timestampMillis` | int | **Clave lógica** — epoch ms de la captura |
| `verdict` | objeto | `{severity, score}` |
| `findings` | array | `[{id, severity, args}]` |
| `memory` | objeto | Ver 4.2.1 |
| `storage` | objeto | Ver 4.2.2 |
| `battery` | objeto | Ver 4.2.3 |
| `network` | objeto | Ver 4.2.4 |
| `apps` | array | Ver 4.2.5 |
| `device` | objeto | Ver 4.2.6 |
| `baselineChanges` | objeto | Opcional; solo si el diff no está vacío |
| `prevHash` | string | Hash de la captura anterior; `""` en la primera |
| `hash` | string | **SHA-256 hex** del resto de la línea |

#### 4.2.1 `memory`

| Clave | Tipo | Descripción |
|---|---|---|
| `totalBytes` | int | RAM total |
| `availableBytes` | int | RAM disponible |
| `lowMemory` | bool | Flag del SO |

#### 4.2.2 `storage`

| Clave | Tipo | Descripción |
|---|---|---|
| `totalBytes` | int | Total del volumen de datos |
| `freeBytes` | int | Libre |
| `appCacheBytes` | int | Caché propia de RootCause |
| `volumes` | array | `[{label, totalBytes, freeBytes, removable}]`; vacío si no hay SD/USB |

#### 4.2.3 `battery`

| Clave | Tipo | Descripción |
|---|---|---|
| `levelPercent` | int | `-1` si no disponible |
| `charging` | bool | `CHARGING` o `FULL` |
| `temperatureCelsius` | double | Décimas ÷ 10 |
| `temperatureAvailable` | bool | **`false` en iOS** |
| `voltageMillivolts` | int | — |
| `healthy` | bool | `true` si `good` o `unknown` |
| `healthLabel` | string | `good` · `overheat` · `dead` · `over-voltage` · `failure` · `cold` · `unknown` |

#### 4.2.4 `network`

| Clave | Tipo | Descripción |
|---|---|---|
| `connected` | bool | Hay red activa |
| `transport` | string | `wifi` · `cellular` · `ethernet` · `bluetooth` · `other` · `none` · `unknown` |
| `vpnActive` | bool | Transporte VPN presente |
| `metered` | bool | Red medida |
| `downstreamKbps` / `upstreamKbps` | int | Estimación del SO |
| `totalRxBytes` / `totalTxBytes` | int | Acumulado del dispositivo; `0` en iOS |

#### 4.2.5 `apps[]`

| Clave | Tipo | Descripción |
|---|---|---|
| `packageName` | string | **Clave lógica** de la app |
| `label` | string | Nombre visible |
| `versionName` | string | `"?"` si no disponible |
| `riskScore` | int | Calculado en Dart |
| `severity` | string | `normal` · `warning` · `critical` |
| `sideloaded` | bool | Instalador no confiable o ausente |
| `dangerousPermissions` | array\<string\> | Solicitados, sin prefijo |
| `grantedPermissions` | array\<string\> | Concedidos ahora |
| `specialFlags` | array\<string\> | Ver [05 §9](05-technical-reference.md#9-señales-especiales-specialflags) |
| `foregroundMillis24h` | int | `-1` sin acceso de uso |
| `rxBytes24h` | int | **Clave ausente** si no disponible |
| `txBytes24h` | int | **Clave ausente** si no disponible |

`iconBase64` **no se exporta**: es binario y pesado; la evidencia forense es
textual y comparable.

#### 4.2.6 `device`

| Clave | Tipo | Descripción |
|---|---|---|
| `manufacturer` · `model` · `osVersion` | string | Identificación |
| `sdkInt` | int | API de Android; `0` en iOS |
| `securityPatch` | string | `YYYY-MM-DD` (Android) · `iOS <versión>` |
| `cpuCores` · `uptimeMillis` | int | — |
| `rootIndicators` | array\<string\> | Rutas y señales |
| `appsAuditSupported` | bool | **`false` en iOS** |
| `vendorSkin` | string | `""` si Android puro |
| `usageAccessGranted` | bool | Acceso de uso concedido |

#### 4.2.7 `baselineChanges` (opcional)

| Clave | Tipo | Descripción |
|---|---|---|
| `new` | array\<string\> | Paquetes nuevos |
| `updated` | array\<string\> | Paquetes con versión cambiada |
| `removed` | array\<string\> | Paquetes desaparecidos |
| `permissionGains` | array | `[{packageName, gained: [...]}]` |

### 4.3 `rootcause-apps-baseline.json`

| Clave | Tipo | Descripción |
|---|---|---|
| `createdMillis` | int | Instante de **inicialización** del baseline; `-1` en archivos previos a v0.8.0 |
| `packages` | objeto | Mapa `packageName → entrada` |

Entrada por paquete:

| Clave | Tipo | Descripción |
|---|---|---|
| `firstSeenMillis` | int | Primera aparición observada |
| `versionName` | string | `"?"` si el formato antiguo no la tenía |
| `permissions` | array\<string\> | Permisos peligrosos registrados |

**Formato legado aceptado:** si el valor de un paquete es un número en lugar
de un objeto, se interpreta como `firstSeenMillis` (formato v0.3/v0.4) y se
migra con `versionName = "?"` y `permissions = null` (que **no acusa** de
escalada en ese turno).

### 4.4 `rootcause-usage-baseline.json`

| Clave | Tipo | Descripción |
|---|---|---|
| `packages` | objeto | Mapa `packageName → array de muestras` |

Muestra (claves abreviadas a propósito, para no inflar el archivo):

| Clave | Tipo | Descripción |
|---|---|---|
| `t` | int | Epoch ms de la muestra |
| `d` | int | Datos rx+tx en 24 h; `-1` si no disponible |
| `f` | int | Milisegundos en primer plano en 24 h; `-1` si no disponible |

Reglas de integridad aplicadas al cargar: las muestras se **ordenan por
`t`**; las entradas sin `t` numérico se descartan; las apps con lista vacía
no se persisten.

### 4.5 `rootcause-nearby.json`

| Clave | Tipo | Descripción |
|---|---|---|
| `devices` | array | Lista de dispositivos vistos |

Dispositivo:

| Clave | Tipo | Descripción |
|---|---|---|
| `address` | string | **Clave lógica** — dirección BLE (puede ser aleatorizada) |
| `name` | string | Nombre anunciado; `"?"` si no lo hay |
| `daysSeen` | array\<string\> | Días `yyyy-mm-dd` distintos |
| `lastSeenMillis` | int | Último avistamiento |

### 4.6 `rootcause-crashlog.txt`

Texto plano. Cada entrada empieza por
`=== <ISO-8601> · <where> ===`, seguida del error y el stack trace. La
retención se implementa partiendo por `"=== "` y conservando los últimos 20
bloques.

### 4.7 `rootcause-backup-<ts>.json`

| Clave | Tipo | Descripción |
|---|---|---|
| `rootcauseBackup` | int | Versión del formato (`1`) — **obligatoria** para restaurar |
| `exportedAtMillis` | int | Momento del backup |
| `config` | string \| null | Contenido literal de `rootcause-config.json` |
| `history` | string \| null | Contenido literal del historial |
| `baseline` | string \| null | Contenido literal del baseline de apps |
| `usage` | string \| null | Contenido literal de la línea base de uso |
| `nearby` | string \| null | Contenido literal del histórico BLE |
| `crashlog` | string \| null | Contenido literal del registro de errores |

`null` significa que ese archivo no existía al exportar; al restaurar, solo
se escriben las claves cuyo valor es una cadena.

> **Compatibilidad.** La clave `usage` se añadió al corregir R-01. Un backup
> exportado antes no la lleva: al restaurarlo, esa clave simplemente no se
> aplica y el resto se restaura igual. Por eso `rootcauseBackup` sigue en `1`
> — es un cambio aditivo, la misma política que `schemaVersion`.

## 5. Índices, claves y restricciones

No existen a nivel de motor. Los equivalentes lógicos son:

| Concepto relacional | Equivalente en el sistema | Dónde se aplica |
|---|---|---|
| Clave primaria | `timestampMillis` (captura), `packageName` (app y baseline), `address` (BLE) | Convención; sin unicidad forzada |
| Clave foránea | `baselineChanges.*` → `apps[].packageName`; `AppUsageAnomaly.app` → `AppRisk` | En memoria, no en disco |
| Índice | Ninguno. El acceso es secuencial | `_readLines` |
| Restricción NOT NULL | Los `fromMap` garantizan campo presente con default | Todos los modelos |
| Restricción CHECK | Validación de `viewMode`; `nonNegInt`; rangos de la UI | `AppConfig.fromMap`, `AppRisk.fromMap`, `SettingsScreen` |
| Trigger | Sellado automático en `append` | `HistoryStore` |
| Vista | `HistoryRow` (proyección de una captura completa) | `HistoryStore._rowFromMap` |
| Cascada de borrado | Desinstalar una app elimina sus muestras de uso | `UsageBaselineStore._save` |

## 6. Procedimientos, funciones y triggers

No hay procedimientos almacenados. Los equivalentes en código son:

| Equivalente | Implementación | Efecto |
|---|---|---|
| Trigger `BEFORE INSERT` | `HistoryStore.append` → `_sealHash` | Toda captura se sella al anexarse |
| Trigger `AFTER INSERT` | `HistoryStore._trim` | Recorte a 500 líneas |
| Función de integridad | `HistoryStore.verifyChain` | Devuelve `ChainReport` |
| Función de agregación | `UsageBaselineStore._median` | Mediana por app y métrica |
| Rutina de mantenimiento | `EvidenceService.wipeEvidence` | Borrado selectivo |
| Rutina de exportación | `EvidenceService.writeBackup` | Volcado completo |

## 7. Migraciones

No hay sistema de migraciones versionadas: cada *store* migra **al leer**,
de forma tolerante y sin pasos manuales.

| Desde | Situación | Cómo se migra | Test |
|---|---|---|---|
| v0.1.x | Archivo suelto `rootcause-language` | `ConfigStore.load` lo lee; `save` lo borra | ✅ |
| ≤ v0.5.x | `spanish` (bool) en el config | `true → 'es'`, `false → 'en'` | ✅ |
| v0.3 / v0.4 | Baseline con solo `firstSeenMillis` numérico | Se migra a objeto con `versionName = "?"` | ✅ |
| < v0.7.0 | Baseline sin `permissions` | `permissions = null` → no acusa de escalada este turno | ✅ |
| < v0.8.0 | Baseline sin `createdMillis` | Se asume `-1`; ninguna entrada coincide | ✅ |
| < v0.5.0 | Historial sin `hash` / `prevHash` | Las líneas cuentan como no selladas; la cadena reinicia | ✅ |
| Cualquiera | Archivo corrupto | Se reconstruye desde cero, sin acusar | ✅ en los tres stores |

### Política de `schemaVersion`

Declarada en `snapshot_json.dart` y en
[`docs/ARCHITECTURE.md`](../ARCHITECTURE.md#política-de-schemaversion-del-export):
**agregar** campos no sube la versión; solo sube si un cambio **rompe** la
lectura de un campo ya publicado. Por eso todo lo añadido en v0.5.0, v0.7.0
y v0.8.0 mantiene `schemaVersion: 1`.

## 8. Datos iniciales o semillas

**No hay.** La primera ejecución no siembra nada: el config se crea con
defaults en memoria, el baseline se inicializa con lo que ya está instalado
(en silencio) y el historial arranca vacío.

## 9. Consultas relevantes

| «Consulta» | Implementación | Coste |
|---|---|---|
| Últimas N capturas | `HistoryStore.recent(limit: 60)` — lee el archivo y recorre en reversa | O(archivo) |
| Última captura (widget) | `readLines().lastOrNull { it.isNotBlank() }` en Kotlin | O(archivo) |
| Serie de tendencia | `recent()` filtrado por ventana de 6 h, máx. 8 puntos | O(N) sobre lo ya leído |
| Comparación A→B | Búsqueda lineal por `timestampMillis` en la lista en memoria | O(N) |
| Apps riesgosas | `where(severity != normal)` sobre `snapshot.apps` | O(apps) |
| Instaladas en las últimas 12 h | `BaselineStore.installedWithin` | O(paquetes) |
| Mediana de uso de una app | `_median(independent)` | O(k log k), k ≤ 48 |
| Verificación de la cadena | `verifyChain` — un SHA-256 por línea sellada | O(N × tamaño de línea) |

> **Nota de rendimiento.** `HistoryStore` lee el archivo completo en memoria
> en cada operación (`readAsString`). Con 500 capturas y decenas de apps por
> captura, el archivo puede alcanzar varios MB. Riesgo R-08 en
> [15](15-risks-and-technical-debt.md).

## 10. Transacciones

No existen. Cada escritura es una llamada única con `flush: true`. Puntos de
interés para un auditor:

- `append` usa `FileMode.append`: una línea se escribe entera o no se
  escribe; no puede corromper las anteriores.
- `_trim` **reescribe el archivo completo**. Una interrupción durante ese
  reemplazo es la única ventana de pérdida del historial. No se usa el patrón
  «escribir a temporal y renombrar».
- `restoreBackup` **valida antes de escribir**, así que un archivo inválido
  no deja el estado a medias. Pero si falla a mitad de los cinco archivos, sí
  puede quedar una restauración parcial.

## 11. Relaciones entre datos y código

| Archivo | Modelos | Escrito por | Leído por | Regla que lo consume |
|---|---|---|---|---|
| `rootcause-history.jsonl` | `HistoryRow`, `ChainReport` | `HistoryStore.append` ← `CaptureService` | `recent`, `verifyChain`, widget | `load-rising`, `load-rising-suspect`, `wentCritical` |
| `rootcause-apps-baseline.json` | `BaselineDiff`, `AppPermGain` | `BaselineStore._save` | `_load`, `installedWithin` | `new-apps`, `perm-escalation`, `load-rising-suspect` |
| `rootcause-usage-baseline.json` | `AppUsageAnomaly`, `_Sample` | `UsageBaselineStore._save` | `_load` | `app-usage-anomaly` |
| `rootcause-config.json` | `AppConfig`, `RuleThresholds` | `ConfigStore.save` ← `SettingsScreen` | `load`, widget | Todas las de umbral |
| `rootcause-nearby.json` | `NearbyDayRecord` | `NearbyStore._save` | `load` | Ninguna (informativo) |
| `rootcause-crashlog.txt` | — | `CrashLog.record` | `read`, `AboutScreen` | Ninguna |

## 12. Datos sensibles almacenados

| Dato | Sensibilidad | Dónde | Mitigación |
|---|---|---|---|
| Lista completa de apps instaladas | **Alta** — perfila creencias, salud, orientación, afiliaciones | Historial y baseline | Sandbox privado; sin red; borrable desde la app |
| Permisos concedidos por app | Media | Historial y baseline | Ídem |
| Tiempo en pantalla y datos por app | **Alta** — perfila hábitos | Historial y línea base de uso | Requiere opt-in explícito del usuario |
| Direcciones BLE del entorno | Media — puede revelar lugares y personas frecuentadas | `rootcause-nearby.json` | **Opt-in**, apagado por defecto; solo días, no horas |
| Modelo, IMEI-like, parche de seguridad | Baja/Media | Historial | Sin IMEI ni identificadores publicitarios |
| Rutas de root/jailbreak | Baja | Historial | — |
| Stack traces | Media — pueden incluir rutas del sandbox | `rootcause-crashlog.txt` | Local; el usuario decide si lo comparte |

**No se almacena:** contraseñas, tokens, contenido de mensajes, contactos,
ubicación GPS, contenido de archivos del usuario, identificadores
publicitarios ni ninguna cuenta.

> **Consideración de privacidad relevante.** Un backup exportado es un JSON
> **sin cifrar** que contiene el historial completo de apps y su uso. Es una
> decisión coherente («la evidencia es tuya»), pero quien lo comparta debe
> saber qué está compartiendo. Ver [11 · Seguridad](11-security.md).

## 13. Políticas de respaldo y recuperación

| Aspecto | Estado |
|---|---|
| Backup manual | ✅ `EvidenceService.writeBackup` + *share sheet* |
| Cobertura del backup | ✅ Configuración + los **cinco** archivos de evidencia (R-01 corregido) |
| Restauración | ✅ `restoreBackup` con validación previa |
| Borrado completo | ✅ `wipeEvidence` elimina los cinco archivos de evidencia y los generados por el usuario; conserva la configuración |
| Backup automático | ❌ No existe |
| Backup del SO (Android Auto Backup) | `No documentado en el repositorio` — no se declara `android:allowBackup`, por lo que aplica el valor por defecto de la plataforma |
| Punto de restauración | ❌ No hay versionado de backups |
| Recuperación ante corrupción | ✅ Cada store se reconstruye solo, perdiendo el archivo dañado |
| Verificación de integridad | ✅ Solo para el historial (`verifyChain`) |
| Cifrado del backup | ❌ JSON en claro |

## 14. Diagrama entidad-relación

Ver [03 · Arquitectura §16](03-architecture.md#16-diagrama-entidad-relación-persistencia-local).

## 15. Ciclo de vida de un dato: ejemplo completo

Recorrido de un solo campo, `rxBytes24h`, desde el SO hasta la evidencia:

```mermaid
flowchart LR
    A["NetworkStatsManager.queryDetailsForUid<br/>(solo con acceso de uso)"] --> B["dataUsageByUid → Pair(rx, tx) o null"]
    B --> C["appEntry: 'rxBytes24h' to (data?.first ?: -1L)"]
    C --> D["Canal MethodChannel"]
    D --> E["AppRisk.fromMap → nonNegInt → int (-1 si falta)"]
    E --> F["dataBytes24h = rx + tx (o -1)"]
    F --> G["UsageBaselineStore: muestra 'd' + mediana"]
    G --> H["AppUsageAnomaly si supera suelo y factor"]
    H --> I["Finding app-usage-anomaly"]
    F --> J["UI: strings.appDataUsage(formatBytes(...))"]
    F --> K["JSON: clave presente solo si >= 0"]
    K --> L[("Historial sellado")]
```

En ningún punto de esa cadena un `-1` se convierte en `0`. Esa es, en
concreto, la garantía de honestidad del producto.

---

**Anterior:** [06 · Explicación profunda](06-deep-code-explanation.md) ·
**Siguiente:** [08 · Flujo de datos](08-data-flow.md)
