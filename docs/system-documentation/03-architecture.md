# 03 · Arquitectura y mapa mental

> Complementa —no reemplaza— [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md),
> que es el documento canónico del contrato del canal nativo. Aquí se añade
> la lectura de auditoría: capas, patrones, dependencias, estado, errores y
> despliegue.

## 1. Mapa mental del sistema

```mermaid
mindmap
  root(("RootCause Mobile Inspector"))
    Propósito
      Detectar distorsiones anómalas de recursos
      Diagnóstico primero, intervención después
      Evidencia local verificable
    Capas
      UI Flutter (lib/ui + main.dart)
      Núcleo Dart puro (lib/core)
      Puente de plataforma (lib/platform)
      Colectores nativos (Kotlin / Swift)
    Datos
      Snapshot por captura
      Historial JSON Lines sellado
      Baseline de apps
      Línea base de uso por app
      Configuración
    Decisión
      RuleEngine (función pura)
      11 familias de hallazgo
      Umbrales configurables
      Veredicto = máx. severidad + puntaje
    Garantías
      Sin permiso INTERNET
      Sin dependencias de pub.dev
      Degradación segura ante nativo defectuoso
      Cadena de integridad SHA-256
    Entrega
      APK firmado en GitHub Releases
      CI con puertas de calidad
      iOS compila, distribución en pausa
```

## 2. Estilo arquitectónico

**Arquitectura en capas con núcleo aislado y adaptadores de plataforma.**
Es, en la práctica, una *hexagonal* pragmática:

- El **dominio** (motor de reglas, modelos, política de puntaje) es Dart
  puro y no conoce ni Flutter ni el sistema operativo.
- Los **adaptadores** son un único `MethodChannel` con dos implementaciones
  (Kotlin y Swift) y un conjunto de *stores* sobre `dart:io`.
- La **UI** consume el dominio y no contiene reglas de negocio.

Cuatro invariantes sostienen el diseño y aparecen escritas en el propio
código:

1. **Una sola política de captura.** `CaptureService.capture()` es el único
   camino; la app abierta y el *Worker* headless lo ejecutan igual.
2. **El nativo entrega evidencia cruda; Dart decide.** El puntaje de riesgo
   por app se calcula en `AppRisk.fromMap`, no en Kotlin, para que la
   política sea única y testeable.
3. **Degradación segura, nunca crash.** Cualquier fallo del nativo se
   convierte en valores neutros.
4. **Lo que no se puede observar se declara, no se inventa.** Un dato
   ausente viaja como `-1` o con su *flag* de no-disponible, y la regla
   correspondiente se omite.

## 3. Capas y responsabilidades

```mermaid
flowchart TB
    L1["<b>Presentación</b> — lib/ui/ + lib/main.dart<br/>main.dart (estado · pestañas · acciones) · ui/screens/* (una pestaña por archivo)<br/>ui/widgets.dart (semáforo · tarjetas · formateadores) · ui/strings* (5 idiomas)<br/>ui/pdf.dart + ui/report.dart (informe forense) · ui/theme.dart"]
    L3["<b>Puente de plataforma</b> — lib/platform/<br/>collectors.dart (MethodChannel) · capture_service.dart (orquestación) · evidence_service.dart (backup / restore / wipe)"]
    L2["<b>Núcleo compartido</b> — lib/core/ · Dart puro, SIN Flutter<br/>models.dart · rule_engine.dart · history_store.dart · baseline_store.dart<br/>usage_baseline.dart · config_store.dart · nearby.dart · nearby_store.dart<br/>snapshot_json.dart · sha256.dart · crash_log.dart"]
    D1["<b>Nativo Android</b> — Kotlin<br/>CollectorsChannel · AndroidCollectors · CollectorLogic<br/>BackgroundCaptureWorker · NotificationHelper · WidgetProvider"]
    D2["<b>Nativo iOS</b> — Swift<br/>AppDelegate + IosCollectors"]
    E1(["APIs públicas de Android"])
    E2(["APIs públicas de iOS"])
    L1 --> L3
    L1 --> L2
    L3 --> L2
    L3 --> D1
    L3 --> D2
    D1 --> E1
    D2 --> E2
```

