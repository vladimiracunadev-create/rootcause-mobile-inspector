# 01 · Descripción general del sistema

> Punto de entrada. Empieza por lo simple y baja al detalle.

## 1. Qué es

**RootCause Mobile Inspector** es una **aplicación móvil de diagnóstico
forense** para Android e iOS, construida con Flutter. Toma «fotografías»
(*snapshots*) del estado del dispositivo, las evalúa con un motor de reglas
que corre **dentro del propio teléfono** y emite un veredicto tipo semáforo
(🟢 normal / 🟡 advertencia / 🔴 crítico) acompañado de **hallazgos con
evidencia y recomendación**.

Es el hermano móvil de
[rootcause-windows-inspector](https://github.com/vladimiracunadev-create/rootcause-windows-inspector):
comparte su filosofía, sus ids de hallazgo y su lema: *diagnóstico primero,
intervención después*.

Definición operativa, tomada literalmente del `pubspec.yaml`:

> «sensor forense de diagnóstico para Android e iOS […] vigila distorsiones
> anómalas de recursos, audita la superficie de permisos y deja evidencia
> local exportable. Cero telemetría.»

## 2. Qué problema resuelve

La premisa del producto es que **cualquier distorsión anómala de los
recursos del dispositivo puede ser el primer indicio de que algo está
ocurriendo**: memoria que se agota, almacenamiento que cae, batería que se
calienta, una app que de pronto consume cientos de veces más datos que de
costumbre.

| Pregunta del usuario | Qué aporta RootCause | Dónde vive |
|---|---|---|
| ¿Por qué mi teléfono va lento? | Semáforo global + presión de memoria y almacenamiento con umbrales configurables | `rule_engine.dart` → `_memory`, `_storage` |
| ¿Qué app tiene una superficie de permisos peligrosa? | Puntaje de riesgo por app sobre permisos peligrosos, *sideload* y capacidades especiales (Android) | `models.dart` → `AppRisk.fromMap` |
| ¿Hay algo espiándome? | Detección de capacidades **concedidas y activas**: servicio de accesibilidad, lector de notificaciones, administrador de dispositivo | `AndroidCollectors.apps()` + `CollectorLogic.packagesFromFlattenedComponents` |
| ¿Esta app está haciendo algo raro? | Compara cada app **consigo misma**: consumo de datos y tiempo en pantalla contra su propia mediana histórica | `usage_baseline.dart` |
| ¿Hay indicios de root/jailbreak? | Binarios `su`, build `test-keys`, *verified boot* y bootloader (Android); rutas conocidas y escritura fuera del sandbox (iOS) | `CollectorLogic.rootIndicators`, `IosCollectors.jailbreakIndicators` |
| El teléfono empeoró, ¿desde cuándo? | Regla de tendencia sobre el historial + correlación con instalaciones recientes | `rule_engine.dart` → `_trend`, `_trendSuspects` |
| ¿Cómo dejo constancia del estado actual? | Export JSON forense, informe PDF e historial sellado con cadena SHA-256 | `snapshot_json.dart`, `report.dart`, `history_store.dart` |

## 3. Qué NO es (límites declarados)

- **No es un antivirus ni un EDR**: no elimina malware, no bloquea procesos,
  no pone nada en cuarentena.
- **No interviene por sí mismo**: cuando hay una acción posible, abre la
  pantalla del sistema donde el usuario sí puede actuar
  (`openSystemScreen`).
- **No inspecciona el tráfico de red por app**: sería incompatible con la
  regla «cero red» (renuncia deliberada, ver [ROADMAP](../ROADMAP.md)).
- **Los indicadores de root/jailbreak son indicios, no pruebas** — así se
  declara en la propia UI (`strings.rootNote`).

## 4. A quién está dirigido

| Actor | Qué hace con el sistema |
|---|---|
| **Persona usuaria no técnica** | Instala el APK, pulsa ↻ y lee el semáforo. El modo de visualización **Simple** (por defecto desde v0.8.0) reduce la app a 3 pestañas. |
| **Persona usuaria técnica / analista** | Modo **Avanzado**: 10 pestañas, umbrales editables, escaneo BLE, export JSON, informe PDF, verificación de la cadena de integridad. |
| **Auditor / evaluador** | Lee el código y el JSON forense; verifica el claim «cero red» sobre el manifiesto fusionado de release. |
| **Desarrollador** | Compila, ejecuta los 139 tests Dart y los 20 tests JVM, extiende reglas y colectores. |

No hay cuentas, roles ni autenticación: **el sistema no tiene concepto de
usuario**. Quien tiene el teléfono desbloqueado tiene toda la app.

## 5. Casos de uso principales

```mermaid
flowchart LR
    U(("👤 Persona usuaria")) --> C1["Tomar una captura y leer el semáforo"]
    U --> C2["Auditar los permisos de una app"]
    U --> C3["Revisar el historial y comparar A → B"]
    U --> C4["Exportar evidencia (JSON / PDF / backup)"]
    U --> C5["Ajustar umbrales e idioma"]
    U --> C6["Escanear dispositivos Bluetooth cercanos"]
    SO(("🤖 Sistema operativo")) --> C7["Captura periódica en segundo plano"]
    C7 --> C8["Notificación local de veredicto crítico"]
    C7 --> C9["Actualizar el widget de pantalla de inicio"]
```

1. **Captura manual**: el usuario pulsa ↻ (o abre la app) → colecta →
   evalúa → muestra veredicto y hallazgos → sella la captura en el historial.
2. **Auto-captura**: temporizador en primer plano, 5 min por defecto,
   configurable a 0 (apagado) / 1 / 5 / 15 min.
3. **Captura en segundo plano** (Android, opt-in): WorkManager cada ≥15 min,
   opcionalmente solo con el teléfono cargando; puede emitir una notificación
   **local** al pasar a crítico.
4. **Auditoría de apps** (Android): permisos en lenguaje humano, distinguiendo
   *concedido* de *solo solicitado*, con ícono real y consumo de 24 h.
5. **Evidencia**: export JSON forense, informe PDF compartible, backup /
   restauración / borrado.
6. **Cercanía**: escaneo Bluetooth LE manual (opt-in), con marca de
   persistencia y, opcionalmente, histórico por días.

## 6. Funcionalidades principales

| Pestaña | Función | Plataforma | Archivo |
|---|---|---|---|
| Resumen | Semáforo, hallazgos, memoria, almacenamiento, batería, botón de intervención | Android · iOS | [`summary.dart`](../../lib/ui/screens/summary.dart) |
| Apps | Auditoría por app con ícono, permisos humanizados y uso 24 h | Android | [`apps.dart`](../../lib/ui/screens/apps.dart) |
| Señaladas | Solo apps con puntaje de riesgo elevado, ordenadas por riesgo | Android | [`apps.dart`](../../lib/ui/screens/apps.dart) |
| Red | Transporte, VPN, red medida, ancho de banda, tráfico acumulado | Android (parcial en iOS) | [`network.dart`](../../lib/ui/screens/network.dart) |
| Almacenamiento | Volumen interno, SD/USB detectados, caché propia con limpieza | Android · iOS | [`storage.dart`](../../lib/ui/screens/storage.dart) |
| Dispositivo | Hardware, OS, capa de fabricante, parche, indicios de root | Android · iOS | [`device.dart`](../../lib/ui/screens/device.dart) |
| Cercanía | Escaneo Bluetooth LE manual, persistencia | Android | [`nearby.dart`](../../lib/ui/screens/nearby.dart) |
| Historial | Gráfico de tendencia y comparación A→B con deltas | Android · iOS | [`history.dart`](../../lib/ui/screens/history.dart) |
| Configuración | Modo de vista, capturas, umbrales, idioma, evidencia | Android · iOS | [`settings.dart`](../../lib/ui/screens/settings.dart) |
| Acerca | Versión, autor, filosofía, privacidad, registro local de errores | Android · iOS | [`about.dart`](../../lib/ui/screens/about.dart) |

Las pestañas visibles dependen del **modo de visualización**
(`_visibleTabs` en [`main.dart`](../../lib/main.dart)):

| Modo | Pestañas visibles |
|---|---|
| `simple` (por defecto) | Resumen · Señaladas · Configuración |
| `normal` | Todas salvo Cercanía (9) |
| `advanced` | Todas (10) |

## 7. Flujo general de funcionamiento

```mermaid
flowchart TB
    T["Disparo: manual · temporizador · WorkManager"] --> COL["PlatformCollectors.collect()"]
    COL --> NAT["Nativo Kotlin / Swift — APIs públicas del SO"]
    NAT --> SNAP["Snapshot.fromCollectorMap (validación defensiva)"]
    SNAP --> BL["BaselineStore.diffAndUpdate — nuevas / actualizadas / eliminadas / escaladas"]
    SNAP --> UB["UsageBaselineStore.updateAndDetect — anomalías de consumo"]
    SNAP --> HS0[("HistoryStore.recent — capturas previas")]
    BL --> RE["RuleEngine.evaluate"]
    UB --> RE
    HS0 --> RE
    RE --> V["Verdict: severidad · puntaje · hallazgos"]
    V --> HS[("HistoryStore.append — sellado SHA-256")]
    V --> UI["UI Material 3: semáforo + hallazgos"]
    V --> NOTIF["Notificación local (solo en la TRANSICIÓN a crítico)"]
    V --> W["Widget de pantalla de inicio"]
    UI --> EXP["Export JSON · PDF · backup"]
```

La política de captura vive en **un solo lugar**
([`capture_service.dart`](../../lib/platform/capture_service.dart)): la app
abierta y el *Worker* de segundo plano ejecutan exactamente la misma función,
así que no pueden divergir.

## 8. Entradas y salidas

### Entradas

| Entrada | Origen | Contrato |
|---|---|---|
| Estado del dispositivo | APIs públicas de Android/iOS vía `MethodChannel` | Mapa documentado en [09](09-apis-and-integrations.md) |
| Preferencias del usuario | UI → `rootcause-config.json` | [`AppConfig`](../../lib/core/config_store.dart) |
| Historial previo | `rootcause-history.jsonl` | [`HistoryRow`](../../lib/core/history_store.dart) |
| Baseline de apps | `rootcause-apps-baseline.json` | [`BaselineStore`](../../lib/core/baseline_store.dart) |
| Línea base de uso | `rootcause-usage-baseline.json` | [`UsageBaselineStore`](../../lib/core/usage_baseline.dart) |
| Backup a restaurar | Selector de documentos del sistema | [`EvidenceService`](../../lib/platform/evidence_service.dart) |
| Resultados de escaneo BLE | `bleScan` | `address` · `name` · `rssi` |

### Salidas

| Salida | Destino | Formato |
|---|---|---|
| Veredicto y hallazgos | Pantalla | UI Material 3 |
| Captura sellada | Sandbox de la app | JSON Lines + `prevHash` / `hash` |
| Export forense | Portapapeles + `rootcause-snapshot-<ts>.json` | JSON con `schemaVersion` |
| Informe forense | `rootcause-informe-<ts>.pdf` + *share sheet* | PDF 1.4 generado en Dart puro |
| Backup | `rootcause-backup-<ts>.json` + *share sheet* | JSON con los archivos del sandbox |
| Notificación local | Barra de notificaciones | Canal `rootcause-alerts` |
| Widget | Pantalla de inicio | `RemoteViews` |
| Registro de errores | `rootcause-crashlog.txt` | Texto plano |

**Ninguna salida abandona el dispositivo por iniciativa de la app.** Cuando
el usuario comparte un informe, quien envía es la aplicación que él elija en
el *share sheet* del sistema.

## 9. Componentes más importantes

| Componente | Responsabilidad | Ubicación |
|---|---|---|
| `RuleEngine` | Convierte un `Snapshot` (+ contexto) en un `Verdict`. Función pura. | [`lib/core/rule_engine.dart`](../../lib/core/rule_engine.dart) |
| `Snapshot` y modelos | Contrato de datos con defaults seguros ante un nativo defectuoso. | [`lib/core/models.dart`](../../lib/core/models.dart) |
| `CaptureService` | Orquesta el ciclo completo de una captura. | [`lib/platform/capture_service.dart`](../../lib/platform/capture_service.dart) |
| `PlatformCollectors` | Puente Dart↔nativo; degrada todo error a valores neutros. | [`lib/platform/collectors.dart`](../../lib/platform/collectors.dart) |
| `AndroidCollectors` | Lee el estado real del dispositivo Android. | [`AndroidCollectors.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/AndroidCollectors.kt) |
| `CollectorLogic` | Decisiones del nativo sin dependencias de Android → testeable en JVM. | [`CollectorLogic.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorLogic.kt) |
| `HistoryStore` | Historial JSON Lines con cadena de integridad SHA-256. | [`lib/core/history_store.dart`](../../lib/core/history_store.dart) |
| `UsageBaselineStore` | Línea base de comportamiento por app. | [`lib/core/usage_baseline.dart`](../../lib/core/usage_baseline.dart) |
| `AppStrings` | 5 idiomas sin framework de localización. | [`lib/ui/strings.dart`](../../lib/ui/strings.dart) |
| `PdfDocument` | Generador PDF mínimo en Dart puro. | [`lib/ui/pdf.dart`](../../lib/ui/pdf.dart) |

## 10. Tecnologías y dependencias

| Capa | Tecnología | Versión |
|---|---|---|
| Framework | Flutter (SDK Dart `^3.12.0`) | CI y análisis: **3.44.6** |
| Núcleo compartido | Dart puro (`dart:io`, `dart:convert`, `dart:typed_data`) | — |
| UI | Material 3 (`flutter/material.dart`) | — |
| Android | Kotlin, JVM target 17 | `minSdk` / `targetSdk` / `compileSdk` los fija el plugin de Flutter |
| iOS | Swift (iOS 13+ según README) | — |
| Build Android | Gradle KTS + Flutter Gradle Plugin, R8 | — |

**Dependencias de producción de pub.dev: ninguna.** El `pubspec.yaml` solo
declara `flutter` (SDK). En `dev_dependencies`: `flutter_test` e
`integration_test` (ambos del SDK) y `flutter_lints ^6.0.0`.

Dependencias nativas de Android (únicas dos):

- `androidx.core:core-ktx:1.15.0` — permisos en tiempo de ejecución y
  `FileProvider`.
- `androidx.work:work-runtime-ktx:2.10.0` — captura periódica en segundo plano.

Más `junit:junit:4.13.2` y `kotlin-test-junit:2.3.20`, solo para los tests
JVM (no entran en el APK).

> Esta escasez de dependencias es una **decisión de diseño explícita**: menos
> superficie de terceros, un contrato nativo propio y auditable, y control
> total sobre qué se lee. Es también la razón de que el repositorio incluya un
> SHA-256 y un generador PDF escritos a mano.

## 11. Límites del sistema

| Límite | Causa |
|---|---|
| iOS no puede listar apps instaladas ni auditar otros procesos | Diseño del SO; se reporta `appsAuditSupported=false` |
| iOS no expone temperatura ni salud de batería | Diseño del SO; `temperatureAvailable=false` y la regla se omite |
| Android no expone CPU/RAM de otras apps desde Android 8 | Diseño del SO; la auditoría trabaja sobre permisos y uso agregado |
| Tiempo en pantalla y datos por app requieren el «acceso de uso» | Permiso especial que **solo el usuario** concede en Ajustes |
| Captura en segundo plano: mínimo 15 minutos | Impuesto por WorkManager |
| Las direcciones BLE rotan (MAC aleatorizada) | Un mismo aparato puede aparecer como varios; la persistencia es indicio |
| Sin permiso `INTERNET` no hay push remoto | Decisión de diseño; las alertas son locales |

Detalle completo en [`docs/LIMITACIONES.md`](../LIMITACIONES.md) y
[`docs/DETECCION_AMENAZAS.md`](../DETECCION_AMENAZAS.md).

## 12. Integraciones externas

**Ninguna en tiempo de ejecución.** El sistema no consume ni expone ningún
servicio de red. Las únicas integraciones son de **desarrollo y distribución**:

| Integración | Para qué | Dónde |
|---|---|---|
| GitHub Actions | CI, release por tag, publicación de la landing | `.github/workflows/` |
| GitHub Releases | Distribución de APK + `SHA256SUMS.txt` | `release-android.yml` |
| GitHub Pages | Landing pública | `deploy-landing.yml` + `landing/` |
| Fastlane *metadata* | Textos de tienda (es / en-US), preparados para F-Droid / IzzyOnDroid | `fastlane/metadata/` |
| *Share sheet* del SO | El usuario elige con qué app comparte un informe | `CollectorsChannel.shareFile` |

## 13. Estado general observado

| Señal | Observación |
|---|---|
| Versión | `0.8.0+10`, coherente entre `pubspec.yaml`, `lib/meta.dart`, README y badges |
| Tests | **139 Dart** ejecutados y en verde; **20 JVM** declarados en CI (no ejecutados aquí) |
| Análisis estático | `flutter analyze` → *No issues found* |
| Formato | `dart format --set-exit-if-changed lib test` → sin cambios |
| Documentación previa | 26 documentos en `docs/`, índice propio, README extenso |
| CI | 4 workflows, *actions* pinneadas a SHA, permisos mínimos, `concurrency` y `timeout` explícitos |
| Comentarios en el código | Densidad alta y de calidad: explican **por qué**, no **qué** |
| Deuda técnica visible | Baja; hallazgos abiertos catalogados en [15](15-risks-and-technical-debt.md) |

---

## El sistema explicado para una persona no técnica

Imagina que tu teléfono es una casa y tú vives dentro. No puedes ver todo lo
que pasa a la vez: si alguien dejó una ventana abierta, si hay una gotera
desde hace semanas, si un desconocido entró y se quedó en una habitación que
nunca usas.

**RootCause es un inspector que recorre la casa y te entrega un informe.**

Cada vez que lo abres (o cada cierto rato, si tú se lo pides), mira cosas
concretas y verificables: cuánta memoria queda libre, cuánto espacio hay en
el disco, si la batería está más caliente de lo normal, qué aplicaciones
tienes instaladas y qué permisos les diste (¿la linterna necesita de verdad
tu micrófono?), y si alguna está usando muchísimos más datos de lo que
acostumbra.

Con eso te muestra **un semáforo**:

- 🟢 **Verde**: no encontró nada que llame la atención.
- 🟡 **Amarillo**: encontró algo que conviene mirar.
- 🔴 **Rojo**: encontró algo serio.

Y —esto es lo importante— **siempre te dice por qué**. No dice «tu teléfono
está en peligro»; dice «te queda el 7 % de la memoria», «esta app pidió
permisos nuevos ayer», «esta app, que siempre gastaba 2 MB al día, hoy gastó
700 MB».

Tres cosas que conviene entender bien:

1. **No es un antivirus.** No borra nada ni bloquea nada. Es como un médico
   que te dice qué tienes: la decisión de qué hacer sigue siendo tuya. Cuando
   hay algo que se puede arreglar, la app te lleva directamente a la pantalla
   del teléfono donde tú puedes hacerlo.

2. **Nada sale de tu teléfono.** Esta app **no tiene permiso para conectarse
   a internet**. No es una promesa escrita en una política de privacidad: es
   una restricción que el propio sistema operativo hace cumplir, y el proyecto
   la verifica automáticamente en cada compilación. No hay cuentas, ni
   registro, ni servidor al que enviar nada.

3. **Cuando dice «indicio» quiere decir indicio.** Si detecta señales de que
   el teléfono fue modificado, lo llama «indicio», no «prueba». Prefiere
   quedarse callada antes que acusar sin datos suficientes: por ejemplo, si
   una aplicación es demasiado nueva para saber cuánto consume «normalmente»,
   no se pronuncia sobre ella.

Si quieres la versión larga y con capturas de pantalla, está en
[`docs/MANUAL_PARA_NOVATOS.md`](../MANUAL_PARA_NOVATOS.md) y
[`docs/MANUAL_USUARIO.md`](../MANUAL_USUARIO.md).

---

**Siguiente:** [02 · Instalación y ejecución](02-installation-and-execution.md)
