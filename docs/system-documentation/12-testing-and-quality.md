# 12 · Pruebas y calidad

> Complementa [`docs/TESTING.md`](../TESTING.md) con la lectura de auditoría:
> qué está cubierto, qué no, y qué falta priorizado.

## 1. Tipos de prueba existentes

| Tipo | Dónde | Cantidad | Ejecutado en CI | Ejecutado en este análisis |
|---|---|---|---|---|
| **Unitarias Dart** (núcleo puro) | `test/` | 137 | ✅ `ci.yml` job `quality` | ✅ |
| **De widget** (Flutter sin canal nativo) | `test/widget_test.dart` | 2 | ✅ ídem | ✅ |
| **Unitarias JVM** (capa nativa Kotlin) | `android/app/src/test/kotlin/` | 20 | ✅ `ci.yml` job `build-android` | ⚠️ No |
| **De integración** (emulador con canal nativo real) | `integration_test/` | 1 | ✅ `integration-android.yml` (nocturno) | ⚠️ No |
| **De compilación** (Android APK release) | — | — | ✅ `ci.yml` | ⚠️ No |
| **De compilación** (iOS sin firma) | — | — | ✅ `ci.yml` job `build-ios` | ⚠️ No |
| **De invariante de producto** (`INTERNET`) | `scripts/check-no-internet.sh` | 1 | ✅ `ci.yml` | ⚠️ No |
| **XCTest iOS** | `ios/RunnerTests/` | **0** (plantilla vacía) | ❌ | ❌ |

**Total declarado y verificado: 139 tests Dart + 20 tests JVM.**

### Resultado de la ejecución en este análisis

```text
$ flutter test
00:10 +137: …
00:12 +139: All tests passed!
```

```text
$ flutter analyze
No issues found! (ran in 311.7s)
```

```text
$ dart format --output=none --set-exit-if-changed lib test
Formatted 54 files (0 changed) in 0.88 seconds.
```

Los tres en verde, sin modificaciones previas al código.

## 2. Cobertura observable por archivo

No hay informe de cobertura publicado en el repositorio (`coverage/` está en
`.gitignore`). La tabla siguiente es una **valoración por inspección**: qué
archivo tiene tests que ejerciten su lógica de decisión.

| Archivo | Tests que lo ejercitan | Valoración |
|---|---|---|
| `core/rule_engine.dart` | `rule_engine_test`, `trend_test`, `patch_test`, `features_v070`, `features_v080` | 🟢 **Muy alta** — las 11 familias tienen caso |
| `core/models.dart` | `models_test`, `volumes_test`, `device_info_test`, `patch_test`, `features_v070` | 🟢 Muy alta |
| `core/usage_baseline.dart` | `usage_baseline_test` (12) | 🟢 Muy alta |
| `core/baseline_store.dart` | `baseline_store_test` (7), `features_v070`, `features_v080` | 🟢 Muy alta |
| `core/history_store.dart` | `history_store_test` (8) | 🟢 Alta |
| `core/config_store.dart` | `config_store_test` (6), `features_v070` | 🟢 Alta |
| `core/sha256.dart` | `sha256_test` (4, vectores FIPS) | 🟢 Alta |
| `core/snapshot_json.dart` | `snapshot_json_test` (4), `volumes_test` | 🟢 Alta |
| `core/nearby.dart` | `nearby_test` (5) | 🟢 Alta |
| `ui/pdf.dart` | `pdf_test` (5), `features_v070` | 🟢 Alta |
| `ui/strings*.dart` | `strings_test` (7), `features_v080` | 🟡 Media — se prueba el **mecanismo** y algunos ids, no las ~2 000 cadenas |
| `platform/capture_service.dart` | `capture_service_test` (7) | 🟢 Alta |
| `android/…/CollectorLogic.kt` | `CollectorLogicTest` (20) | 🟢 Alta |
| `main.dart` | `widget_test` (2), `app_test` (1) | 🟡 Media — arranque y cambio de idioma |
| `core/nearby_store.dart` | — | 🔴 **Sin tests** |
| `core/crash_log.dart` | — | 🔴 **Sin tests** |
| `platform/evidence_service.dart` | `evidence_service_test` (9) | 🟢 Alta |
| `platform/collectors.dart` | Indirecto vía `widget_test` | 🔴 Sin tests directos |
| `ui/report.dart` | Indirecto vía `features_v070` (gráfico) | 🟡 Media |
| `ui/screens/*.dart` (10 archivos) | Solo `summary`, `settings` y `flagged` vía `app_test` | 🔴 **Cobertura muy baja** |
| `ui/widgets.dart` | Indirecto | 🔴 Sin tests directos (los formateadores son puros y triviales de probar) |
| `android/…/AndroidCollectors.kt` | Solo la parte delegada a `CollectorLogic` | 🟡 Media |
| `android/…/CollectorsChannel.kt` | — | 🔴 Sin tests |
| `android/…/BackgroundCaptureWorker.kt` | — | 🔴 Sin tests |
| `android/…/RootCauseWidgetProvider.kt` | — | 🔴 Sin tests |
| `ios/Runner/AppDelegate.swift` | — | 🔴 **Sin tests de ningún tipo** |