| Capa | Responsabilidad | Qué NO hace |
|---|---|---|
| **Presentación** (`lib/ui/`, `lib/main.dart`) | Render, navegación por pestañas, entrada del usuario, traducción de ids a texto, informe PDF | No decide severidades ni umbrales |
| **Núcleo** (`lib/core/`) | Modelos, motor de reglas, líneas base, persistencia, serialización, hash | No importa `package:flutter` |
| **Plataforma** (`lib/platform/`) | Invocación del canal, orquestación de la captura, evidencia portable | No contiene reglas de decisión |
| **Nativo** (`android/`, `ios/`) | Leer el estado real del SO, permisos, notificaciones, WorkManager, widget, *share sheet* | No puntúa riesgo ni evalúa reglas |

**Verificación de la frontera del núcleo:** ningún archivo de `lib/core/`
importa `package:flutter`. Todas sus dependencias son `dart:io`,
`dart:convert`, `dart:typed_data` y archivos del propio núcleo. Eso es lo
que permite ejecutar el motor completo en CI sin emulador.

## 4. Dependencias entre componentes

```mermaid
flowchart LR
    MAIN["main.dart"] --> SCREENS["ui/screens.dart"]
    MAIN --> STRINGS["ui/strings.dart"]
    MAIN --> THEME["ui/theme.dart"]
    MAIN --> REPORT["ui/report.dart"]
    MAIN --> CAPSVC["platform/capture_service.dart"]
    MAIN --> COLL["platform/collectors.dart"]
    MAIN --> EVID["platform/evidence_service.dart"]
    MAIN --> CFG["core/config_store.dart"]
    MAIN --> CRASH["core/crash_log.dart"]
    MAIN --> NEAR["core/nearby.dart"]
    MAIN --> NEARST["core/nearby_store.dart"]
    MAIN --> HIST["core/history_store.dart"]
    MAIN --> SJSON["core/snapshot_json.dart"]
    MAIN --> RE["core/rule_engine.dart"]
    CAPSVC --> COLL
    CAPSVC --> RE
    CAPSVC --> HIST
    CAPSVC --> BASE["core/baseline_store.dart"]
    CAPSVC --> UB["core/usage_baseline.dart"]
    CAPSVC --> SJSON
    CAPSVC --> CFG
    RE --> MODELS["core/models.dart"]
    RE --> HIST
    RE --> BASE
    RE --> UB
    HIST --> SHA["core/sha256.dart"]
    HIST --> MODELS
    SJSON --> MODELS
    SJSON --> BASE
    CFG --> RE
    REPORT --> PDF["ui/pdf.dart"]
    REPORT --> HIST
    SCREENS --> WIDG["ui/widgets.dart"]
    COLL --> MODELS
```

Observaciones de acoplamiento:

- **No hay ciclos** entre archivos del núcleo. `config_store.dart` importa
  `rule_engine.dart` únicamente para construir `RuleThresholds`; la
  dirección inversa no existe.
- `main.dart` es el punto de mayor acoplamiento del proyecto (importa 16
  módulos). Es el *composition root*: concentra el estado y el cableado.
  Ver [15 · Riesgos](15-risks-and-technical-debt.md).
- `ui/report.dart` importa `screens.dart` solo para reusar dos
  formateadores (`formatBytes`, `formatTimestamp`), con `show` explícito.

## 5. Patrones de diseño identificados

