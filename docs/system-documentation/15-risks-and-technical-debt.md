# 15 · Riesgos y deuda técnica

> **Documento informativo.** El análisis se limitó a documentar; cada entrada
> lleva evidencia localizable y una recomendación.
>
> **Excepción declarada:** terminado el análisis se pidió corregir lo
> pendiente. Los tres hallazgos marcados **✅ CORREGIDO** —R-01, R-02 y
> R-12— se arreglaron con sus pruebas en el mismo commit que publica esta
> documentación. Los otros 20 siguen abiertos y **sin tocar**.

## 1. Cómo leer este documento

| Campo | Significado |
|---|---|
| **Severidad** | Crítica · Alta · Media · Baja — impacto si el riesgo se materializa |
| **Probabilidad** | Alta · Media · Baja — con qué facilidad ocurre |
| **Prioridad** | P1 (atender pronto) · P2 (planificar) · P3 (oportunista) |
| **Evidencia** | Archivo y símbolo donde se comprueba |
| **Estado** | ✅ Confirmado (verificado en el código) · ⚠️ Potencial (razonado, no reproducido) · ✅ **CORREGIDO** (arreglado y cubierto con pruebas) |

**Resumen:** 23 hallazgos — 1 de severidad alta, 7 medias y 15 bajas — más 5
puntos que requieren validación humana. **3 corregidos** (R-01, R-02, R-12) y
20 abiertos. No se encontró ninguna vulnerabilidad explotable ni ningún
defecto que impida el funcionamiento del producto.

---

## 2. Problemas confirmados

### R-01 · La evidencia de uso sobrevive a «Borrar evidencia» y falta en el backup

| | |
|---|---|
| **Severidad** | **Alta** |
| **Probabilidad** | Alta (ocurría siempre) |
| **Prioridad** | **P1** |
| **Estado** | ✅ **CORREGIDO** |
| **Ubicación** | [`lib/platform/evidence_service.dart`](../../lib/platform/evidence_service.dart) |

**Evidencia.** El mapa `_files` de `EvidenceService` contenía cinco entradas
(`config`, `history`, `baseline`, `nearby`, `crashlog`). La lista `evidence`
de `wipeEvidence` contenía cuatro archivos, y el barrido por prefijos cubría
`rootcause-snapshot-`, `rootcause-backup-` y `rootcause-informe-`.
`rootcause-usage-baseline.json` **no aparecía en ninguna de las tres**.

**Impacto (antes de la corrección).**

1. **Derecho de supresión incompleto.** «Borrar evidencia» deja en el
   dispositivo el historial de consumo de datos y tiempo de pantalla de cada
   app —de los datos más sensibles que maneja el sistema— pese a que el
   usuario pidió borrarlo.
2. **Portabilidad incompleta.** Restaurar un backup en otro teléfono deja la
   línea base de comportamiento vacía; `app-usage-anomaly` calla hasta
   reunir 3 muestras independientes (≥ 24 h).
3. **Inconsistencia interna.** Tras un borrado, el baseline de apps arranca
   de cero mientras la línea base de uso conserva paquetes ya olvidados.

**Corrección aplicada.** El origen del fallo era la **duplicación**: dos
listas de archivos que había que mantener sincronizadas a mano. Se sustituyen
por una sola, `_evidenceFiles`, que alimenta tanto el backup como el borrado;
la configuración queda aparte en `_configFile` porque es lo único que el
backup incluye y el borrado conserva. Añadir un archivo de evidencia ahora lo
incorpora a las dos operaciones a la vez.

El cambio es **aditivo para el formato**: un backup exportado antes de la
corrección no tiene la clave `usage`, y al restaurarlo esa clave simplemente
no se aplica. `backupFormatVersion` sigue en `1`.

Cubierto por 9 pruebas nuevas en
[`test/evidence_service_test.dart`](../../test/evidence_service_test.dart),
incluida la de compatibilidad con backups antiguos. El archivo era el único
módulo con lógica de negocio y cero pruebas: ahí estaba el fallo.

---

### R-02 · Cambiar cualquier ajuste borra cuatro familias de hallazgo de la pantalla