**Patrón claro:** la cobertura es proporcional al valor de decisión. Todo lo
que **decide** algo (reglas, puntajes, líneas base, integridad) está muy bien
cubierto; lo que solo **transporta o pinta** lo está poco.

## 3. Cómo ejecutar las pruebas

```bash
flutter test
```

```bash
flutter test test/rule_engine_test.dart
```

```bash
flutter test --coverage
```

```bash
cd android && ./gradlew :app:testDebugUnitTest --console=plain
```

```bash
flutter test integration_test
```

```bash
./scripts/ci-local.sh
```

> Los tests JVM deben ejecutarse **después** de un `flutter build`: tanto
> `android/gradlew` como `android/local.properties` están en `.gitignore` y
> es el propio build de Flutter quien los materializa. El comentario en
> `ci.yml` lo declara como *«verificado, no supuesto»*.

## 4. Datos y *fixtures*

No hay archivos de *fixtures*. Los escenarios se construyen en código con
dos constructores de [`test/helpers.dart`](../../test/helpers.dart):

| Helper | Qué produce | Defaults |
|---|---|---|
| `buildSnapshot({...})` | `Snapshot` completo | `timestampMillis` fijo (`1700000000000`), 8 GB RAM con 4 GB libres, 128 GB disco con 64 GB libres, batería 80 % a 30 °C, WiFi, sin apps, Android 14 (API 34) con parche `2026-06-01` |
| `buildAppRisk({...})` | `AppRisk` vía `fromMap` | Paquete `com.example.app`, sin permisos, sin flags, no *sideload*, métricas de uso en `-1` |

Los *stores* que tocan disco usan directorios temporales reales
(`Directory.systemTemp`), no *mocks*: se prueba el comportamiento real de
`dart:io`, incluida la corrupción de archivos.

**Detalle de diseño relevante:** `buildSnapshot` usa un `timestampMillis`
**fijo**, y las reglas temporales (`_patchAge`, `_trend`) toman el «ahora» de
ese campo y no de `DateTime.now()`. Por eso los tests son deterministas y no
caducan.

## 5. Puertas de calidad en CI

```mermaid
flowchart LR
    PR(["push / PR a main"]) --> Q1["pub get"]
    Q1 --> Q2["dart format<br/>--set-exit-if-changed"] --> Q3["flutter analyze"] --> Q4["flutter test<br/>139 tests"]
    PR --> A1["build apk --release"] --> A2["gradlew<br/>testDebugUnitTest · 20"] --> A3["check-no-internet.sh"] --> A4["upload-artifact"]
    PR --> I1["build ios --no-codesign"]
    TAG(["tag v*"]) --> R1["tag == pubspec"] --> R2["flutter test"] --> R3["firma"] --> R4["2 builds"] --> R5["SHA256SUMS<br/>+ gh release"]
    CRON(["cron 04:17 UTC"]) --> N1["SDK + KVM + AVD"] --> N2["emulador"] --> N3["test integration_test"]
```

- Fila 1 — job `quality` (ubuntu, 30 min) · Fila 2 — job `build-android`
  (ubuntu, 40 min) · Fila 3 — job `build-ios` (macos, 45 min).
- Fila 4 — `release-android.yml` (45 min) · Fila 5 —
  `integration-android.yml` (60 min).

Los tres jobs de `ci.yml` corren **en paralelo**; los pasos dentro de cada
uno, en secuencia, abortando al primer fallo.

## 6. Herramientas de análisis estático, lint y formato