| Patrón | Dónde | Para qué |
|---|---|---|
| **Capas / Hexagonal pragmática** | `core` ↔ `platform` ↔ nativo | Aislar el dominio del SO |
| **Adapter** | `PlatformCollectors` | Traducir el canal nativo a modelos Dart |
| **Facade** | `CaptureService` | Un único punto para «tomar una captura» |
| **Strategy parametrizada** | `RuleEngine(thresholds:)` | Cambiar umbrales sin tocar la lógica |
| **Value Object inmutable** | `Snapshot`, `Finding`, `Verdict`, `AppConfig`… | Todo `const` y `final`; sin mutación compartida |
| **Factory con validación defensiva** | `*.fromMap` | Convertir mapas no confiables en modelos seguros |
| **Repository** | `HistoryStore`, `BaselineStore`, `UsageBaselineStore`, `ConfigStore`, `NearbyStore` | Encapsular el acceso a archivos |
| **Barrel / re-export** | `lib/ui/screens.dart` | Preservar `import 'ui/screens.dart'` tras dividir un monolito |
| **Extension methods sobre `part`** | `strings/findings.dart`, `strings/permissions.dart` | Partir un archivo grande sin exponer `_pick` |
| **Null Object** | Snapshot vacío ante fallo del nativo | Evitar ramas de error en toda la UI |
| **Dependency injection por parámetro** | `CollectorLogic.rootIndicators(suPathExists:)`, `vendorSkin(prop)` | Probar sin tocar disco ni SO |
| **Builder** | `PdfDocument` | Componer el documento y luego `build()` |
| **Observer (del SO)** | `AppWidgetProvider`, `Worker` | Reaccionar a ciclos del sistema |

## 6. Principios y prácticas de ingeniería observados

- **Honestidad sobre completitud**: si un dato no está disponible, la regla
  se **omite**; nunca se sustituye por un valor plausible. Aparece
  explícitamente en `_patchAge`, `_battery`, `UsageBaselineStore._detect`.
- **Fail-safe, no fail-fast, en el borde**: `AndroidCollectors.safe { }`
  captura `Throwable` (no solo `Exception`) porque un `Error` no capturado
  en un hilo mataría el proceso.
- **Una sola fuente de verdad** para versión (`pubspec.yaml`), ícono
  (`make_app_icons.py`), política de captura (`CaptureService`) y traducción
  (`AppStrings`).
- **Testabilidad como criterio de diseño**: la regla declarada en
  `CollectorLogic.kt` es literal — *«si se puede escribir un test que falle
  cuando la lógica esté mal, va aquí»*.
- **Compatibilidad hacia atrás explícita**: cada *store* documenta cómo
  migra formatos de versiones anteriores sin acusar falsos positivos.
- **Retención acotada en todo lo que crece**: historial 500 líneas, uso 48
  muestras/app, cercanía 300 dispositivos, crashlog 20 entradas.
- **Comentarios que explican el porqué**, incluida la causa raíz de fallos
  históricos (el crash de arranque de v0.2.0 está documentado en
  `proguard-rules.pro` con su stack trace).

## 7. Flujo principal: de la interfaz a los datos

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant UI as InspectorHome (main.dart)
    participant CS as CaptureService
    participant PC as PlatformCollectors
    participant CH as MethodChannel<br/>rootcause/collectors
    participant N as AndroidCollectors (Kotlin)
    participant BS as BaselineStore
    participant UB as UsageBaselineStore
    participant RE as RuleEngine
    participant HS as HistoryStore

    U->>UI: pulsa ↻
    UI->>CS: capture(config, directoryPath)
    CS->>PC: collect()
    PC->>CH: invokeMethod("collect")
    CH->>N: collect() en hilo aparte
    N-->>CH: mapa (memory, storage, battery, network, apps, device)
    CH-->>PC: Map
    PC-->>CS: Snapshot.fromCollectorMap (defaults seguros)
    CS->>HS: recent() → capturas previas
    CS->>BS: diffAndUpdate(apps) → nuevas / actualizadas / eliminadas / escaladas
    CS->>BS: installedWithin(12 h) → instalaciones recientes
    CS->>UB: updateAndDetect(apps) → anomalías de consumo
    CS->>RE: evaluate(snapshot, history, newApps, permGains, usageAnomalies, recentInstalls)
    RE-->>CS: Verdict (severidad, puntaje, hallazgos)
    CS->>HS: append(SnapshotJson.toMap(...)) → sellado SHA-256
    CS-->>UI: CaptureOutcome (+ wentCritical, baselineDiff)
    UI->>PC: refreshWidget()
    UI-->>U: semáforo, hallazgos, evidencia y recomendación