| | |
|---|---|
| **Severidad** | Media |
| **Probabilidad** | Alta |
| **Prioridad** | **P1** |
| **Estado** | ✅ **CORREGIDO** |
| **Ubicación** | [`lib/main.dart`](../../lib/main.dart) — `_updateConfig` |

**Evidencia.** Tras persistir la configuración, `_updateConfig` reevaluaba la
captura actual así:

```dart
_verdict = RuleEngine(thresholds: next.thresholds)
    .evaluate(snapshot, history: prior);
```

Se omiten los cuatro parámetros de contexto: `newApps`, `permGains`,
`usageAnomalies` y `recentInstalls`.

**Impacto (antes de la corrección).** Cualquier cambio de ajuste —incluido
**cambiar el idioma**, que pasa por el mismo método— hacía desaparecer de la
pantalla los hallazgos
`new-apps`, `perm-escalation`, `app-usage-anomaly` y `load-rising-suspect`,
además de bajar el puntaje. Reaparecen en la siguiente captura completa,
salvo `new-apps`, que es transitorio por diseño: **si el baseline ya la
absorbió, esa app nueva no vuelve a reportarse nunca**.

Es especialmente contraintuitivo en el caso que más importa: el usuario ve
una alerta de app espía, va a Configuración a activar algo, y al volver la
alerta ya no está.

**Corrección aplicada.** `CaptureOutcome` pasa a transportar **todo** el
contexto de su captura —se le añaden `usageAnomalies` y `recentInstalls`, que
antes se perdían al salir de `CaptureService`— y expone
`reevaluate(thresholds, history:)`, que reevalúa con umbrales nuevos sin
volver a colectar y **sin perder el contexto**. `main.dart` guarda la última
captura en `_outcome` y `_updateConfig` llama a ese método.

La reevaluación deja de ser una llamada suelta al motor que había que
recordar alimentar, y pasa a ser una operación de la propia captura: el
contexto viaja con ella y no se puede olvidar. Cubierto por 3 pruebas nuevas
en [`test/capture_service_test.dart`](../../test/capture_service_test.dart),
una de las cuales comprueba que el umbral nuevo **sí** se aplica — que la
corrección no vaciara de sentido la reevaluación.

---

### R-03 · El sello del historial depende del orden de claves de `toMap`

| | |
|---|---|
| **Severidad** | Media |
| **Probabilidad** | Baja (solo al modificar el código) |
| **Prioridad** | P2 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`lib/core/history_store.dart`](../../lib/core/history_store.dart), [`lib/core/snapshot_json.dart`](../../lib/core/snapshot_json.dart) |

**Evidencia.** `_sealHash` calcula `sha256Hex(jsonEncode(mapaSinHash))`. El
orden de claves de `jsonEncode` en Dart es el de inserción, y el propio
comentario reconoce que la estabilidad se apoya en que *«el mapa se
construye siempre por el mismo código»*.

**Impacto.** Reordenar, renombrar o añadir un campo en medio de
`SnapshotJson.toMap` invalida el hash de **todas** las capturas ya escritas.
`verifyChain` las declararía alteradas y el informe forense imprimiría
«cadena alterada» a usuarios que no tocaron nada — el peor falso positivo
posible en un producto cuya premisa es la evidencia verificable.

**Recomendación.** Fijar el orden con un test que compare el JSON contra una
cadena esperada (T-8), o sellar sobre una serialización canónica con claves
ordenadas alfabéticamente, migrando la verificación para aceptar ambos
formatos.

---

### R-04 · La capa nativa iOS no tiene ninguna prueba

| | |
|---|---|
| **Severidad** | Media |
| **Probabilidad** | Media |
| **Prioridad** | P2 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`ios/Runner/AppDelegate.swift`](../../ios/Runner/AppDelegate.swift) (242 líneas), `ios/RunnerTests/RunnerTests.swift` |

**Evidencia.** `RunnerTests.swift` es la plantilla de Xcode sin casos
propios. El test de integración solo corre en emulador **Android**. La única
validación de iOS es que compile (`flutter build ios --no-codesign`).

**Impacto.** `jailbreakIndicators`, `vpnActive`, `deviceModelIdentifier`,
`cacheSize` y el despacho del canal podrían devolver resultados incorrectos
sin que nada lo detecte. Atenuante importante: **la distribución iOS está en
pausa**, así que hoy no hay usuarios expuestos.