| Herramienta | Alcance | Configuración | En CI |
|---|---|---|---|
| `flutter analyze` | Todo el Dart | `analysis_options.yaml` → `flutter_lints ^6.0.0` | ✅ Puerta |
| `dart format` | `lib/` y `test/` | Formato canónico de Dart | ✅ Puerta |
| Lint de Kotlin | — | **Ninguna** (`detekt`/`ktlint` ausentes) | ❌ |
| Lint de Swift | — | **Ninguna** (`SwiftLint` ausente) | ❌ |
| `markdownlint-cli2` | Markdown | `.markdownlint-cli2.jsonc` presente | ❌ No integrado |
| Android Lint | Android | Se ejecuta dentro del build de Gradle | ✅ Implícito |
| Análisis de dependencias | — | **Ninguna** | ❌ |
| Cobertura | `--coverage` disponible | Sin umbral ni publicación | ❌ |

**Observación:** `analysis_options.yaml` no activa ninguna regla adicional
sobre el conjunto de `flutter_lints`; la sección `rules:` contiene solo
ejemplos comentados. El resultado limpio de `flutter analyze` se obtiene con
el conjunto por defecto.

## 7. Criterios de aceptación

Explícitos en la configuración:

| Criterio | Dónde se aplica | Bloqueante |
|---|---|---|
| Formato Dart canónico en `lib/` y `test/` | `ci.yml` | ✅ |
| Cero *issues* en `flutter analyze` | `ci.yml` | ✅ |
| 100 % de los tests Dart en verde | `ci.yml` y `release-android.yml` | ✅ |
| 100 % de los tests JVM en verde | `ci.yml` | ✅ |
| El APK release compila | `ci.yml` | ✅ |
| El release **no** declara `INTERNET` | `ci.yml` | ✅ |
| iOS compila sin firma | `ci.yml` | ✅ |
| El tag coincide con `pubspec.yaml` | `release-android.yml` | ✅ |
| Umbral de cobertura | — | ❌ No existe |
| El test de integración pasa | `integration-android.yml` | ❌ No bloquea PRs (por diseño) |

La decisión de sacar el test de emulador del camino crítico está justificada
en el propio workflow: arrancar un emulador tarda 10–15 minutos y depende de
KVM; meterlo en cada PR haría el CI lento y expuesto a fallos de
infraestructura ajenos al código.

## 8. Casos límite relevantes ya cubiertos

Selección de los tests que capturan las decisiones difíciles del producto:

| Caso límite | Test |
|---|---|
| El nativo devuelve un mapa vacío | *«mapa vacío del nativo → snapshot neutro sin crash»* |
| El nativo devuelve tipos inesperados | *«tipos inesperados degradan a defaults, no a crash»* |
| La primera captura no acusa a nadie | *«la primera captura inicializa el baseline EN SILENCIO»* |
| Reinstalar cuenta como evento nuevo | *«desinstalar y reinstalar vuelve a contar como evento»* |
| Baseline de v0.3/v0.4 sin versión | *«baseline v0.3/v0.4 (solo firstSeen) migra sin acusar»* |
| Baseline previo a v0.8.0 sin marca | *«un baseline previo a v0.8.0 (sin marca) no rompe»* |
| Baseline corrupto | *«baseline corrupto se reconstruye sin acusar a nadie»* |
| Config corrupto | *«config corrupto degrada a defaults sin crash»* |
| Migración del idioma de v0.1.x | *«migra el archivo de idioma heredado de v0.1.x»* |
| Migración del booleano `spanish` | *«migra el booleano `spanish` de configs anteriores»* |
| Editar evidencia rompe la cadena | *«editar una captura a mano ROMPE la cadena (evidencia)»* |
| La retención no rompe la cadena | *«la cadena sigue válida tras el recorte de retención»* |
| Capturas legado sin sello | *«capturas legado (sin sello) no rompen la verificación»* |
| Línea del historial corrupta | *«una línea corrupta se ignora sin perder el resto»* |
| Recuperación intermedia en la tendencia | *«una recuperación intermedia rompe la tendencia»* |
| Capturas fuera de la ventana de 6 h | *«capturas fuera de la ventana de 6 h no cuentan»* |
| Sin muestras independientes | *«sin muestras independientes no acusa a nadie»* |
| Múltiplo bajo el suelo | *«un múltiplo alto por debajo del suelo es ruido, no señal»* |
| Línea base cero | *«línea base cero: pasar de nada a mucho ES la anomalía»* |
| La mediana ignora un día raro | *«la mediana ignora un único día raro»* |
| Sin acceso de uso no se inventa un cero | *«sin acceso de uso (-1) no se inventa un cero»* |
| iOS: reglas de app no corren | *«en iOS (sin auditoría de apps) la regla no corre»* |
| Desinstalar borra el historial de uso | *«desinstalar una app borra su historial de uso»* |
| Crítico sostenido no repite alerta | *«crítico sostenido NO repite la alerta (solo transición)»* |
| Parche iOS no parseable | *«fecha no parseable (iOS reporta versión, no fecha) → omitida»* |
| BLE: 3 escaneos en 2 min no son persistencia | *«3 escaneos en 2 minutos NO son persistencia»* |
| BLE malformado | *«resultados malformados del nativo se ignoran sin crash»* |
| Nombre BLE que se pierde | *«el nombre conocido no se pierde si un escaneo llega sin nombre»* |
| PDF: `xref` correcta | *«la tabla xref apunta correctamente a cada objeto»* |
| PDF: glifos fuera de WinAnsi | *«sustituye glifos fuera de WinAnsi y preserva acentos»* |
| PDF: escapes | *«escapa paréntesis y barra invertida en los literales de texto»* |
| Etiquetas con caracteres especiales | *«caracteres especiales en etiquetas no rompen el JSON»* |
| Arranque sin canal nativo | *«la app arranca y degrada con elegancia sin canal nativo»* |
| Kotlin: formato de fabricante | *«tolera el formato que escriben las capas de fabricante»* |
| Kotlin: verde en mayúsculas | *«verified boot verde en mayusculas sigue siendo verde»* |
| Kotlin: sin propiedades no hay fantasmas | *«propiedades ausentes no generan indicadores fantasma»* |
| Kotlin: directorio inexistente | *«un directorio inexistente mide cero, no lanza»* |