```

Puntos que conviene retener:

- El orden **`diffAndUpdate` antes de `installedWithin`** no es casual: la
  app recién instalada necesita tener su fecha ya registrada para poder
  correlacionarse con el deterioro de recursos.
- El sellado ocurre **dentro** de `HistoryStore.append`, no en el llamador:
  la evidencia no puede anexarse sin sellarse.
- `wentCritical` es una **transición**, no un estado: solo es `true` si la
  captura anterior no era crítica. Así la alerta avisa una vez.

## 8. Diagrama de componentes

```mermaid
flowchart TB
    subgraph APP["Proceso de la app"]
        subgraph FLU["Motor Flutter"]
            UIC["UI + estado (InspectorHome)"]
            COREC["Núcleo Dart (reglas + stores)"]
        end
        subgraph KT["Android nativo (mismo proceso)"]
            ACT["MainActivity"]
            CHAN["CollectorsChannel"]
            COLK["AndroidCollectors + CollectorLogic"]
            NOTIF["NotificationHelper"]
            WIDGET["RootCauseWidgetProvider"]
            APPC["RootCauseApplication (WorkManager on-demand)"]
        end
        subgraph BG["Engine headless"]
            WORKER["BackgroundCaptureWorker"]
            DARTBG["entrypoint Dart backgroundCapture()"]
        end
    end
    FS[("Sandbox de archivos<br/>context.filesDir")]
    OS(("APIs del SO"))
    UIC --> COREC
    UIC --> CHAN
    ACT --> CHAN
    CHAN --> COLK
    CHAN --> NOTIF
    CHAN --> WIDGET
    COLK --> OS
    WORKER --> DARTBG
    DARTBG --> COREC
    WORKER --> CHAN
    COREC --> FS
    WIDGET --> FS
    APPC -.provee configuración.-> WORKER
```

El **widget del launcher lee el historial directamente** desde
`context.filesDir` porque corre en el mismo proceso: no hay servicio
intermedio ni lógica duplicada, solo la última línea del JSON Lines.

## 9. Procesos síncronos y asíncronos

| Proceso | Naturaleza | Mecanismo | Nota |
|---|---|---|---|
| `collect` nativo Android | Asíncrono | `Thread { … }` + `Handler(mainLooper).post` | Nunca en el hilo de UI |
| `collect` nativo iOS | Asíncrono | `DispatchQueue.global(qos:.userInitiated)` | Idem |
| `clearOwnCache` | Asíncrono | Hilo propio en ambas plataformas | Puede recorrer muchos archivos |
| `bleScan` | Asíncrono con temporizador | `ScanCallback` + `postDelayed(seconds)` | Acotado a 1–60 s |
| Todo el núcleo Dart de disco | Asíncrono | `Future` sobre `dart:io` | `HistoryStore`, `BaselineStore`, … |
| `RuleEngine.evaluate` | **Síncrono y puro** | — | Sin E/S; por eso se testea trivialmente |
| Auto-captura | Asíncrono periódico | `Timer.periodic` en `_applyAutoRefresh` | Solo con la app en primer plano |
| Captura en segundo plano | Asíncrono periódico del SO | `PeriodicWorkRequest` (≥ 15 min) | Espera con `CountDownLatch` y 90 s de límite |
| Refresco del widget | Asíncrono | *Push* tras captura + ciclo de 30 min del launcher | `updatePeriodMillis="1800000"` |
| Selección de archivo | Asíncrono | `startActivityForResult` + hilo de lectura | Máx. 20 MB |

## 10. Manejo de estado

No hay librería de gestión de estado. El patrón es el mínimo de Flutter:

- **`_InspectorHomeState`** es el único `StatefulWidget` con estado de
  negocio: `_config`, `_snapshot`, `_verdict`, `_history`, `_loading`,
  `_nearby`, `_nearbyStatus`, `_crashLog`, `_dataDir`.
- Las pantallas son **`StatelessWidget`** que reciben datos y *callbacks*.
  Solo dos guardan estado propio, y es puramente de interacción:
  `HistoryScreen` (selección A/B) y `OnboardingScreen` (página y modo).
- El estado **persistente** vive en archivos; se recarga en `_bootstrap()`.
- Detalle de implementación digno de mención: el `DefaultTabController`
  lleva `key: ValueKey(visible.length)`, de modo que cambiar de modo de
  visualización reconstruye el controlador y evita un índice fuera de rango.

```mermaid
stateDiagram-v2
    [*] --> Bootstrap: initState
    Bootstrap --> Onboarding: onboardingSeen == false
    Bootstrap --> Loading: onboardingSeen == true
    Onboarding --> Loading: onDone(viewMode)
    Loading --> Ready: captura completada
    Ready --> Loading: ↻ manual · Timer · cambio que fuerza recaptura
    Ready --> Ready: cambio de umbral (reevalúa sin recapturar)
    Ready --> [*]: dispose (cancela el Timer)