**Recomendación.** Antes de reactivar la distribución iOS, extraer la lógica
pura a funciones inyectables (como se hizo con `CollectorLogic` en Kotlin) y
cubrirla con XCTest.

---

### R-05 · Un colector que falla es indistinguible de un valor legítimo en cero

| | |
|---|---|
| **Severidad** | Media |
| **Probabilidad** | Media |
| **Prioridad** | P2 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | `AndroidCollectors.safe { }`, `Snapshot.fromCollectorMap` |

**Evidencia.** `safe { }` captura `Throwable` y devuelve `null` **sin
registrar nada**; el Dart lo convierte en valores neutros. No hay bandera de
«esta sección falló» en el modelo, ni entrada en el `CrashLog`.

**Impacto.** En un fabricante concreto, la sección de batería podría fallar
sistemáticamente y la app mostraría 0 % a 0 °C con normalidad. Peor: con
`totalBytes = 0`, `availableRatio` devuelve `0.0` y se emitiría un
`mem-pressure` **crítico** permanente sin causa real.

La degradación silenciosa es una decisión correcta para no tumbar la app; lo
que falta es **dejar rastro**.

**Recomendación.** Registrar en `CrashLog` cada sección que degrada (con el
nombre de la sección y la excepción) y añadir al contrato un campo por
sección tipo `collected: false` que la UI pueda mostrar como «no disponible»
en vez de como cero.

---