Esta lista es, en sí misma, la mejor documentación de las reglas de negocio
del sistema: **cada honestidad declarada tiene un test que la sostiene**.

## 9. Módulos sin pruebas

| Módulo | Riesgo de no probarlo | Por qué importa |
|---|---|---|
| `ios/Runner/AppDelegate.swift` (242 líneas) | **Alto** | Es toda la implementación iOS. Solo se valida que compile |
| ~~`platform/evidence_service.dart`~~ | — | ✅ **Cubierto**: 9 pruebas añadidas al corregir R-01, que es justo el fallo que la ausencia de pruebas había dejado pasar |
| `core/nearby_store.dart` | Medio | Persiste datos con implicación de privacidad |
| `core/crash_log.dart` | Bajo | Rotación de entradas |
| `CollectorsChannel.kt` | Medio | Despacho del canal, intents, caché, BLE |
| `BackgroundCaptureWorker.kt` | Medio | Latch, *timeout*, ciclo de vida del engine |
| `RootCauseWidgetProvider.kt` | Medio | **Duplica** la resolución de idioma de la UI Flutter; nada garantiza que sigan sincronizadas |
| `ui/screens/*` (7 de 10) | Bajo-medio | Presentación; los fallos son visibles al usar la app |
| `ui/widgets.dart` (formateadores) | Bajo | Son funciones puras: probarlas costaría minutos |

## 10. Propuesta priorizada de pruebas faltantes

Ordenada por (impacto × facilidad). Las tachadas ya están hechas: se
añadieron al corregir R-01 y R-02.

### Prioridad 1 — alto impacto, bajo coste

| # | Prueba | Módulo | Justificación |
|---|---|---|---|
| ~~T-1~~ | `wipeEvidence` elimina **todos** los archivos de evidencia, incluida la línea base de uso | `evidence_service.dart` | ✅ **Hecha.** Es la que detectó R-01 |
| ~~T-2~~ | `writeBackup` + `restoreBackup` hacen *round-trip* de **todos** los archivos | Ídem | ✅ **Hecha**, más una de compatibilidad con backups antiguos |
| ~~T-3~~ | `restoreBackup` rechaza JSON inválido, JSON sin `rootcauseBackup` y contenido no-mapa **sin escribir nada** | Ídem | ✅ **Hecha** (5 entradas inválidas, y comprueba que no se escribió nada) |
| ~~T-4~~ | `wipeEvidence` **conserva** `rootcause-config.json` | Ídem | ✅ **Hecha** |
| T-5 | `formatBytes` / `formatUptime` / `formatTimestamp` en sus fronteras (0, 1023, 1024, negativos) | `ui/widgets.dart` | Funciones puras; coste de minutos |
| T-6 | `NearbyStore`: `dayKey`, deduplicación de días, retención a 300, archivo corrupto | `nearby_store.dart` | Datos con implicación de privacidad |
| T-7 | `CrashLog`: rotación exacta a 20 entradas y lectura de archivo vacío | `crash_log.dart` | Sencillo y sin cubrir |