```

Una sutileza relevante: al cambiar un umbral, `_updateConfig` **reevalúa la
captura actual sin volver a colectar**, y excluye la primera fila del
historial de la serie de tendencia porque esa fila *es* la captura que se
está reevaluando.

## 11. Manejo de errores

La estrategia es uniforme: **degradar a un valor neutro y seguir**, dejando
rastro local cuando aporta diagnóstico.

| Frontera | Qué se captura | A qué degrada |
|---|---|---|
| Colector nativo (por sección) | `Throwable` | `null` → el modelo Dart usa defaults |
| Canal `collect` en Kotlin | `Throwable` | `emptyMap()` → snapshot neutro |
| `PlatformCollectors.*` | `PlatformException`, `MissingPluginException` | Snapshot vacío, `false`, `0` o `null` según el método |
| *Stores* de disco | `FileSystemException`, `FormatException` | Valores por defecto; el archivo se reconstruye |
| Línea corrupta del historial | `FormatException`, `TypeError` | Se ignora esa línea; el resto se conserva |
| Baseline / uso corruptos | `FormatException` | Se reconstruyen **sin acusar a nadie** |
| Errores no capturados de la UI | `FlutterError.onError` + `runZonedGuarded` | Se registran en `rootcause-crashlog.txt` |
| `CrashLog.record` | `Object` (todo) | Silencio deliberado: registrar el fallo del registro no tiene fin |
| Widget del launcher | `Throwable` | El widget no se actualiza; no afecta capturas ni Worker |
| Notificación | `Throwable` | `false`; el Worker sigue |
| `BackgroundCaptureWorker` | `Exception` + *timeout* de 90 s | `Result.retry()` si no completó |

Consecuencia arquitectónica: **la app no tiene pantallas de error**. Un
fallo del nativo produce un snapshot de ceros que la UI muestra con
normalidad. Esto es deliberado (nunca dejar al usuario sin app) y a la vez
es el riesgo R-05 de [15 · Riesgos](15-risks-and-technical-debt.md): un
snapshot vacío y uno legítimamente en cero son indistinguibles en la UI.

## 12. Autenticación y autorización

**No existen.** No hay usuarios, sesiones, contraseñas, tokens ni roles.

Lo que sí existe es un modelo de **autorización delegada al sistema
operativo**: la app solo puede leer lo que el SO le concede, y los permisos
sensibles son opt-in explícito del usuario.

| Permiso | Cuándo se pide | Si se niega |
|---|---|---|
| `ACCESS_NETWORK_STATE` | En instalación (normal) | — |
| `QUERY_ALL_PACKAGES` | En instalación (normal) | — |
| `BLUETOOTH_SCAN` / `ACCESS_FINE_LOCATION` (≤ API 30) | Al pulsar «Escanear» en Cercanía | `NearbyStatus.denied`, visible en pantalla |
| `POST_NOTIFICATIONS` (API 33+) | Al activar segundo plano o alerta de crítico | La alerta no aparece; el resto funciona |
| `PACKAGE_USAGE_STATS` | **Nunca lo pide la app**: el usuario lo concede en Ajustes | `foregroundMillis24h` y datos = `-1`; las reglas de uso se omiten |

El acceso de uso merece una nota: es un permiso especial que una app **no
puede autoconcederse**. `AndroidCollectors.usageAccessGranted()` lo consulta
vía `AppOpsManager` y, si no está, ni siquiera intenta leer las estadísticas.

## 13. Persistencia y caché

- **Persistencia**: archivos planos en `context.filesDir` (Android) /
  *Documents* (iOS). Sin SGBD, sin SQLite, sin `SharedPreferences`.
- **Caché de aplicación**: la app **mide** su propia caché
  (`cacheDir` + `codeCacheDir` + `externalCacheDir`) y ofrece limpiarla.
  No mantiene ninguna caché de cómputo propia.
- **Caché en memoria**: solo la sesión de cercanía (`NearbySession`), que se
  pierde al cerrar la app salvo que el histórico opt-in esté activo.

Detalle completo en [07 · Base de datos y persistencia](07-database.md).

## 14. Procesos en segundo plano

```mermaid
sequenceDiagram
    autonumber
    participant WM as WorkManager
    participant W as BackgroundCaptureWorker
    participant FE as FlutterEngine headless
    participant D as backgroundCapture() (Dart)
    participant CH as CollectorsChannel
    participant CTRL as canal rootcause/background

    WM->>W: doWork() (≥15 min · opcional solo-cargando)
    W->>FE: crear engine + ensureInitializationComplete
    W->>CH: register(messenger, applicationContext)
    W->>CTRL: setMethodCallHandler("done")
    W->>D: executeDartEntrypoint("backgroundCapture")
    D->>CH: collect / documentsPath
    D->>D: CaptureService.capture(config, dir)
    alt wentCritical
        D->>CH: notifyCritical(título, cuerpo)
    end
    alt hay apps nuevas riesgosas
        D->>CH: notifyCritical(alerta de app nueva)
    end
    D->>CH: refreshWidget()
    D->>CTRL: invokeMethod("done")
    CTRL-->>W: latch.countDown()
    W->>FE: destroy()
    W-->>WM: success() (o retry() si expiraron los 90 s)
