# 08 · Flujo de datos

> De dónde viene cada dato, cómo se valida, cómo se transforma, dónde se
> guarda, quién lo consume y dónde puede perderse.

## 1. Mapa general

```mermaid
flowchart LR
    subgraph ORIG["Orígenes"]
        SO["APIs del SO<br/>(memoria, disco, batería, red, apps, dispositivo)"]
        USR["Usuario<br/>(preferencias, umbrales, opt-ins)"]
        BLE["Radio Bluetooth LE"]
        FILE["Backup elegido por el usuario"]
    end
    subgraph VAL["Validación"]
        NAT["safe { } por sección<br/>Throwable → null"]
        DART["*.fromMap<br/>tipo incorrecto → neutro"]
        CFG["AppConfig.fromMap<br/>viewMode validado"]
        BK["restoreBackup<br/>valida antes de escribir"]
    end
    subgraph TRANS["Transformación"]
        SCORE["AppRisk: puntaje y severidad"]
        RULES["RuleEngine: 11 familias → hallazgos"]
        BASE["Baselines: diff y anomalías"]
        AGG["HistoryRow: proyección resumida"]
    end
    subgraph PERS["Persistencia (sandbox)"]
        H[("historial sellado")]
        B[("baseline de apps")]
        U[("línea base de uso")]
        C[("config")]
        N[("cercanía")]
        L[("crashlog")]
    end
    subgraph CONS["Consumidores"]
        UI["Pantallas"]
        WID["Widget del launcher"]
        NOT["Notificación local"]
        EXP["JSON · PDF · backup"]
    end
    SO --> NAT --> DART --> SCORE --> RULES
    USR --> CFG --> C
    C --> RULES
    BLE --> DART
    FILE --> BK --> PERS
    DART --> BASE --> RULES
    RULES --> AGG
    RULES --> H
    BASE --> B
    BASE --> U
    BLE --> N
    RULES --> UI
    H --> WID
    C --> WID
    RULES --> NOT
    RULES --> EXP
    UI --> L
```

## 2. Orígenes de los datos

| Origen | Qué aporta | Confianza | Frecuencia |
|---|---|---|---|
| **APIs públicas de Android** | Memoria, almacenamiento, volúmenes, batería, red, apps, permisos, uso 24 h, íconos, dispositivo, root | Alta, pero **no confiable en tipo**: se valida igualmente | Por captura |
| **APIs públicas de iOS** | Memoria, almacenamiento, batería, VPN, dispositivo, jailbreak | Ídem, con menos campos | Por captura |
| **Usuario** | Idioma, modo de vista, intervalo, umbrales, opt-ins, confirmaciones | Acotada por la UI | Al interactuar |
| **Radio BLE** | `address`, `name`, `rssi` de dispositivos anunciando | Baja: MAC aleatorizadas, nombres arbitrarios | Escaneo manual |
| **Archivo de backup** | Contenido de 5 archivos del sandbox | **No confiable**: lo elige el usuario | Al restaurar |
| **Estado anterior en disco** | Historial, baselines, config | Alta (lo escribió la propia app) | Por captura |

> **Ningún origen es la red.** No hay descargas, consultas remotas ni
> actualización de firmas. Todo lo que evalúa el sistema lo produce el propio
> dispositivo.

## 3. Validación

Tres barreras sucesivas, cada una con su responsabilidad:

### Barrera 1 — Nativa: aislamiento por sección

```kotlin
private inline fun <T> safe(block: () -> T): T? = try { block() } catch (_: Throwable) { null }
```

Una sección que falla aporta `null`; las demás llegan intactas.

### Barrera 2 — Dart: tipado defensivo

`_asInt`, `_asDouble`, `_asBool`, `_asString`, `_asStringList` convierten
cualquier valor al tipo esperado o a su neutro. Un `Map` ausente se sustituye
por `const {}`; una lista con elementos de tipos mixtos se filtra con
`whereType`.

**Verificado por test:** *«tipos inesperados degradan a defaults, no a
crash»* y *«mapa vacío del nativo → snapshot neutro sin crash»*.

### Barrera 3 — Semántica: lo ausente no es cero

| Campo | Ausente vale | Por qué importa |
|---|---|---|
| `foregroundMillis24h`, `rxBytes24h`, `txBytes24h` | `-1` | Un `0` significaría «no consumió», y contaminaría la mediana |
| `temperatureAvailable` | `false` | La regla de temperatura se omite en vez de comparar contra `0.0` |
| `appsAuditSupported` | `false` | La UI dice «no disponible por diseño del SO» en vez de mostrar una lista vacía |
| `healthy` | `true` | La ausencia de dato no es enfermedad |
| `securityPatch` no parseable | Regla omitida | iOS no da una fecha |
| `vendorSkin`, `iconBase64` | `""` | La UI omite la fila |