### Prioridad 2 — protegen invariantes frágiles

| # | Prueba | Módulo | Justificación |
|---|---|---|---|
| T-8 | El **orden de claves** de `SnapshotJson.toMap` es estable (comparar contra una cadena esperada) | `snapshot_json.dart` | Un reordenamiento invalidaría en silencio la verificación de todo el historial (R-03) |
| T-9 | Todo `Finding.id` producido por `RuleEngine` tiene título, detalle y recomendación en **los 5 idiomas** | `strings/findings.dart` | Existe para los dos ids de v0.8.0; generalizarlo a los 12 evitaría fallbacks al añadir reglas |
| T-10 | `AppConfig` rechaza o corrige `critical > warning` | `config_store.dart` | R-07 |
| T-11 | `_visibleTabs` devuelve 3 / 9 / 10 pestañas y ningún id desconocido | `main.dart` | Protege el contrato de los modos de visualización |
| T-12 | Test de Kotlin para `widgetLang` equivalente a `resolveLanguage` | `RootCauseWidgetProvider.kt` | Fija la duplicación consciente (R-06) |

### Prioridad 3 — cierran huecos de plataforma

| # | Prueba | Módulo | Justificación |
|---|---|---|---|
| T-13 | XCTest de `IosCollectors`: `vendorSkin` ausente, jailbreak sin indicadores, `vpnActive` sin VPN | `AppDelegate.swift` | La capa iOS no tiene ninguna prueba |
| T-14 | Test instrumentado de `CollectorsChannel`: cada método responde el tipo esperado | `CollectorsChannel.kt` | Es el contrato del canal |
| T-15 | Ampliar `integration_test`: capturar, exportar, verificar la cadena y navegar las pestañas | `integration_test/` | Hoy es un solo caso de arranque |
| T-16 | Tests de widget por pantalla (Apps, Historial, Configuración) con *golden* o aserciones de texto | `ui/screens/` | Cobertura de presentación |

### Prioridad 4 — calidad de proceso

| # | Acción | Justificación |
|---|---|---|
| T-17 | Publicar cobertura (`--coverage`) como artefacto de CI | Hoy no hay medición objetiva |
| T-18 | Añadir `ktlint` o `detekt` al job `build-android` | No hay lint de Kotlin |
| T-19 | Integrar `markdownlint-cli2` en CI | La configuración ya existe y no se usa |
| T-20 | Activar Dependabot o un escaneo OSV | No hay vigilancia de vulnerabilidades |

## 11. Valoración global

| Dimensión | Valoración | Comentario |
|---|---|---|
| Cobertura del núcleo de decisión | 🟢 **Excelente** | Cada regla y cada honestidad declarada tiene su test |
| Calidad de los tests | 🟢 **Alta** | Nombres que describen la **regla de negocio**, no la implementación; casos límite reales; sin *mocks* innecesarios |
| Determinismo | 🟢 Alto | Tiempo inyectado, no `DateTime.now()` |
| Cobertura de la capa nativa Android | 🟡 Media | La lógica de decisión sí; el despacho y el ciclo de vida no |
| Cobertura de la capa nativa iOS | 🔴 **Nula** | Solo compilación |
| Cobertura de presentación | 🔴 Baja | Aceptable dado el tipo de producto |
| Cobertura de servicios de evidencia | 🟢 Alta | Era el hueco más costoso —ahí apareció R-01— y se cerró con 9 pruebas |
| Puertas de CI | 🟢 Excelentes | Formato, análisis, tests, build, invariante de producto |
| Medición de cobertura | 🔴 Ausente | Sin umbral ni publicación |

**Conclusión.** La estrategia de pruebas es deliberada y de calidad
inusualmente alta para un proyecto de este tamaño: prueba lo que decide y
documenta con los nombres de sus tests las reglas del producto. El hueco
significativo no estaba en el motor, sino en los **servicios que manipulan
la evidencia del usuario** y en la **capa iOS completa**.

El primero ya está cerrado: `EvidenceService` pasa de cero pruebas a nueve,
y fueron esas pruebas las que fijaron el defecto que su ausencia había
dejado pasar. La capa iOS sigue sin ninguna.

---

**Anterior:** [11 · Seguridad](11-security.md) ·
**Siguiente:** [13 · Despliegue y operación](13-deployment-and-operations.md)