```

Tres decisiones destacables:

1. **El mismo entrypoint Dart, no una reimplementación en Kotlin.** El
   Worker levanta un engine sin UI y ejecuta `backgroundCapture()` de
   `lib/main.dart`, que reusa `CaptureService`.
2. **WorkManager se inicializa bajo demanda.** `RootCauseApplication`
   implementa `Configuration.Provider` y el manifiesto **elimina** el
   inicializador automático de `androidx.startup`: en el primer arranque el
   proceso no ejecuta nada de WorkManager.
3. **R8 conserva WorkManager íntegro.** `proguard-rules.pro` documenta la
   causa raíz del crash de arranque de v0.2.0: R8 eliminaba el constructor
   sin argumentos de `WorkDatabase_Impl`, instanciado por reflexión.

## 15. Diagrama de despliegue

```mermaid
flowchart TB
    subgraph DEV["💻 Desarrollo"]
        SRC["Repositorio Git"]
        LOCAL["flutter run · ci-local.sh"]
    end
    subgraph GH["☁️ GitHub Actions"]
        CI["ci.yml — formato · analyze · 139 tests · APK · tests JVM · guardián INTERNET · iOS sin firma"]
        INT["integration-android.yml — emulador nocturno"]
        REL["release-android.yml — tag v* → APKs firmados + SHA256SUMS"]
        PAGES["deploy-landing.yml — GitHub Pages"]
    end
    subgraph DIST["📦 Distribución"]
        RELEASES["GitHub Releases (APK + hashes)"]
        LANDING["GitHub Pages (landing)"]
    end
    subgraph DEVICE["📱 Dispositivo del usuario"]
        APK["APK instalado"]
        SANDBOX[("Sandbox privado: historial, baselines, config, informes")]
    end
    SRC --> CI
    SRC --> INT
    SRC --> REL
    SRC --> PAGES
    LOCAL --> SRC
    REL --> RELEASES
    PAGES --> LANDING
    RELEASES -->|descarga manual del usuario| APK
    APK --> SANDBOX