Validaciones adicionales fuera del canal:

| Entrada | Validación | Si falla |
|---|---|---|
| `viewMode` del config | Debe estar en `{simple, normal, advanced}` | Cae a `simple` |
| Umbrales en la UI | Rango y coherencia warning/crítico | El botón se deshabilita |
| Backup a restaurar | JSON válido **y** `rootcauseBackup` numérico | `false`, sin escribir nada |
| Archivo elegido | ≤ 20 MB, UTF-8 | Devuelve `null` |
| Segundos de escaneo BLE | `coerceIn(1, 60)` | Se acota |
| Resultado BLE | `Map` con `address` `String` no vacía | Se ignora la entrada |
| Línea del historial | JSON parseable | Se ignora esa línea |

## 4. Transformaciones

| Transformación | Entrada → Salida | Dónde |
|---|---|---|
| Puntaje de riesgo | Permisos + flags + sideload → `riskScore`, `severity` | `AppRisk.fromMap` |
| Evaluación de reglas | `Snapshot` + contexto → `List<Finding>` | `RuleEngine` |
| Veredicto | Hallazgos → severidad máxima + puntaje sumado | `RuleEngine.evaluate` |
| Diff de baseline | Apps actuales + baseline → nuevas/actualizadas/eliminadas/escaladas | `BaselineStore.diffAndUpdate` |
| Detección de anomalía | Muestras > 24 h + valor actual → mediana → factor → anomalía | `UsageBaselineStore` |
| Proyección resumida | Captura completa → `HistoryRow` (7 campos) | `HistoryStore._rowFromMap` |
| Sellado | Mapa + `prevHash` → `hash` SHA-256 | `HistoryStore.append` |
| Serialización | Modelos → mapa JSON con `schemaVersion` | `SnapshotJson.toMap` |
| Traducción | `id` de hallazgo + `args` → texto en 5 idiomas | `AppStrings` |
| Humanización | `RECORD_AUDIO` → «Micrófono (grabar audio)» | `permissionLabel` |
| Formateo | Bytes → `1.5 GB`; ms → `2d 3h 10m`; epoch → fecha local | `widgets.dart` |
| Ícono | Drawable → PNG 48 px → Base64 → `Uint8List` → `Image.memory` | `iconBase64` + `AppCard._decodeIcon` |
| Escalado del gráfico | °C 0–60 → 0–100 | `HistoryScreen` |
| Render PDF | Líneas y segmentos → bytes PDF 1.4 | `PdfDocument.build` |

### Transformación con pérdida deliberada

| Se descarta | Dónde | Por qué |
|---|---|---|
| `iconBase64` | Export JSON | Binario y pesado; la evidencia forense es textual |
| Apps de sistema | `AndroidCollectors.apps()` | Ruido: no son la superficie que audita el producto |
| La propia RootCause | Ídem | No se audita a sí misma |
| Capturas > 500 | `HistoryStore._trim` | Retención acotada |
| Muestras > 48 por app | `UsageBaselineStore._record` | 48 h bastan para tener referencia |
| Dispositivos BLE > 300 | `NearbyStore` | Retención acotada |
| Hora exacta del avistamiento BLE | `NearbyStore` guarda solo el **día** | Minimización de datos |
| Muestras de apps desinstaladas | `UsageBaselineStore._save` | No se guarda evidencia de lo que ya no está |
| Entradas de crashlog > 20 | `CrashLog.record` | Retención acotada |

## 5. Dónde se almacena cada dato

