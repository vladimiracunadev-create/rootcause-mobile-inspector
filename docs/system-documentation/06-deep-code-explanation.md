# 06 · Explicación profunda del código

> Cómo funciona el código por dentro. Los módulos críticos se explican bloque
> a bloque o flujo a flujo; los triviales, en una línea. Se citan fragmentos
> mínimos, siempre con archivo y símbolo.

## Índice

1. [`models.dart` — el contrato y la política de riesgo](#1-modelsdart--el-contrato-y-la-política-de-riesgo)
2. [`rule_engine.dart` — el motor, regla por regla](#2-rule_enginedart--el-motor-regla-por-regla)
3. [`usage_baseline.dart` — comportamiento observado](#3-usage_baselinedart--comportamiento-observado)
4. [`baseline_store.dart` — ciclo de vida de las apps](#4-baseline_storedart--ciclo-de-vida-de-las-apps)
5. [`history_store.dart` — evidencia verificable](#5-history_storedart--evidencia-verificable)
6. [`sha256.dart` — el hash, línea a línea](#6-sha256dart--el-hash-línea-a-línea)
7. [`capture_service.dart` — la política única](#7-capture_servicedart--la-política-única)
8. [`collectors.dart` — el puente que nunca falla](#8-collectorsdart--el-puente-que-nunca-falla)
9. [`config_store.dart` — configuración y migraciones](#9-config_storedart--configuración-y-migraciones)
10. [`snapshot_json.dart` — el export forense](#10-snapshot_jsondart--el-export-forense)
11. [`evidence_service.dart` — backup, restore, wipe](#11-evidence_servicedart--backup-restore-wipe)
12. [`nearby.dart` y `nearby_store.dart` — cercanía](#12-nearbydart-y-nearby_storedart--cercanía)
13. [`main.dart` — estado y cableado](#13-maindart--estado-y-cableado)
14. [`pdf.dart` y `report.dart` — el informe](#14-pdfdart-y-reportdart--el-informe)
15. [`strings.dart` — cinco idiomas sin framework](#15-stringsdart--cinco-idiomas-sin-framework)
16. [Capa nativa Android](#16-capa-nativa-android)
17. [Capa nativa iOS](#17-capa-nativa-ios)
18. [Reglas de negocio y casos límite: resumen](#18-reglas-de-negocio-y-casos-límite-resumen)

---

## 1. `models.dart` — el contrato y la política de riesgo

**Objetivo.** Convertir mapas *no confiables* que llegan del canal nativo en
objetos Dart inmutables y seguros, y concentrar aquí la política de puntaje
de riesgo por app.

**Entrada.** `Map<Object?, Object?>` con tipos arbitrarios (o ausentes).
**Salida.** Modelos `const` con todos sus campos presentes.

### 1.1 Los cinco conversores defensivos

```dart
int _asInt(Object? v) => switch (v) { int i => i, num n => n.toInt(), _ => 0 };
```

Las funciones `_asInt`, `_asDouble`, `_asBool`, `_asString` y `_asStringList`
son la base de todo. Su contrato es idéntico: **si el valor no es del tipo
esperado, devuelven el neutro**, nunca lanzan.

Es la razón de que el sistema no tenga ramas de error para el nativo:
`_asStringList` sobre un `null`, un `int` o una lista mixta devuelve
`const []` o filtra con `whereType<String>()`.

Detalle sutil: `_asString` acepta un `fallback` que por defecto es `'?'`.
En algunos campos se pasa `''` explícitamente (`vendorSkin`, `iconBase64`)
porque ahí la cadena vacía **significa** «no disponible» y la UI omite la
fila; un `'?'` visible sería ruido.

### 1.2 `AppRisk.fromMap` — dónde se decide el riesgo

Es la función más cargada de política del núcleo. Flujo interno:

1. **Extracción tolerante** de `dangerousPermissions`, `grantedPermissions`,
   `specialFlags` y `sideloaded`.
2. **Acumulación del puntaje**, empezando por `var score = dangerous.length`
   (un punto por permiso peligroso **solicitado**).
3. **Suma por señales declaradas**: `overlay` +3, `installs-packages` +3,
   `device-admin` +2, `sideloaded` +2.
4. **Suma por capacidades activas**: `accessibility-service` +4,
   `notification-listener` +3, `device-admin-active` +4. Pesan más porque no
   son declaraciones sino capacidades **concedidas y en uso**.
5. **Derivación de la severidad**: `>= 12` crítico, `>= 8` advertencia.
6. **Normalización de `specialFlags`**: si `sideloaded` es `true` pero el
   flag no venía en la lista, se añade — así la UI siempre puede mostrarlo.
7. **Saneo de números**: la función local `nonNegInt` devuelve `-1` para
   cualquier valor negativo o no numérico. La ausencia de dato **nunca** se
   convierte en `0`, porque un cero significaría «no consumió nada».

**Regla de negocio clave:** el nativo entrega evidencia cruda; la política
de riesgo vive aquí, en Dart, para ser única en ambas plataformas y
testeable sin dispositivo (`test/models_test.dart`, 8 casos).

**Riesgo al modificar:** cambiar cualquier peso desplaza el umbral de
`risky-apps` y hace incomparables los historiales anteriores.

### 1.3 `Snapshot.fromCollectorMap`

La función local `sub(key)` devuelve `const {}` si la clave no existe o no
es un `Map`. Consecuencia: **un mapa vacío del nativo produce un `Snapshot`
completo con todos los campos en su neutro**, y ninguna capa superior
necesita comprobar `null`. Está probado explícitamente:
*«mapa vacío del nativo → snapshot neutro sin crash»*.

## 2. `rule_engine.dart` — el motor, regla por regla

**Objetivo.** `Snapshot` (+ contexto) → `Verdict`. Función pura, síncrona,
sin E/S.

**Flujo de `evaluate`:**

```dart
final trend = _trend(snapshot, history);
final findings = <Finding>[ ..._memory(snapshot), /* … */ ...trend,
                            ..._trendSuspects(snapshot, trend, recentInstalls) ];
var severity = Severity.normal;
var score = 0;
for (final f in findings) {
  if (f.severity.index > severity.index) severity = f.severity;
  score += _weight(f.severity);
}
```

Dos decisiones visibles en esas líneas:

- `_trend` se calcula **antes** del *spread* porque `_trendSuspects` lo
  necesita como entrada: la correlación solo tiene sentido si hay deterioro.
- La severidad global es el **máximo** (`.index`), no la suma. El puntaje sí
  acumula, y sirve para comparar capturas entre sí.

### 2.1 `_memory` y `_storage` — umbral con precedencia

```dart
if (s.memory.lowMemory || ratio < thresholds.memoryCriticalRatio) { … crítico }
if (ratio < thresholds.memoryWarningRatio) { … advertencia }
return const [];
```

El `return` temprano hace que crítico y advertencia sean **excluyentes**:
nunca se emiten dos `mem-pressure` en la misma captura. El `lowMemory` del
SO fuerza crítico aunque el ratio sea alto — el sistema operativo sabe más
que el ratio. `_storage` es idéntico sin ese flag.

Caso límite cubierto: `availableRatio` devuelve `0.0` si `totalBytes == 0`,
lo que con umbrales por defecto produciría un crítico. Es intencional: un
total de cero solo ocurre si el colector falló, y eso merece atención.

### 2.2 `_battery` — dos hallazgos posibles

A diferencia de las anteriores, esta regla **acumula** en una lista: puede
emitir `battery-temp` y `battery-health` a la vez. Y va precedida de una
guarda de honestidad:

```dart
if (s.battery.temperatureAvailable) { … }
```

En iOS ese flag es `false`, así que la regla de temperatura **no corre**:
no se compara contra un `0.0` inventado.

`battery-health` se dispara con `!healthy`. En `BatteryInfo.fromMap`,
`healthy` degrada a `true` cuando el campo es `null` — la **ausencia de dato
no es enfermedad**.

### 2.3 `_apps` — de muchas apps a un hallazgo

Filtra por `riskScore >= riskyAppScoreThreshold` (8). Si el conjunto está
vacío, no hay hallazgo. Si tiene `>= riskyAppsCriticalCount` (5) elementos,
la severidad sube a crítico. La evidencia son los **3 primeros nombres**
(`take(3)`), suficiente para orientar sin volcar una lista ilegible.

### 2.4 `_newApps` — el `persistence-change` móvil

Siempre **warning**, nunca crítico, y el comentario del código explica por
qué: *«una instalación que tú hiciste se descarta en dos segundos; una que
no reconoces es exactamente el indicio que buscamos»*.

El hallazgo es **transitorio**: aparece en la captura que detecta la
instalación y desaparece en la siguiente, porque el baseline ya la absorbió.

Detalle: se calcula `risky` (apps nuevas con severidad ≠ normal o
*sideload*) y su cantidad viaja en `args[2]`; el texto solo la menciona si
es distinta de `'0'`.

### 2.5 `_permEscalation`

Responde a «¿por qué esta app ahora quiere el micrófono?». La evidencia se
resume como `Nombre (+n)` para las tres primeras.

La honestidad está en el **origen** del dato, no aquí: `BaselineStore` solo
reporta ganancias si el baseline anterior **ya registraba** la lista de
permisos (`_Entry.permissions != null`). Un baseline migrado de antes de
v0.7.0 no acusa a nadie en su primer turno.

### 2.6 `_usageAnomaly` — la regla que puede ser crítica

```dart
final withCapability = anomalies.where((a) => a.hasActiveCapability);
severity: withCapability.isNotEmpty ? Severity.critical : Severity.warning,
```

Esta es la única regla cuya severidad depende de la **coincidencia de dos
señales independientes**: consumo disparado **y** una capacidad de espionaje
concedida y activa. La lógica de producto es explícita: capacidad real +
consumo anómalo es lo que de verdad importa.

`_describeAnomaly` genera notación **neutral al idioma** porque viaja al
JSON forense sin traducirse:

```dart
final factor = a.factor >= 2 ? '×${a.factor.round()}' : '×∞';
```

El `×∞` no es un factor infinito: `AppUsageAnomaly.factor` devuelve `0`
cuando la línea base era cero, y `0 >= 2` es falso, así que cae a `×∞`, que
se lee como «no lo hacía antes». Es más honesto que un número inventado.

### 2.7 `_trendSuspects` — coincidir no es causar

```dart
if (trend.isEmpty || recentInstalls.isEmpty) return const [];
```

Doble guarda: sin deterioro sostenido **y** sin instalaciones recientes no
hay nada que correlacionar. Después cruza `recentInstalls` (paquetes) contra
`s.apps` para poder nombrarlas con su etiqueta legible.

El texto del hallazgo **dice explícitamente** que coincidir en el tiempo no
es causarlo, en los cinco idiomas, y hay un test dedicado a comprobarlo
(*«el texto deja claro que coincidir no es causar»*).

### 2.8 `_patchAge` — la regla que se omite si no puede

```dart
final patchDate = DateTime.tryParse(s.device.securityPatch);
if (patchDate == null) return const [];
```

`tryParse` (no `parse`) y salida silenciosa. En Android el campo es
`YYYY-MM-DD`; en iOS es `"iOS 17.4"`, que no parsea → **la regla se omite**.
No se inventa una fecha ni se reporta un falso «parche antiguo».

El «ahora» sale de `s.timestampMillis`, no de `DateTime.now()`: la regla es
determinista y testeable.

### 2.9 `_trend` y `_sustainedDrop` — el corazón temporal

`_trend`, bloque a bloque:

1. **Guarda de cantidad**: `history.length < trendMinPoints - 1` → nada.
   Se resta 1 porque la captura actual también cuenta como punto.
2. **Ventana temporal**: descarta capturas anteriores a
   `timestampMillis - 6 h` y toma como máximo 8.
3. **Segunda guarda**, ahora sobre lo que quedó dentro de la ventana.
4. **Construcción de la serie** de memoria: se invierte el historial
   (`recent.reversed`, que llega con la más nueva primero) y se le añade el
   valor actual al final → serie cronológica antigua→nueva.
5. **Evaluación** con `_sustainedDrop`.
6. Se repite, **independientemente**, para almacenamiento. Ambas pueden
   emitir su propio `load-rising`.

`_sustainedDrop`, línea a línea:

```dart
if (series.length < trendMinPoints) return null;          // (a)
for (var i = 1; i < series.length; i++) {
  if (series[i] - series[i - 1] > trendStepTolerancePct) return null;  // (b)
}
final drop = series.first - series.last;                   // (c)
return drop >= trendDropPct ? drop : null;                 // (d)
```

- **(a)** Con menos de 4 puntos no hay tendencia, hay ruido.
- **(b)** Cualquier paso que **mejore** más de 2 puntos porcentuales rompe la
  tendencia. Tolera el ruido de medición pero no una recuperación real. Hay
  un test específico: *«una recuperación intermedia rompe la tendencia»*.
- **(c)** y **(d)** La caída acumulada debe superar 15 puntos porcentuales;
  si no, no se alarma.

Es la única regla que mira **el tiempo** y no un instante, y es la traducción
literal de la premisa del producto: la distorsión que crece es el indicio
temprano.

## 3. `usage_baseline.dart` — comportamiento observado

**Objetivo.** Detectar si una app está haciendo hoy algo que no hacía antes,
comparándola **consigo misma**.

### 3.1 `updateAndDetect` — flujo

1. **Guardas**: sin `auditSupported` (iOS) o sin apps → lista vacía.
2. Carga `rootcause-usage-baseline.json` (`_load`).
3. **Para cada app**: recupera su historial, toma `dataBytes24h` y
   `foregroundMillis24h`, llama a `_detect` y **después** registra la muestra
   con `_record`.
4. Persiste **solo** las apps de la captura actual.
5. **Ordena** las anomalías: primero las que tienen capacidad activa; a
   igualdad, por consumo actual descendente.

El orden detectar→registrar importa: si se registrara antes, la muestra
actual podría entrar en el conjunto de referencia y diluir la anomalía.
(En la práctica `_detect` filtra por `timestamp <= cutoff`, así que la
muestra recién añadida quedaría fuera de todos modos; el orden lo hace
explícito e inmune a un cambio futuro del filtro.)

### 3.2 `_detect` — el bloque que sostiene la honestidad del producto

```dart
final cutoff = nowMillis - baselineLag.inMilliseconds;      // ahora − 24 h
final independent = history.where((s) => s.timestamp <= cutoff).toList();
if (independent.length < minBaselineSamples) return null;
```

Este es **el detalle de diseño más importante del módulo**. El sistema
operativo entrega ventanas **móviles** de 24 horas: el valor «datos de las
últimas 24 h» de hoy incluye el pico que se quiere detectar. Si la línea
base se construyera con muestras de dentro de esa ventana, el propio pico
contaminaría su referencia y la anomalía **se escondería sola**.

Por eso solo se usan muestras **anteriores** a esas 24 h. Y si no hay al
menos 3, la regla se **omite**: un teléfono recién instalado no acusa a
nadie.

Después evalúa **datos primero** y pantalla después, con `return` temprano:
exfiltrar es un indicio más fuerte que estar abierta más rato.

En ambos casos la línea base es la **mediana** (`_median`), no la media: un
único día raro no redefine lo normal.

### 3.3 `_isAnomalous` — los tres casos

```dart
if (current < floor) return false;      // (1) suelo absoluto
if (baseline <= 0) return true;         // (2) de nada a algo
return current >= baseline * anomalyFactor;   // (3) múltiplo
```

1. **Suelo**: 50 MB de datos o 30 min de pantalla. Pasar de 1 MB a 5 MB es
   ×5 y no significa nada.
2. **Línea base cero**: la app nunca consumió esto y ahora supera el suelo.
   Eso **es** la anomalía; exigirle un múltiplo sería imposible.
3. **Caso general**: al menos ×3 respecto de su mediana.

### 3.4 `_record` y `_median`

`_record` no guarda una muestra si `data < 0 && screen < 0` (sin acceso de
uso no hay nada que registrar) ni si no ha pasado `sampleInterval` (1 h)
desde la última. Con auto-captura de 5 minutos eso evita engordar el archivo
sin añadir información, porque la ventana del SO se mueve despacio. Después
recorta a `maxSamplesPerApp` conservando las recientes.

`_median` exige `>= minBaselineSamples` valores; ordena una **copia**
(`[...values]..sort()`) para no mutar la entrada, y promedia los dos
centrales en longitudes pares.

**Efecto secundario documentado:** `_save` persiste solo las apps presentes
en la captura actual. Desinstalar una app **borra su historial de uso** —
no se guarda evidencia de lo que ya no está. Hay un test para ello.

## 4. `baseline_store.dart` — ciclo de vida de las apps

**Objetivo.** Saber qué apps son nuevas, cuáles se actualizaron, cuáles
desaparecieron y cuáles ganaron permisos.

### 4.1 `diffAndUpdate` — flujo con sus cuatro decisiones de honestidad

```mermaid
flowchart TD
    A["diffAndUpdate(current, nowMillis, auditSupported)"] --> B{auditSupported}
    B -- no --> Z["BaselineDiff() vacío"]
    B -- sí --> C["_load(file)"]
    C --> D{"¿existe baseline?"}
    D -- no --> E["Guardar TODO con createdMillis = now — silencio"]
    E --> Z
    D -- sí --> F["Para cada app actual"]
    F --> G{"¿estaba en el baseline?"}
    G -- no --> H["newApps += app"]
    G -- sí --> I{"¿cambió versionName y ninguna es '?'"}
    I -- sí --> J["updatedApps += app"]
    I --> K{"¿el baseline tenía permisos registrados?"}
    K -- "null (pre-v0.7.0)" --> L["No acusar; registrar para el próximo turno"]
    K -- "lista" --> M["gained = actuales − previos"]
    M --> N{"¿gained no vacío?"}
    N -- sí --> O["permissionGains += AppPermGain"]
    F --> P["removed = baseline − actuales"]
    P --> Q["Guardar conservando firstSeenMillis y createdMillis"]
    Q --> R["Devolver BaselineDiff"]
```

Las cuatro decisiones marcadas:

1. **Primera captura en silencio.** Todo lo instalado se registra sin
   reportarse como nuevo: no hay evidencia de cuándo llegó.
2. **`createdMillis`** deja constancia de que esas fechas son de
   inicialización, no de instalación observada. Es lo que permite a
   `installedWithin` no señalar apps con una fecha inventada.
3. **`versionName != '?'` en ambos lados** antes de acusar de
   «actualizada»: un baseline migrado de v0.3/v0.4 no tenía versión, y sin
   esta guarda acusaría a media biblioteca.
4. **`permissions == null` no acusa.** Se registran ahora para poder detectar
   la escalada en el turno siguiente.

Se conserva el `firstSeenMillis` original de cada app conocida; solo las
nuevas reciben `nowMillis`. Las desinstaladas se **podan**: si se reinstalan,
vuelven a contar como nuevas, porque una reinstalación también es un evento.

**Errores.** Un `FormatException` (baseline corrupto) hace que `_load`
devuelva `null` → se reconstruye desde cero **sin acusar a nadie**. Un
`FileSystemException` devuelve diff vacío: sin disco no hay baseline, pero
la captura en vivo sigue funcionando.

### 4.2 `installedWithin`

```dart
if (entry.value.firstSeenMillis >= since &&
    entry.value.firstSeenMillis != loaded.createdMillis)
```

La segunda condición es la que impide señalar apps que entraron con la
inicialización. Con un baseline previo a v0.8.0, `createdMillis` vale `-1`,
que no coincide con ningún `firstSeenMillis` real: el archivo antiguo no
rompe nada y todas sus entradas se consideran de instalación observada.

## 5. `history_store.dart` — evidencia verificable

**Objetivo.** Guardar cada captura como una línea JSON, sellada y encadenada,
con retención acotada.

### 5.1 `append` — sellar antes de escribir

1. `await file.parent.create(recursive: true)` — idempotente.
2. Lee las líneas y toma el `hash` de la **última** como `prevHash`. Si esa
   línea está corrupta (`FormatException`), `prevHash` queda vacío: *la
   cadena arranca de nuevo aquí*, en lugar de abortar.
3. `sealed = Map.from(capture)..remove('hash')` — nunca se sella un hash
   sobre otro hash.
4. `sealed['prevHash'] = prevHash;` y luego
   `sealed['hash'] = _sealHash(sealed)`.
5. Escritura en modo `append` con `flush: true`.
6. `_trim` recorta al final.

**Invariante crítico.** El hash es
`sha256Hex(jsonEncode(mapaSinHash))`. El orden de las claves de
`jsonEncode` en Dart es el de inserción, y es estable **porque el mapa
siempre lo construye el mismo código** (`SnapshotJson.toMap`). Consecuencia
directa: **reordenar los campos de `toMap` invalida la verificación de todas
las capturas ya escritas**. Está anotado en el propio código y es el riesgo
R-03 de [15](15-risks-and-technical-debt.md).

### 5.2 `verifyChain` — qué se considera íntegro

Recorre las líneas manteniendo `expectedPrev`:

- Línea no parseable → `intact = false`, pero **continúa**.
- Línea sin `hash` (legado previo a v0.5.0) → no cuenta como sellada y
  **resetea** `expectedPrev = null`, de modo que el siguiente eslabón no se
  marca roto por un hueco heredado.
- Línea sellada → `sealed++`; se recalcula el hash sobre la copia sin `hash`
  y se compara; se comprueba que `prevHash` coincida con el hash anterior.

Devuelve `ChainReport(total, sealed, intact)`, que el informe PDF imprime
tal cual.

Hay cuatro tests dedicados, incluido *«editar una captura a mano ROMPE la
cadena»* y *«la cadena sigue válida tras el recorte de retención»*.

### 5.3 `_rowFromMap` — proyección tolerante

Convierte una línea completa en la fila resumida que consumen la UI y la
regla de tendencia. Todos los accesos van por `asNum`/comprobación de tipo;
la función local `pct(total, part)` devuelve `0` si el total es 0, evitando
la división por cero. `riskyApps` cuenta las apps con severidad `warning` o
`critical` **sin** reconstruir `AppRisk`. `batteryTempC` es `-1` salvo que
`temperatureAvailable` sea exactamente `true`.

## 6. `sha256.dart` — el hash, línea a línea

**Por qué existe.** Para sellar la cadena sin añadir un paquete de pub.dev ni
pagar un viaje al canal nativo por cada hash.

Implementa FIPS 180-4 de forma directa:

| Bloque | Qué hace |
|---|---|
| `_k` | Las 64 constantes de ronda |
| `_rotr(x, n)` | Rotación a la derecha en 32 bits: `((x >> n) \| (x << (32 - n))) & 0xffffffff` |
| Padding | `bytes.length + 8` redondeado al múltiplo de 64 superior; se escribe `0x80` y la longitud en bits como `Uint64` big-endian |
| `h0..h7` | Los ocho valores iniciales |
| Expansión | `w[0..15]` desde el bloque; `w[16..63]` con las funciones `σ0` / `σ1` |
| Compresión | 64 rondas con `Σ1`, `ch`, `Σ0`, `maj`, `temp1`, `temp2` |
| Salida | Concatenación hexadecimal de los ocho estados, con `padLeft(8, '0')` |

Todas las sumas llevan `& 0xffffffff`: Dart nativo usa enteros de 64 bits
con signo, y sin el enmascarado los acarreos corromperían el resultado.
`~e & 0xffffffff` es necesario por el mismo motivo (`~` en Dart opera sobre
64 bits).

**Verificación.** `test/sha256_test.dart` comprueba los vectores oficiales:
cadena vacía, `"abc"`, un mensaje de dos bloques (56 bytes) y una cadena
UTF-8 multibyte en español.

## 7. `capture_service.dart` — la política única

**Objetivo.** Que la app abierta y el Worker headless hagan exactamente lo
mismo.

Flujo de `capture`:

1. `collectors.collect()` — el único punto de entrada al nativo.
2. Si hay `directoryPath`, dentro de un `try` que captura
   `FileSystemException`:
   - `store.recent()` → historial previo.
   - `baseline.diffAndUpdate(...)`.
   - `baseline.installedWithin(RuleEngine.installCorrelationWindow, ...)`
     — **después** del diff, con el comentario que lo explica: la app recién
     instalada ya tiene su fecha registrada y puede correlacionarse.
   - `UsageBaselineStore(...).updateAndDetect(...)`.
3. `RuleEngine(thresholds: config.thresholds).evaluate(...)` con las cinco
   entradas de contexto.
4. Cálculo de la transición:

   ```dart
   final wentCritical = verdict.severity == Severity.critical &&
       (prior.isEmpty || prior.first.severity != Severity.critical);
   ```

   `prior.first` es la captura **más reciente anterior** (por el orden que
   devuelve `recent`). Así la alerta suena una vez, no cada 15 minutos. Hay
   un test: *«crítico sostenido NO repite la alerta (solo transición)»*.
5. `store.append(SnapshotJson.toMap(snapshot, verdict, diff: diff))` y
   recarga del historial.
6. Devuelve `CaptureOutcome`, cuyo getter `riskyNewApps` filtra las apps
   nuevas con severidad ≠ normal o *sideload*: el caso que merece
   notificación aunque el veredicto global no sea crítico.

**Efectos secundarios:** tres archivos escritos (historial, baseline de apps,
línea base de uso). **Ninguno bloquea el diagnóstico**: si el disco falla, se
evalúa igual y se muestra el resultado.

**Modo sin persistencia:** con `directoryPath == null` no se lee ni escribe
nada. Es el modo que usan los tests de widget.

## 8. `collectors.dart` — el puente que nunca falla

Los 12 métodos siguen la misma plantilla:

```dart
try {
  return await _channel.invokeMethod<T>('nombre', args) ?? neutro;
} on PlatformException {
  return neutro;
} on MissingPluginException {
  return neutro;
}
```

`MissingPluginException` se captura aparte de `PlatformException` por una
razón concreta: es la excepción que aparece **cuando no hay lado nativo**,
que es exactamente el escenario de `flutter test`. Gracias a eso,
`test/widget_test.dart` puede arrancar la app entera sin emulador y
comprobar que *«degrada con elegancia sin canal nativo»*.

Un detalle de sintaxis moderna en `openSystemScreen`:

```dart
'packageName': ?packageName,
```

El elemento condicional `?` omite la clave del mapa si el valor es `null`,
en lugar de enviar `null` por el canal.

## 9. `config_store.dart` — configuración y migraciones

`AppConfig.fromMap` es un ejercicio de compatibilidad hacia atrás:

- **Idioma**: si hay `languageCode` (String) se usa; si no, si hay `spanish`
  (bool) se migra `true → 'es'`, `false → 'en'`; si no, el default (`''`,
  automático).
- **`viewMode`**: se valida contra `{'simple','normal','advanced'}`; un valor
  inválido cae al default en lugar de romper la UI.
- **Numéricos y booleanos**: funciones locales `asInt`/`asBool` con
  *fallback* tomado de `const d = AppConfig()`, así los defaults se declaran
  **una sola vez**.

`ConfigStore.load()` intenta, en orden: el JSON unificado → el archivo
heredado `rootcause-language` de v0.1.x → los valores por defecto. Captura
`FileSystemException` (sin disco, se opera en memoria) y `FormatException`
(config corrupto, defaults sin crash).

`ConfigStore.save()` escribe el JSON y **borra el archivo heredado** si
existía: la migración se completa la primera vez que se guarda.

`AppConfig.thresholds` es el puente al motor: convierte los porcentajes
enteros de la UI en los ratios `double` que espera `RuleThresholds`.

## 10. `snapshot_json.dart` — el export forense

`toMap` construye el mapa completo en un orden fijo. Cuatro decisiones
visibles:

1. **`schemaVersion` primero**, con su política documentada: **agregar**
   campos no sube la versión (los lectores ignoran lo desconocido); solo
   sube si un cambio **rompe** la lectura de un campo ya publicado.
2. **`iconBase64` se omite deliberadamente**: es binario y pesado; la
   evidencia forense es textual y comparable.
3. **`rxBytes24h`/`txBytes24h` solo si son `>= 0`** (`if` dentro del literal
   de mapa). Ausencia de clave = dato no disponible, que es más honesto que
   un `-1` que un lector podría sumar.
4. **`baselineChanges` solo si el diff no está vacío**.

`toJson` usa `JsonEncoder.withIndent('  ')` (legible para el humano que
audita); `toJsonLine` usa `jsonEncode` compacto para el historial.

## 11. `evidence_service.dart` — backup, restore, wipe

- **`writeBackup`** recorre `_backupFiles` (la configuración más los cinco
  archivos de evidencia), lee cada archivo
  si existe (o pone `null`) y escribe `rootcause-backup-<ts>.json` con
  `rootcauseBackup: 1` y `exportedAtMillis`.
- **`restoreBackup`** valida **antes de tocar el disco**: si el contenido no
  parsea o no tiene `rootcauseBackup` numérico, devuelve `false` sin escribir
  nada. Después restaura solo las entradas cuyo valor sea `String`.
- **`wipeEvidence`** borra los cinco archivos de `_evidenceFiles` y,
  recorriendo el directorio, todo lo que empiece por alguno de los
  `_generatedPrefixes` (`rootcause-snapshot-`, `rootcause-backup-`,
  `rootcause-informe-`). **La configuración se conserva**: borrar evidencia
  no es resetear la app.

> **Una sola lista para dos operaciones.** `_evidenceFiles` alimenta el
> backup **y** el borrado; la configuración vive aparte en `_configFile`
> porque es lo único que se respalda pero no se borra. Cuando eran dos
> listas separadas, `rootcause-usage-baseline.json` se quedó fuera de
> ambas: ni se respaldaba ni se borraba (R-01, ya corregido). Añadir un
> archivo de evidencia ahora lo incorpora a las dos a la vez.

## 12. `nearby.dart` y `nearby_store.dart` — cercanía

`NearbySession` acumula en memoria por dirección. `recordScan` incrementa
`_scanCount`, ignora entradas malformadas (`raw is! Map`, dirección no
`String` o vacía) y **conserva el nombre conocido** si un escaneo posterior
llega sin nombre:

```dart
name: name != '?' ? name : previous?.name ?? '?',
```

`isPersistent` exige **dos** condiciones simultáneas: `seenScans >= 3` **y**
un lapso `lastSeen - firstSeen >= 10 min`. Tres escaneos en dos minutos no
son persistencia — hay un test para ese caso exacto. El getter `devices`
ordena persistentes primero y luego por RSSI descendente (más cercano a 0 =
más cerca).

`NearbyStore` (opt-in) persiste **qué días** se vio cada dirección, no cada
avistamiento: es lo que permite detectar un rastreador multi-día sin
acumular una traza minuto a minuto. `dayKey` produce `yyyy-mm-dd` en hora
local. Retención: 300 dispositivos, ordenados por `lastSeenMillis`.

La honestidad está declarada en la UI y en el propio archivo: las MAC
aleatorizadas fragmentan el rastro, y los accesorios propios también
persisten.

## 13. `main.dart` — estado y cableado

### 13.1 `main()` y la captura de errores

Instala **dos** capturas complementarias:

- `FlutterError.onError` — errores del framework; encadena con el handler
  previo para no perder el comportamiento por defecto.
- `runZonedGuarded` — errores asíncronos fuera del framework.

Ambas desembocan en `_recordCrash`, que envuelve todo en un `try/catch`
sobre `Object`: **el registro de un error jamás debe generar otro error
visible**.

### 13.2 `backgroundCapture()` — el entrypoint headless

Anotado con `@pragma('vm:entry-point')` para que la compilación AOT no lo
elimine (no tiene llamadores en Dart; lo invoca el Worker por nombre).

Flujo: `ensureInitialized` → `documentsPath` → `ConfigStore.load` →
`CaptureService.capture` → notificaciones si procede → `refreshWidget` →
**`finally`**: `control.invokeMethod('done')`.

El `finally` es lo que libera el `CountDownLatch` del Worker **pase lo que
pase**. Dentro, dos `catch` específicos: `MissingPluginException` (no hay
Worker esperando, caso de test) y `PlatformException` (el Worker ya expiró).

Dos notificaciones posibles, ambas condicionadas a `config.notifyCritical`:

1. Transición a crítico (`outcome.wentCritical`).
2. Apps nuevas riesgosas (`outcome.riskyNewApps`) — el caso estrella: una app
   con superficie de espía instalada mientras el teléfono vigilaba solo.
   Avisa **aunque el veredicto global no sea crítico**.

### 13.3 `_updateConfig` — el método con más ramas

1. Actualiza el estado y persiste.
2. Si cambió el intervalo → `_applyAutoRefresh()` (cancela y recrea el
   `Timer`).
3. Si se **activó** el segundo plano o la alerta → pide el permiso de
   notificaciones (Android 13+). Si el usuario lo niega, la alerta
   simplemente no aparece y el resto sigue.
4. Si cambió algo del segundo plano → `configureBackgroundCapture`. Si
   devuelve `false` al **activar**, se **revierte y se dice la verdad** con
   un snackbar (`settingsBackgroundUnsupported`), y se sale.
5. Si hay snapshot, **reevalúa sin recapturar**:

   ```dart
   final prior = _history.length > 1 ? _history.sublist(1) : const <HistoryRow>[];
   ```

   Se excluye la primera fila porque **esa fila es la captura que se está
   reevaluando**; incluirla la contaría dos veces en la serie de tendencia.

### 13.4 `_visibleTabs` y la `key` del controlador

Cada `_TabSpec` declara en qué modos aparece. Un `viewMode` desconocido cae
a `'normal'` (segunda validación, además de la de `AppConfig.fromMap`).

```dart
key: ValueKey(visible.length),
```

Sin esa `key`, cambiar de modo Avanzado (10 pestañas) a Simple (3) dejaría un
`TabController` con un índice fuera de rango. La `key` fuerza un controlador
nuevo cuando cambia el número de pestañas.

### 13.5 `_export`, `_generateReport`, `_backup`, `_restore`, `_wipe`

- `_export`: copia el JSON al **portapapeles primero** y luego intenta el
  archivo. Si el archivo falla, el JSON ya está a salvo y el mensaje lo dice.
- `_generateReport`: verifica la cadena (`verifyChain`), construye el PDF,
  lo escribe y lo ofrece por el *share sheet*.
- `_backup`: escribe y comparte; si compartir falla, muestra la ruta.
- `_restore`: si el usuario cancela, `pickAndReadFile` devuelve `null` y no
  pasa nada. Tras restaurar, **recarga la config**, reaplica el temporizador
  y recaptura.
- `_wipe`: **exige confirmación** con un `AlertDialog` antes de borrar.

## 14. `pdf.dart` y `report.dart` — el informe

### 14.1 `PdfDocument`

Modelo interno: una lista de `_Line`, cada una con segmentos `_Seg`
posicionados en X absoluta (lo que permite columnas alineadas pese a usar
una fuente proporcional), tamaño, negrita, espacio previo y, opcionalmente,
un `_Chart`.

`build()` ensambla un PDF 1.4 manualmente: `%PDF-1.4`, catálogo, árbol de
páginas, dos objetos de fuente (Helvetica y Helvetica-Bold, **estándar-14**,
no embebidas), un objeto de contenido y uno de página por cada página, la
tabla `xref` con los desplazamientos exactos y el `trailer`.

Puntos delicados cubiertos por tests:

- **Paginación automática** cuando el contenido excede el alto útil.
- **Codificación WinAnsi** (Latin-1 + puntuación tipográfica) y sustitución
  de `→`, `≥`, `≤` por equivalentes ASCII, preservando los acentos.
- **Escape** de `(`, `)` y `\` en los literales de texto.
- **`xref` correcta**: hay un test que comprueba que cada entrada apunta al
  desplazamiento real del objeto.
- **Gráfico vectorial** dibujado con operadores de trazo del propio PDF.

### 14.2 `buildForensicReportPdf`

Compone, en orden: título e identificación (dispositivo, capa de fabricante
si existe, parche, versión) → veredicto → hallazgos con severidad,
evidencia y recomendación → métricas (memoria, almacenamiento, volúmenes,
batería, apps) → tendencia (gráfico si hay ≥ 3 capturas, más una tabla de
las 10 más recientes) → estado de la cadena de integridad → pie con el
repositorio.

Todo el texto sale de `AppStrings`, así que **el informe se genera en el
idioma configurado**.

## 15. `strings.dart` — cinco idiomas sin framework

El mecanismo es un único método privado:

```dart
String _pick(String es, String en, String pt, String it, String fr) =>
    switch (lang) { AppLang.es => es, /* … */ };
```

Cada texto es un getter o método que llama a `_pick` con las cinco
variantes. No hay `.arb`, ni `intl`, ni generación de código: coherente con
la regla de cero dependencias.

`findings.dart` y `permissions.dart` son `part of` —no imports— **para poder
seguir usando `_pick`, que es privado de la librería**. Es la razón técnica
exacta de que sean `part` y está documentada en sus cabeceras.

`resolveLanguage(code, deviceLanguageCode:)` implementa la cascada:
código explícito conocido → idioma del equipo → inglés. Los tres caminos
tienen test.

Fallbacks: `findingTitle` devuelve el `id` si no lo conoce;
`findingDetail` devuelve `args.join(', ')`; `permissionLabel` humaniza la
constante como último recurso. Nunca se muestra una cadena vacía.

## 16. Capa nativa Android

### 16.1 `AndroidCollectors.collect()` y el aislamiento por sección

```kotlin
"memory" to safe { memory() },
"storage" to safe { storage() },
…
private inline fun <T> safe(block: () -> T): T? = try { block() } catch (_: Throwable) { null }
```

Cada sección se aísla por separado: si `apps()` falla en un fabricante
concreto, se pierde **esa** sección y el resto de la evidencia llega. El
`catch` es de `Throwable`, no de `Exception`, y el comentario explica por
qué: un `Error` no capturado en ese hilo mataría el proceso.

### 16.2 `apps()` — el colector más caro

1. **Precálculo una sola vez** (no por app): `usageByPackage()`,
   los paquetes con accesibilidad activa, los lectores de notificaciones y
   los administradores de dispositivo activos.
2. `nsm` (NetworkStatsManager) **solo si** hay acceso de uso.
3. Cadena de filtros sobre `installedPackages`:
   `applicationInfo != null` → **excluir apps de sistema**
   (`FLAG_SYSTEM`) → **excluirse a sí misma**.
4. `appEntry(...)` por cada app superviviente.

### 16.3 `appEntry` — concedido vs. solicitado

```kotlin
val grantFlags = pkg.requestedPermissionsFlags
val granted = requested.mapIndexedNotNull { i, perm ->
  val isGranted = grantFlags != null && i < grantFlags.size &&
      (grantFlags[i] and PackageInfo.REQUESTED_PERMISSION_GRANTED) != 0
  …
}
```

`requestedPermissions` y `requestedPermissionsFlags` son **arreglos
paralelos**: el permiso `i` tiene su bit de concesión en el índice `i`. La
comprobación `i < grantFlags.size` protege de dispositivos donde los
arreglos no coinciden en longitud.

Esta distinción es lo que permite a la UI mostrar «concedido» resaltado y
«solo pedido» atenuado — la diferencia entre lo que una app *puede* hacer y
lo que *pidió poder* hacer.

Después se componen los `specialFlags`: tres por declaración en el
manifiesto y tres por presencia en los conjuntos de capacidades activas.

### 16.4 `dataUsageByUid`

Suma WiFi y móvil por separado, cada uno en su propio `try`: un transporte
no disponible para ese uid se ignora en lugar de abortar. La bandera `any`
distingue «no hubo tráfico» (devuelve `0, 0`) de «el SO no lo expone»
(devuelve `null`, que arriba se traduce a `-1`).

### 16.5 `CollectorLogic` — las cinco funciones testeables

| Función | Detalle de implementación |
|---|---|
| `isSideloaded` | Un instalador nulo o vacío **también** cuenta: es exactamente lo que ocurre con un APK instalado por `adb` |
| `packagesFromFlattenedComponents` | Tolerante a propósito: el formato lo escribe el SO y varía entre capas de fabricante (separadores sobrantes, entradas sin clase, espacios) |
| `vendorSkin` | Samsung codifica One UI como `mayor*10000 + menor*100` (8.5 → 80500); el resto publica la cadena tal cual. Cadena vacía si no reconoce |
| `rootIndicators` | Rutas `su` + `test-keys` + `verifiedbootstate != green` + `flash.locked == "0"`. Comparación en minúsculas (hay un test con «verde en mayúsculas») |
| `directorySize` | Recorrido **iterativo** con `ArrayDeque`: una caché con miles de subcarpetas no debe agotar la pila. Un directorio ilegible aporta 0 |

`suPathExists` y `prop` se **inyectan como funciones** precisamente para que
los tests JVM no toquen el disco ni el sistema real.

### 16.6 `CollectorsChannel` — un canal, dos contextos

`register(messenger, context, activity?, callbacks?)` se invoca desde la
Activity **y** desde el engine headless del Worker. Los métodos que
requieren interacción del usuario (permisos, selector de archivo) se
resuelven con `false`/`null` cuando no hay Activity, en lugar de fallar.

`collect` y `clearOwnCache` corren en `Thread { … }` y publican el resultado
con `mainHandler.post { … }` — el canal de Flutter exige responder en el
hilo principal.

`bleScan`: verifica permisos, obtiene el `BluetoothLeScanner` (que es `null`
si el Bluetooth está apagado o no existe), arranca el escaneo, y con
`postDelayed(seconds.coerceIn(1, 60) * 1000L)` lo detiene y entrega lo
encontrado. Un `SecurityException` a mitad de escaneo (permiso revocado)
entrega lo visto hasta ese momento.

`shareFile` usa `FileProvider` con la autoridad
`${applicationId}.fileprovider`, limitada por `file_paths.xml` al
`files-path`: **nada fuera del sandbox es compartible por esa vía**.

### 16.7 `BackgroundCaptureWorker`

`doWork()` es síncrono (`Worker`, no `CoroutineWorker`), así que necesita
bloquearse hasta que Dart termine:

1. `CountDownLatch(1)`.
2. En el hilo principal: inicializar el `FlutterLoader` si hace falta, crear
   el `FlutterEngine`, registrar `CollectorsChannel` y el canal de control
   `rootcause/background`, y ejecutar el entrypoint `backgroundCapture`.
3. `latch.await(90, SECONDS)`.
4. Destruir el engine (con `try/catch`: un engine ya muerto no debe tumbar
   el Worker).
5. `Result.success()` si completó; `Result.retry()` si expiró.

`BackgroundCapture.configure` usa `enqueueUniquePeriodicWork` con
`ExistingPeriodicWorkPolicy.UPDATE`, de modo que cambiar la opción
«solo cargando» reemplaza la programación en vez de duplicarla.

### 16.8 `RootCauseWidgetProvider`

Corre en el mismo proceso, así que **lee directamente** la última línea
válida de `rootcause-history.jsonl` con `org.json`. Si no hay historial,
pinta un punto gris y «Sin capturas».

`widgetLang` replica la resolución de idioma de la UI Flutter (incluida la
migración del viejo booleano `spanish`), porque el widget no puede llamar a
`AppStrings`. Los cuatro textos que necesita están duplicados en Kotlin: es
una **duplicación consciente y acotada**, anotada como riesgo R-06 en
[15](15-risks-and-technical-debt.md).

Todo `updateAll` está envuelto en `try/catch (Throwable)`: un widget que
falla no debe afectar capturas ni Worker.

### 16.9 `MainActivity` — permisos y selector de archivos

Guarda tres `MethodChannel.Result` pendientes (BLE, notificaciones,
selección de archivo). Una petición nueva **resuelve la anterior con
`false`/`null`** antes de reemplazarla, evitando un `Result` colgado que
haría fallar el canal.

La lectura del archivo elegido ocurre en un `Thread` con límite de 20 MB y
vuelve al hilo principal con `runOnUiThread`.

### 16.10 `RootCauseApplication` y R8

La `Application` implementa `Configuration.Provider` y el manifiesto elimina
el inicializador automático de `androidx.startup`. Resultado: en el primer
arranque el proceso **no ejecuta nada de WorkManager**.

`proguard-rules.pro` documenta la causa raíz —verificada con el stack trace
real— del crash de arranque de v0.2.0: R8 eliminaba el constructor sin
argumentos de `androidx.work.impl.WorkDatabase_Impl`, que WorkManager
instancia por reflexión (`NoSuchMethodException` → proceso muerto). De ahí
las tres reglas `-keep`.

## 17. Capa nativa iOS

`AppDelegate` registra el mismo canal y despacha:

- `collect` y `clearOwnCache` en cola global.
- `documentsPath` → directorio *Documents*.
- `openSystemScreen` → **solo** `UIApplication.openSettingsURLString`; iOS no
  permite abrir ajustes ajenos, y se devuelve `false` en lugar de fingir.
- `requestBlePermissions`, `configureBackgroundCapture`,
  `requestNotificationPermissions`, `notifyCritical`, `shareFile` → `false`.
- `bleScan`, `pickAndReadFile` → `nil`.

`IosCollectors` declara honestamente lo que no puede observar:
`apps: []` con `appsAuditSupported: false`; `temperatureAvailable: false`;
`transport: "unknown"` y contadores de tráfico en `0`.

`vpnActive()` inspecciona `CFNetworkCopySystemProxySettings()["__SCOPED__"]`
buscando interfaces `tap`, `tun`, `ppp`, `ipsec`, `utun`.

`jailbreakIndicators()` comprueba siete rutas conocidas y, además, intenta
**escribir fuera del sandbox** en `/private/…` con un nombre aleatorio; si
lo consigue, añade `write-outside-sandbox` y borra el archivo de prueba.

> **Sin cobertura de pruebas.** `ios/RunnerTests/RunnerTests.swift` es la
> plantilla de Xcode sin casos propios, y el test de integración solo corre
> en emulador Android. Toda esta capa se valida únicamente por compilación
> (`flutter build ios --no-codesign`). Riesgo R-04 en
> [15](15-risks-and-technical-debt.md).

## 18. Reglas de negocio y casos límite: resumen

| Regla de negocio | Dónde se implementa | Caso límite cubierto |
|---|---|---|
| La primera captura no acusa a nadie | `BaselineStore.diffAndUpdate` | Test: *«la primera captura inicializa el baseline EN SILENCIO»* |
| Una reinstalación es un evento nuevo | Poda de desinstaladas | Test: *«desinstalar y reinstalar vuelve a contar como evento»* |
| Sin 3 muestras independientes no hay anomalía | `UsageBaselineStore._detect` | Test: *«sin muestras independientes no acusa a nadie»* |
| La ausencia de dato nunca es cero | `nonNegInt`, `_record`, `_detect` | Test: *«sin acceso de uso (-1) no se inventa un cero»* |
| Un múltiplo alto bajo el suelo es ruido | `_isAnomalous` | Test: *«un múltiplo alto por debajo del suelo es ruido»* |
| La mediana ignora un día raro | `_median` | Test: *«la mediana ignora un único día raro»* |
| Coincidir en el tiempo no es causar | `_trendSuspects` + textos | Test: *«el texto deja claro que coincidir no es causar»* |
| Una recuperación rompe la tendencia | `_sustainedDrop` | Test: *«una recuperación intermedia rompe la tendencia»* |
| La alerta suena una vez, no cada 15 min | `wentCritical` | Test: *«crítico sostenido NO repite la alerta»* |
| Sin fecha parseable la regla se omite | `_patchAge` | Test: *«fecha no parseable → omitida»* |
| Sin auditoría de apps (iOS) las reglas de app no corren | `auditSupported` en ambos stores | Tests en `baseline_store_test` y `usage_baseline_test` |
| Un archivo corrupto se reconstruye sin acusar | `_load` en los tres stores | Tests en los tres |
| La retención no rompe la cadena | `HistoryStore._trim` + `verifyChain` | Test: *«la cadena sigue válida tras el recorte»* |
| Editar evidencia a mano se detecta | `verifyChain` | Test: *«editar una captura a mano ROMPE la cadena»* |
| Un dato malformado del nativo se ignora, no crashea | `NearbySession.recordScan`, `*.fromMap` | Tests en `nearby_test` y `models_test` |
| Borrar evidencia conserva la configuración | `EvidenceService.wipeEvidence` | Documentado en el código; sin test dedicado |

---

**Anterior:** [05 · Referencia técnica](05-technical-reference.md) ·
**Siguiente:** [07 · Base de datos y persistencia](07-database.md)