```

**No hay servidores.** No existe backend, ni base de datos remota, ni
telemetría. Toda la «infraestructura» es CI/CD y hospedaje estático de la
landing. El único canal entre el proyecto y el usuario es la descarga
voluntaria de un APK.

## 16. Diagrama entidad-relación (persistencia local)

El sistema no usa un SGBD; el diagrama modela las **entidades lógicas** que
viven en archivos, para poder razonar sobre ellas como un auditor esperaría.

```mermaid
erDiagram
    CAPTURA ||--|| VEREDICTO : "produce"
    CAPTURA ||--o{ HALLAZGO : "sustenta"
    CAPTURA ||--|| MEMORIA : "mide"
    CAPTURA ||--|| ALMACENAMIENTO : "mide"
    ALMACENAMIENTO ||--o{ VOLUMEN : "incluye"
    CAPTURA ||--|| BATERIA : "mide"
    CAPTURA ||--|| RED : "mide"
    CAPTURA ||--|| DISPOSITIVO : "describe"
    CAPTURA ||--o{ APP : "audita"
    CAPTURA }o--|| CAPTURA : "prevHash encadena"
    APP ||--o{ MUESTRA_USO : "acumula"
    APP ||--o| ENTRADA_BASELINE : "registra"
    DISPOSITIVO_BLE ||--o{ DIA_VISTO : "reaparece"

    CAPTURA {
        int timestampMillis PK
        int schemaVersion
        string hash
        string prevHash
    }
    VEREDICTO {
        string severity
        int score
    }
    HALLAZGO {
        string id
        string severity
        list args
    }
    APP {
        string packageName PK
        string label
        string versionName
        int riskScore
        string severity
        bool sideloaded
        list dangerousPermissions
        list grantedPermissions
        list specialFlags
        int foregroundMillis24h
        int rxBytes24h
        int txBytes24h
    }
    ENTRADA_BASELINE {
        string packageName PK
        int firstSeenMillis
        string versionName
        list permissions
    }
    MUESTRA_USO {
        int t PK
        int d
        int f
    }
    DISPOSITIVO_BLE {
        string address PK
        string name
        int lastSeenMillis
    }
    DIA_VISTO {
        string day PK
    }
```

Diccionario de datos completo, archivo por archivo y campo por campo, en
[07 · Base de datos y persistencia](07-database.md).

## 17. Trade-offs arquitectónicos asumidos

| Decisión | Se gana | Se paga |
|---|---|---|
| Flutter en vez de binario nativo | Un código para Android e iOS | Engine de ≈ 9–10 MB **por arquitectura** en el APK |
| Cero dependencias de pub.dev | Superficie mínima, auditabilidad total | SHA-256 y generador PDF escritos a mano y mantenidos aquí |
| `MethodChannel` propio en vez de plugins | Contrato único, control de qué se lee | Dos implementaciones nativas que mantener sincronizadas |
| JSON Lines en vez de SQLite | Sin deps nativas extra; formato inspeccionable | Sin consultas; leer el historial es releer el archivo |
| Sin permiso `INTERNET` | Privacidad verificable, no prometida | Imposible push remoto, actualización in-app o telemetría de errores |
| Estado con `setState` | Simplicidad, cero *boilerplate* | `main.dart` concentra 638 líneas de cableado |
| Degradación silenciosa | La app nunca se cae por el nativo | Un fallo del colector puede pasar inadvertido |

El trade-off del peso del APK está cuantificado en
[`docs/ARCHITECTURE.md`](../ARCHITECTURE.md#trade-off-honesto-peso-del-apk-flutter-vs-rust);
la elección de Flutter frente a nativo puro, React Native o Rust+FFI, en
[`docs/FLUTTER_PARA_ROOTCAUSE.md`](../FLUTTER_PARA_ROOTCAUSE.md).

---

**Anterior:** [02 · Instalación y ejecución](02-installation-and-execution.md) ·
**Siguiente:** [04 · Mapa completo del código](04-code-map.md)