### R-06 · El widget duplica la resolución de idioma y sus textos

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Alta |
| **Prioridad** | P2 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`RootCauseWidgetProvider.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/RootCauseWidgetProvider.kt) — `widgetLang`, `noSnapshots`, `scoreLabel` |

**Evidencia.** El widget reimplementa en Kotlin la cascada de
`resolveLanguage` (incluida la migración del booleano `spanish`) y duplica
cuatro cadenas en cinco idiomas.

**Impacto.** Añadir un sexto idioma a `AppLang` no lo añade al widget, y
nada lo detecta: no hay test que compare ambas implementaciones. Es una
duplicación **consciente y anotada** —el widget no puede llamar a
`AppStrings`—, pero sigue siendo deuda.

**Recomendación.** Un test JVM que verifique la equivalencia de `widgetLang`
con la tabla de `resolveLanguage` (T-12), y un comentario cruzado en
`strings.dart` recordando el segundo sitio a tocar.

---

### R-07 · Los umbrales no se revalidan al cargar la configuración

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Baja |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`lib/core/config_store.dart`](../../lib/core/config_store.dart) — `AppConfig.fromMap` |

**Evidencia.** `fromMap` valida `viewMode` contra un conjunto cerrado, pero
los seis umbrales solo comprueban que sean numéricos. La coherencia
(`critical < warning`) la impone únicamente `SettingsScreen._stepper`.

**Impacto.** Un `rootcause-config.json` editado a mano o restaurado desde un
backup manipulado puede tener `memoryCriticalPct > memoryWarningPct`. La
rama crítica se evalúa primero y gana, así que la advertencia **nunca** se
emite. La semántica queda invertida sin ningún aviso.

**Recomendación.** Normalizar en `fromMap` (intercambiar o recortar al
rango) y añadir el test T-10.

---

### R-08 · `HistoryStore` lee el archivo completo en cada operación

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Media |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`lib/core/history_store.dart`](../../lib/core/history_store.dart) — `_readLines` |

**Evidencia.** `append` lee todas las líneas para obtener `prevHash`;
`_trim` vuelve a leerlas; `recent` las lee otra vez; `verifyChain` también.
Una sola captura puede recorrer el archivo tres veces.

**Impacto.** Con 500 capturas y decenas de apps por captura, el archivo puede
alcanzar varios MB. Con auto-captura de 1 minuto eso son varias lecturas
completas por minuto, en el hilo de Dart. `verifyChain` además calcula un
SHA-256 por línea.

**Recomendación.** Leer solo la última línea para `prevHash`; reutilizar la
lectura entre `append` y `_trim`; considerar verificación incremental.

---

### R-09 · `_trim` reescribe el historial sin atomicidad

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Baja |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | `HistoryStore._trim` |

**Evidencia.** `file.writeAsString('${kept.join('\n')}\n', flush: true)`
sustituye el archivo completo. No se usa el patrón «escribir a temporal y
renombrar».

**Impacto.** Una interrupción del proceso durante ese reemplazo (el sistema
mata la app, batería agotada) puede dejar el historial truncado o vacío. Es
la única ventana real de pérdida de evidencia.

**Recomendación.** Escribir a `<archivo>.tmp` y renombrar; el renombrado sí
es atómico en los sistemas de archivos de Android e iOS.

---

### R-10 · `configureBackgroundCapture` siempre responde `true` en Android

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Baja |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`CollectorsChannel.kt`](../../android/app/src/main/kotlin/com/rootcause/mobileinspector/CollectorsChannel.kt) |

**Evidencia.**

```kotlin
"configureBackgroundCapture" -> {
    BackgroundCapture.configure(context, enabled = …, chargingOnly = …)
    result.success(true)
}
```

El resultado se devuelve sin comprobar que la programación tuviera éxito.

**Impacto.** La rama de `_updateConfig` que **revierte el ajuste y avisa al
usuario** («la plataforma no lo soporta») solo puede activarse en iOS o en
tests. Si WorkManager fallara en Android, el interruptor quedaría encendido
sin que nada se ejecutara.

**Recomendación.** Envolver `configure` en `try/catch` y devolver el
resultado real.

---

### R-11 · Un ícono por app viaja por el canal en cada captura

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Alta |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | `AndroidCollectors.iconBase64` |

**Evidencia.** Por cada app de usuario se carga el drawable, se rasteriza a
un bitmap 48×48, se comprime a PNG y se codifica en Base64 — en **cada**
captura, también en las de segundo plano.

**Impacto.** Con 100 apps son 100 rasterizaciones y unos cientos de KB
cruzando el `MethodChannel` cada vez. El ícono no se persiste (se omite del
export), así que el trabajo se repite íntegro. Contradice parcialmente el
principio declarado de que «el sensor no debe consumir lo que dice vigilar».

**Recomendación.** Cachear el Base64 por `packageName` + `versionName` en el
lado nativo, u omitir los íconos en las capturas de segundo plano, donde no
hay UI que los muestre.

---

### R-12 · `SECURITY.md` declara soporte para una versión que ya no existe

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Alta |
| **Prioridad** | P2 |
| **Estado** | ✅ **CORREGIDO** |
| **Ubicación** | [`SECURITY.md`](../../SECURITY.md) |

**Evidencia.** La tabla decía «0.1.x ✅ Correcciones de seguridad · < 0.1 ❌».
La versión actual es **0.8.0**.

**Impacto.** Un investigador de seguridad puede concluir que la versión que
está usando no tiene soporte. Es puramente documental, pero está en el
documento que más credibilidad necesita.

**Corrección aplicada.** La tabla pasa a `0.8.x ✅ / < 0.8 ❌`, y se añade
una nota que declara la política —se da soporte a la última serie menor
publicada— con enlace al checklist de release, para que la actualización deje
de depender de que alguien se acuerde.

---

### R-13 · El README describe «Señaladas» de forma más amplia que el código

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Media |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`lib/ui/screens/apps.dart`](../../lib/ui/screens/apps.dart) — `FlaggedAppsScreen`, y `README.md` |

**Evidencia.** El README dice que la pestaña muestra las apps «con superficie
riesgosa, capacidad de espionaje activa **o instaladas fuera de la tienda**».
El filtro real es `apps.where((a) => a.severity != Severity.normal)`, es
decir `riskScore >= 8`.

**Impacto.** Una app *sideload* sin permisos peligrosos suma 2 puntos y
**no** aparece en «Señaladas», pese a lo que anuncia el README. Las
capacidades activas sí quedan cubiertas (suman 3–4 puntos, pero solo cruzan
el umbral si hay más señales).

**Recomendación.** Decidir cuál es la intención y alinear ambos: o el filtro
incorpora `|| a.sideloaded || a.activeCapabilities.isNotEmpty`, o el README
se ajusta al comportamiento real.

---

### R-14 · La versión vive en tres sitios y solo uno se verifica

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Media |
| **Prioridad** | P2 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | `pubspec.yaml`, [`lib/meta.dart`](../../lib/meta.dart), `README.md`, `release-android.yml` |

**Evidencia.** El workflow compara el tag únicamente con `pubspec.yaml`.
`Meta.version` es una constante independiente, y el README repite la versión
en el banner ASCII y en un badge.

**Impacto.** Un olvido en `lib/meta.dart` deja la pestaña Acerca y el
**informe forense en PDF** mostrando una versión equivocada — precisamente
en el documento pensado para servir de evidencia.

**Recomendación.** Verificar también `lib/meta.dart` en el paso de coherencia
del workflow. El repositorio ya dispone de una skill (`version-bump`) pensada
para este control.

---

### R-15 · `_TrendPainter.shouldRepaint` ignora la serie de temperatura

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | Baja |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |
| **Ubicación** | [`lib/ui/screens/history.dart`](../../lib/ui/screens/history.dart) |

**Evidencia.**

```dart
bool shouldRepaint(_TrendPainter old) =>
    old.memSeries != memSeries || old.storageSeries != storageSeries;