Ver el inventario completo en [07 · Base de datos](07-database.md#3-inventario-de-archivos-tablas).

Resumen del alcance: **seis archivos permanentes** y tres familias de
archivos generados por el usuario, todos dentro del sandbox privado de la
app. Ninguno es accesible por otras aplicaciones salvo que el usuario lo
comparta explícitamente por el *share sheet*.

## 6. Quién consume cada dato

| Consumidor | Lee | Cuándo |
|---|---|---|
| Pantalla Resumen | `Snapshot` + `Verdict` | Cada captura |
| Pantallas Apps / Señaladas | `snapshot.apps` | Cada captura |
| Pantalla Historial | `List<HistoryRow>` | Cada captura |
| Pantalla Configuración | `AppConfig` | Siempre |
| Pantalla Acerca | `Meta` + crashlog | Al abrir |
| Widget del launcher | Última línea del historial + `languageCode` del config | Tras cada captura y cada 30 min |
| Notificación local | `wentCritical` y `riskyNewApps` | Solo desde el Worker |
| Motor de reglas | Snapshot, historial, baselines, umbrales | Cada captura |
| Informe PDF | Snapshot, veredicto, historial, `ChainReport` | Bajo demanda |
| Export JSON | Snapshot + veredicto | Bajo demanda |
| Backup | 5 archivos del sandbox | Bajo demanda |

## 7. Qué se envía a servicios externos

**Nada.**

| Verificación | Evidencia |
|---|---|
| La app no declara `INTERNET` | `android/app/src/main/AndroidManifest.xml` — el permiso no aparece |
| El manifiesto **fusionado** de release tampoco | `scripts/check-no-internet.sh`, ejecutado en cada build de CI |
| Sin `INTERNET`, el SO impide cualquier socket saliente | Comportamiento documentado de Android |
| No hay SDK de analítica ni de *crash reporting* | `pubspec.yaml` sin dependencias de producción; `build.gradle.kts` con solo `core-ktx` y `work-runtime-ktx` |
| El registro de errores es local | `CrashLog` escribe en el sandbox y nunca envía |
| Compartir un informe lo hace **el sistema** | `Intent.ACTION_SEND` vía `FileProvider`: quien envía es la app que el usuario elija |

> El build **debug** sí declara `INTERNET` porque el tooling de Flutter lo
> necesita para *hot reload* y *breakpoints*. Ese permiso no viaja en ningún
> APK publicado, y por eso el guardián mira **release**: el claim es sobre lo
> que se distribuye.

## 8. Qué se presenta al usuario

| Dato | Presentación | Transformación previa |
|---|---|---|
| Veredicto | Banner con color y puntaje | `severityColor` + `strings.verdictScore` |
| Hallazgos | Tarjeta con título, detalle, recomendación y acción | `findingTitle` / `findingDetail` / `findingReco` |
| Memoria y disco | Barra de progreso + tres filas | `formatBytes` |
| Batería | Nivel, estado, temperatura, salud | `°C` con 1 decimal o «no disponible» |
| Apps | Ícono, nombre, paquete, puntaje, uso, permisos | `permissionLabel`, `formatUptime`, `formatBytes` |
| Capacidades activas | **Arriba y en rojo**, separadas del resto | `activeCapabilities` + `flagLabel` |
| Permisos | «Concedido» resaltado; «solo pedido» atenuado | Diferencia `grantedPermissions` vs. `dangerousPermissions` |
| Historial | Gráfico de 3 series + lista + comparación A→B | Escalado a 0–100 |
| Cercanía | Nombre, dirección, RSSI, marca de persistencia | `isPersistent` |
| Root | Lista de indicadores + nota de honestidad | `strings.rootNote` |

Lo que **no** se presenta: `iconBase64` crudo, hashes de la cadena, rutas
internas del sandbox (salvo en el mensaje de export y en el crashlog).

## 9. Puntos donde pueden producirse errores, pérdidas o inconsistencias

| # | Punto | Qué puede pasar | Detección | Mitigación existente |
|---|---|---|---|---|
| F-1 | Colector nativo falla en una sección | Esa sección llega a ceros | **Ninguna en la UI**: un cero legítimo y un fallo son indistinguibles | `safe { }` evita el crash; el crashlog no lo registra (el `catch` es silencioso) |
| F-2 | `_trim` reescribe el historial | Interrupción durante el reemplazo → pérdida del historial | `verifyChain` detectaría el resultado, no la causa | Ninguna; no se usa «temporal + rename» |
| F-3 | Línea del historial corrupta | Se ignora esa captura | `ChainReport.intact == false` | Se conserva el resto |
| F-4 | Baseline corrupto | Se reconstruye desde cero | Ninguna visible | No acusa a nadie tras reconstruir |
| F-5 | Línea base de uso corrupta | Se reconstruye | Ninguna visible | Las reglas de uso callan hasta reunir 3 muestras |
| F-6 | Restauración parcial de backup | Algunos archivos restaurados y otros no | Ninguna | Se valida el JSON antes, pero no hay atomicidad entre archivos |
| F-7 | Migrar de teléfono con un backup **anterior** a la corrección de R-01 | La línea base de comportamiento llega vacía | Ninguna | Las reglas de uso callan hasta reunir 3 muestras: se degrada al silencio, no a un falso positivo |
| F-9 | Cambio en el orden de claves de `toMap` | Todas las capturas previas dejan de verificar | `verifyChain` lo reporta | Comentario en el código; sin test que fije el orden |
| F-10 | Reloj del dispositivo alterado | Ventanas de tendencia y de uso incoherentes | Ninguna | El sistema confía en el reloj local |
| F-11 | MAC BLE aleatorizada | Un aparato aparece como varios | Declarado en la UI | Nota de honestidad explícita |
| F-12 | Worker expira a los 90 s | Captura perdida | `Result.retry()` | WorkManager reintenta |
| F-13 | Permiso revocado durante el escaneo BLE | Resultados parciales | `SecurityException` capturada | Se entrega lo visto |
| F-14 | Sin acceso de uso | Datos y pantalla en `-1` | La UI lo dice y ofrece concederlo | Las reglas de uso se omiten |
| F-15 | Historial vacío o corto | La regla de tendencia se omite | Ninguna | Diseño: se omite, no se inventa |

## 10. Datos personales y sensibles procesados

| Categoría | Se procesa | Se almacena | Sale del dispositivo |
|---|---|---|---|
| Lista de apps instaladas | ✅ | ✅ historial + baseline | Solo si el usuario comparte |
| Permisos concedidos por app | ✅ | ✅ | Ídem |
| Tiempo en pantalla por app | ✅ (con opt-in) | ✅ | Ídem |
| Consumo de datos por app | ✅ (con opt-in) | ✅ | Ídem |
| Direcciones BLE del entorno | ✅ (con opt-in) | Solo con `nearbyHistory` | Ídem |
| Modelo, fabricante, parche | ✅ | ✅ | Ídem |
| Stack traces | ✅ | ✅ crashlog | Ídem |
| Ubicación GPS | ❌ | ❌ | — |
| Contactos, SMS, llamadas | ❌ | ❌ | — |
| Contenido de archivos del usuario | ❌ | ❌ | — |
| Identificadores publicitarios / IMEI | ❌ | ❌ | — |
| Cuentas, credenciales, tokens | ❌ | ❌ | — |

> El permiso `ACCESS_FINE_LOCATION` se declara con `maxSdkVersion="30"` y
> **solo** porque Android 8–11 lo exigen para escanear BLE. En Android 12+ se
> usa `BLUETOOTH_SCAN` con `usesPermissionFlags="neverForLocation"`, que
> declara al sistema que el escaneo **no** se usa para inferir ubicación.

## 11. Ejemplos de flujo (con datos ficticios)

### 11.1 Una app que se dispara

```text
1. SO           → uid 10234: rx = 700 MB, tx = 12 MB en 24 h
2. appEntry     → { packageName: "com.ejemplo.notas", rxBytes24h: 734003200,
                    txBytes24h: 12582912, specialFlags: ["accessibility-service"] }
3. AppRisk      → riskScore = 4 (permisos) + 4 (accesibilidad activa) = 8 → warning
                  dataBytes24h = 746586112
4. UsageBaseline→ muestras independientes (> 24 h): [2 MB, 3 MB, 2 MB, 4 MB]
                  mediana = 2.5 MB ; 746 MB >= 50 MB (suelo) y >= 2.5 MB × 3 → ANOMALÍA
5. RuleEngine   → hasActiveCapability = true → CRÍTICO
                  Finding(id: "app-usage-anomaly", args: ["1", "Notas (×286)", "1"])
6. UI (es)      → «1 app(s) multiplicaron su consumo respecto de su propio hábito:
                   Notas (×286). Alguna tiene además una capacidad de espionaje activa.»
7. JSON         → {"id":"app-usage-anomaly","severity":"critical",
                   "args":["1","Notas (×286)","1"]}
```

El `args` viaja **sin traducir**: `Notas (×286)` es comparable entre
dispositivos y con la edición Windows.

### 11.2 Deterioro sostenido con instalación reciente

```text
1. Historial     → memAvailablePct: [42, 38, 33, 27] (últimas 6 h)
2. Snapshot      → memoria disponible = 24 %
3. _sustainedDrop([42, 38, 33, 27, 24])
                 → ningún paso mejora > 2 pts ✔
                 → caída 42 − 24 = 18 >= 15 ✔  → load-rising
4. installedWithin(12 h)
                 → {"com.ejemplo.limpiador"}   (firstSeenMillis ≠ createdMillis)
5. _trendSuspects→ Finding("load-rising-suspect", args: ["1", "Limpiador"])
6. UI (es)       → «1 app(s) se instalaron en la misma ventana en que empezó
                    el deterioro: Limpiador. Coincidir en el tiempo no es causarlo.»
7. Veredicto     → warning + warning → severidad warning, puntaje 6
```

### 11.3 Sellado de la evidencia

```text
captura N−1 → hash = "a3f1…"     (64 hex)
captura N   → prevHash = "a3f1…"
              hash = SHA-256( jsonEncode(mapa sin 'hash') ) = "9c02…"

Si alguien edita `score` en la captura N:
  · su propio hash deja de coincidir            → intact = false
  · el prevHash de N+1 ya no corresponde        → intact = false
  · el informe PDF imprime «cadena alterada»
```

---

**Anterior:** [07 · Base de datos](07-database.md) ·
**Siguiente:** [09 · APIs e integraciones](09-apis-and-integrations.md)