```

`tempSeries` no se compara.

**Impacto.** Mínimo en la práctica: las tres series se reconstruyen juntas y
las listas se comparan por identidad, así que cualquier captura nueva ya
fuerza el repintado. Es corrección, no defecto observable.

---

### R-16 · Código legado sin uso

| | |
|---|---|
| **Severidad** | Baja |
| **Probabilidad** | — |
| **Prioridad** | P3 |
| **Estado** | ✅ Confirmado |

| Elemento | Ubicación | Situación |
|---|---|---|
| `AppStrings.spanish` | `lib/ui/strings.dart:60` | Getter de compatibilidad **sin ningún llamador** en `lib/`. Su comentario dice «algún sitio aún razona en ¿es español?», pero ese sitio ya no existe |
| `ios/RunnerTests/RunnerTests.swift` | `ios/RunnerTests/` | Plantilla de Xcode sin casos propios |
| `rootcause-language` | Sandbox | Archivo legado de v0.1.x; se lee y se borra al guardar, pero **no** lo elimina `wipeEvidence` |

**Recomendación.** Eliminar el getter `spanish` (o dejar constancia de por
qué se conserva) y decidir si `RunnerTests` se puebla o se retira.

---

## 3. Riesgos potenciales (no reproducidos)

### R-17 · Sin bloqueo de aplicación

| | |
|---|---|
| **Severidad** | Media · **Probabilidad** Media · **Prioridad** P2 · ⚠️ Potencial |

Quien desbloquee el teléfono ve todo el historial acumulado: apps
instaladas, permisos y hábitos de uso. En el escenario de amenaza más
plausible del producto —una persona que sospecha que alguien de su entorno
le intervino el teléfono— ese alguien suele tener acceso físico.

**Recomendación.** Bloqueo opcional por biometría o PIN antes de mostrar el
historial.

### R-18 · El backup exportado viaja sin cifrar

| | |
|---|---|
| **Severidad** | Media · **Probabilidad** Media · **Prioridad** P2 · ⚠️ Potencial |

Es un JSON en claro con la lista completa de apps y su uso. Compartirlo por
mensajería o dejarlo en Descargas lo expone según lo permita el destino.

**Recomendación.** Ofrecer cifrado con contraseña, o al menos advertir en el
diálogo de exportación qué contiene el archivo.

### R-19 · `android:allowBackup` no se declara

| | |
|---|---|
| **Severidad** | Media · **Probabilidad** Media · **Prioridad** P2 · ⚠️ Potencial |

El manifiesto no declara `android:allowBackup` ni reglas de extracción de
datos, de modo que aplica el valor por defecto de la plataforma. Para una app
cuya premisa es «nada sale del dispositivo», conviene fijarlo
explícitamente en vez de heredarlo.

**Recomendación.** Declararlo de forma explícita —en el sentido que se
decida— y documentar la decisión.

### R-20 · Sin vigilancia de vulnerabilidades en dependencias

| | |
|---|---|
| **Severidad** | Baja · **Probabilidad** Media · **Prioridad** P3 · ⚠️ Potencial |

No hay Dependabot, `osv-scanner` ni equivalente. La superficie es mínima
(dos dependencias de AndroidX), pero esas dos evolucionan.

### R-21 · Sin lint para Kotlin ni Swift

| | |
|---|---|
| **Severidad** | Baja · **Probabilidad** Media · **Prioridad** P3 · ⚠️ Potencial |

`flutter analyze` cubre Dart. Kotlin solo pasa por Android Lint dentro del
build; Swift, por nada.

### R-22 · Acoplamiento concentrado en `main.dart`

| | |
|---|---|
| **Severidad** | Baja · **Probabilidad** Media · **Prioridad** P3 · ⚠️ Potencial |

638 líneas que importan 16 módulos y concentran todo el estado de negocio y
20 métodos de acción. Es un *composition root* legítimo y hoy legible, pero
es el archivo que más crecerá con cada función nueva — y R-02 es
exactamente el tipo de defecto que aparece en un archivo así.

### R-23 · El sistema confía en el reloj del dispositivo

| | |
|---|---|
| **Severidad** | Baja · **Probabilidad** Baja · **Prioridad** P3 · ⚠️ Potencial |

Las ventanas de tendencia (6 h), correlación (12 h) y línea base (24 h)
dependen de `DateTime.now()`. Un reloj alterado desordena las series y puede
producir o suprimir hallazgos. Sin red no hay forma de contrastarlo.

---

## 4. Lo que NO es deuda técnica

Decisiones que un análisis superficial podría marcar como problema y que
están justificadas en el propio código:

| Aparente problema | Por qué es correcto |
|---|---|
| SHA-256 escrito a mano | Evita una dependencia y un viaje al canal por hash. Verificado contra vectores FIPS 180-4 |
| Generador PDF propio | Misma razón. Cubierto por 5 tests |
| Sin gestión de estado (`setState`) | El estado real es pequeño; una librería añadiría dependencia y ceremonia |
| JSON Lines en vez de SQLite | 500 capturas no justifican SQL, y evita dependencias nativas |
| Ausencia de pantallas de error | Degradación deliberada: la app nunca deja al usuario sin app |
| Duplicación de textos en el widget | El widget no puede llamar a `AppStrings`; está anotado (aun así, ver R-06) |
| `QUERY_ALL_PACKAGES` | Imprescindible para la función central; anotado y asumido |
| El test de emulador fuera de `ci.yml` | Justificado: 10–15 min y dependencia de KVM |
| `catch (Throwable)` en el nativo | Un `Error` no capturado mataría el proceso (aun así, ver R-05) |
| `-keep class androidx.work.impl.**` | Causa raíz del crash de v0.2.0 documentada con su stack trace |
| Retenciones acotadas por todas partes | Impiden el crecimiento sin límite del sandbox |

---

## 5. Decisiones que requieren validación humana

| # | Punto | Por qué necesita a una persona |
|---|---|---|
| V-1 | ¿«Señaladas» debe incluir *sideload* de bajo puntaje? (R-13) | Es una decisión de producto, no un bug |
| V-2 | ¿Se reactiva la distribución iOS? | Requiere presupuesto de cuenta Apple Developer |
| V-3 | ¿Dónde se custodia la clave de firma y cómo se rota? | El repositorio no lo documenta; perderla impide actualizar |
| V-4 | ¿Se cifra el backup exportado? (R-18) | Compromete «la evidencia es tuya» frente a la comodidad |
| V-5 | ¿Se añade bloqueo de aplicación? (R-17) | Cambia el modelo de amenaza asumido |

---

## 6. Verificaciones no realizadas en este análisis

| # | Verificación | Motivo | Cómo completarla |
|---|---|---|---|
| N-1 | `flutter build apk --release` | Requiere SDK de Android completo | `./scripts/ci-local.sh` |
| N-2 | `bash scripts/check-no-internet.sh` | Depende del manifiesto fusionado de release | Tras N-1 |
| N-3 | `./gradlew :app:testDebugUnitTest` (20 tests JVM) | Requiere el wrapper que inyecta `flutter build` | Tras N-1 |
| N-4 | `flutter test integration_test` | Requiere emulador o dispositivo | `.\scripts\emulador.ps1` |
| N-5 | Build y ejecución en iOS | Requiere macOS con Xcode | Job `build-ios` de CI |
| N-6 | Auditoría de secretos del histórico de Git | Fuera del alcance del análisis estático | `gitleaks detect` |
| N-7 | Contraste de `androidx.core-ktx:1.15.0` y `androidx.work:2.10.0` con bases de CVE | No se consultó ninguna base externa | Skill `security-audit` del entorno |
| N-8 | Comportamiento en dispositivo real con capa de fabricante | Sin dispositivo en el análisis | Pruebas manuales |

---

## 7. Tabla resumen priorizada

| # | Hallazgo | Sev. | Prob. | Prio. | Estado |
|---|---|---|---|---|---|
| R-01 | La evidencia de uso sobrevive al borrado y falta en el backup | **Alta** | Alta | **P1** | ✅ **Corregido** |
| R-02 | Cambiar un ajuste borra cuatro familias de hallazgo | Media | Alta | **P1** | ✅ **Corregido** |
| R-12 | `SECURITY.md` desactualizado | Baja | Alta | P2 | ✅ **Corregido** |
| R-03 | El sello depende del orden de claves de `toMap` | Media | Baja | P2 | Abierto |
| R-04 | Capa iOS sin pruebas | Media | Media | P2 | Abierto |
| R-05 | Fallo del colector indistinguible de un cero | Media | Media | P2 | Abierto |
| R-17 | Sin bloqueo de aplicación | Media | Media | P2 | Abierto |
| R-18 | Backup sin cifrar | Media | Media | P2 | Abierto |
| R-19 | `allowBackup` no declarado | Media | Media | P2 | Abierto |
| R-06 | El widget duplica la resolución de idioma | Baja | Alta | P2 | Abierto |
| R-14 | La versión vive en tres sitios | Baja | Media | P2 | Abierto |
| R-07 | Umbrales no revalidados al cargar | Baja | Baja | P3 | Abierto |
| R-08 | Lectura completa del historial por operación | Baja | Media | P3 | Abierto |
| R-09 | `_trim` sin atomicidad | Baja | Baja | P3 | Abierto |
| R-10 | `configureBackgroundCapture` siempre `true` | Baja | Baja | P3 | Abierto |
| R-11 | Íconos re-generados en cada captura | Baja | Alta | P3 | Abierto |
| R-13 | README vs. filtro de «Señaladas» | Baja | Media | P3 | Abierto |
| R-15 | `shouldRepaint` ignora `tempSeries` | Baja | Baja | P3 | Abierto |
| R-16 | Código legado sin uso | Baja | — | P3 | Abierto |
| R-20 | Sin vigilancia de vulnerabilidades | Baja | Media | P3 | Abierto |
| R-21 | Sin lint de Kotlin ni Swift | Baja | Media | P3 | Abierto |
| R-22 | Acoplamiento en `main.dart` | Baja | Media | P3 | Abierto |
| R-23 | Confianza en el reloj del dispositivo | Baja | Baja | P3 | Abierto |

## 8. Valoración global de la deuda

Para un proyecto de ~12 000 líneas con 159 pruebas y cuatro workflows, la
deuda técnica es **baja y está bien contenida**. No hay código muerto
significativo, ni duplicación estructural, ni dependencias obsoletas, ni
funciones de complejidad inmanejable. Las migraciones de formato están
resueltas con cuidado y probadas una por una.

Lo que sí destaca es un patrón: **los defectos reales se concentran donde no
hay pruebas**. `EvidenceService` (R-01) y `main.dart` (R-02) fueron los dos
hallazgos de mayor prioridad, y eran también los dos módulos con lógica de
negocio menos cubierta. El núcleo, exhaustivamente probado, no produjo ni un
solo hallazgo funcional.

**Después de la corrección**, ese patrón se ha usado como criterio: los dos
defectos se arreglaron atacando su causa —una duplicación de listas y un
contexto que se perdía al cruzar una frontera— y no solo su síntoma, y ambos
quedaron cubiertos por 12 pruebas nuevas. `EvidenceService` pasa de cero
pruebas a nueve. Los 20 hallazgos abiertos siguen sin tocar, con su ficha
intacta.

---

**Anterior:** [14 · Solución de problemas](14-troubleshooting.md) ·
**Siguiente:** [16 · Glosario](16-glossary.md)
