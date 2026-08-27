# 18 · Guía para un nuevo desarrollador

> Escrita como me habría gustado encontrarla al llegar: en orden, sin dar
> nada por sabido, y diciendo dónde están las minas.

---

## 1. Itinerario sugerido

### Día 1 — Entender el producto (≈ 2 h, sin escribir código)

| Orden | Lectura | Por qué |
|---|---|---|
| 1 | [`README.md`](../../README.md) | Qué es y qué **no** es. Los límites honestos importan más que las funciones |
| 2 | [01 · Descripción general](01-system-overview.md) | Actores, casos de uso, entradas y salidas |
| 3 | [`docs/MANUAL_USUARIO.md`](../MANUAL_USUARIO.md) | Qué ve el usuario en cada pestaña |
| 4 | [16 · Glosario](16-glossary.md) | «Indicio», «baseline», «capacidad activa» tienen aquí un significado preciso |

**Instala el APK del último release en tu propio teléfono y úsalo dos días.**
No es un adorno: la mitad de las decisiones del código solo se entienden
cuando has visto la app decidir callarse por falta de datos.

### Día 2 — Levantar el entorno (≈ 2 h)

```bash
git clone https://github.com/vladimiracunadev-create/rootcause-mobile-inspector.git
```

```bash
cd rootcause-mobile-inspector && flutter pub get
```

```bash
flutter doctor
```

Comprueba que tu Flutter es **exactamente 3.44.6**:

```bash
grep -n "FLUTTER_VERSION" .github/workflows/ci.yml
```

Si no coincide, `dart format` reordenará código y la CI fallará por
formato. Es la primera piedra con la que tropieza todo el mundo.

Ahora ejecuta lo mismo que ejecuta la CI:

```bash
./scripts/ci-local.sh
```

```powershell
.\scripts\ci-local.ps1
```

Debe terminar en verde. Si no tienes teléfono:

```powershell
.\scripts\emulador.ps1
```

Guía completa en [02 · Instalación y ejecución](02-installation-and-execution.md).

### Día 3 — Entender la arquitectura (≈ 3 h)

| Orden | Lectura |
|---|---|
| 1 | [03 · Arquitectura](03-architecture.md) — capas, patrones e invariantes |
| 2 | [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md) — el contrato del canal nativo |
| 3 | [04 · Mapa del código](04-code-map.md) — qué hay y dónde |

### Día 4 — Seguir un flujo completo (≈ 4 h)

Este es el ejercicio que de verdad enseña el sistema. Lee **en este orden**,
con el código delante:

```text
1. lib/main.dart                     → _refresh()
2. lib/platform/capture_service.dart → capture()
3. lib/platform/collectors.dart      → collect()
4. android/.../CollectorsChannel.kt  → case "collect"
5. android/.../AndroidCollectors.kt  → collect() y apps()
6. lib/core/models.dart              → Snapshot.fromCollectorMap y AppRisk.fromMap
7. lib/core/baseline_store.dart      → diffAndUpdate()
8. lib/core/usage_baseline.dart      → updateAndDetect()
9. lib/core/rule_engine.dart         → evaluate() y las 11 reglas
10. lib/core/history_store.dart      → append() y el sellado
11. lib/ui/screens/summary.dart      → cómo se pinta el resultado
12. lib/ui/strings/findings.dart     → cómo se traduce un id
```

Con el apoyo de [06 · Explicación profunda](06-deep-code-explanation.md),
que recorre exactamente ese camino.

### Día 5 — Primera contribución

Elige una tarea de la sección §9 y ábrete paso. **Empieza por el test.**

---

## 2. Cómo está organizado el repositorio

```text
lib/                    Todo el código compartido (Dart)
├── main.dart           Estado global, pestañas, acciones. El "composition root"
├── meta.dart           Constantes del producto
├── core/               EL CEREBRO. Dart puro, sin Flutter. Aquí van las reglas
├── platform/           Puente al canal nativo y orquestación de la captura
└── ui/                 Presentación. Sin lógica de negocio

android/                Kotlin: colectores, Worker, widget, notificaciones
ios/                    Swift: colectores (todo en AppDelegate.swift)
test/                   139 tests del núcleo y de widget
integration_test/       1 test end-to-end con canal nativo real
scripts/                CI local, emulador, íconos, PDF, guardián de INTERNET
docs/                   Documentación por público
docs/system-documentation/  Esta serie, por dimensión de auditoría
.github/workflows/      4 flujos de CI/CD
```

### La regla que gobierna todo

> **Ningún archivo de `lib/core/` puede importar `package:flutter`.**

Es lo que permite ejecutar el motor completo en CI sin emulador, y lo que
hace que 139 pruebas corran en poco más de diez segundos. Si te ves tentado de importar
Flutter en `core/`, la lógica no va en `core/`.

Su equivalente en Kotlin:

> **Si se puede escribir un test que falle cuando la lógica esté mal, va en
> `CollectorLogic.kt`.**

`CollectorLogic` no toca Android, así que se prueba en la JVM sin emulador.

---

## 3. Los cinco principios que explican casi todo el código

Si entiendes estos cinco, entiendes por qué el código es como es.

### 1. Una sola política de captura

`CaptureService.capture()` es el único camino. La app abierta y el Worker de
segundo plano lo ejecutan igual. **Nunca dupliques esa lógica**: la razón de
que exista es que no puedan divergir.

### 2. El nativo entrega evidencia cruda; Dart decide

El puntaje de riesgo de una app se calcula en `AppRisk.fromMap`, no en
Kotlin. Así la política es una sola en ambas plataformas y se puede probar
sin dispositivo. Si te sorprendes escribiendo un `if` de negocio en Kotlin,
probablemente va en Dart.

### 3. Degradación segura, nunca crash

Cualquier fallo del nativo se convierte en valores neutros. Por eso la app
no tiene pantallas de error. Cuando añadas un método al canal, sigue la
plantilla de `PlatformCollectors`: captura `PlatformException` **y**
`MissingPluginException`, y devuelve un neutro.

### 4. Lo que no se puede observar se declara, no se inventa

Un dato ausente vale `-1`, `""`, `[]` o `false` — **nunca `0`**. Un cero
significa «midió cero», y contaminaría las medianas. Si una regla no tiene
datos suficientes, **se omite**.

Es el principio con más consecuencias en el código, y el que más fácilmente
se rompe sin darse cuenta.

### 5. Indicio, no prueba

El producto no acusa. Los textos de la interfaz están redactados con
cuidado, y hay pruebas que verifican esa redacción (por ejemplo, *«el texto
deja claro que coincidir no es causar»*). Si añades un hallazgo, redáctalo
en ese registro.

---

## 4. Dónde añadir cada cosa

### Una regla nueva del motor

1. Añade un método privado `_miRegla(...)` en
   [`lib/core/rule_engine.dart`](../../lib/core/rule_engine.dart) que
   devuelva `List<Finding>`.
2. Inclúyelo en el *spread* de `evaluate`. **El orden importa**: define el
   orden de la interfaz y del JSON.
3. Si necesita un umbral, añádelo a `RuleThresholds` con un valor por
   defecto. Si debe ser configurable, añádelo también a `AppConfig`, a
   `toMap`, a `copyWith`, a `thresholds` y a `SettingsScreen`.
4. Añade el `id` a **`findingTitle`, `findingDetail` y `findingReco`, en los
   cinco idiomas**. Si lo olvidas, el texto cae al fallback sin avisar.
5. Documenta el `id` en [`docs/HEURISTICAS.md`](../HEURISTICAS.md), en
   [05 §8](05-technical-reference.md#8-ids-de-hallazgo-catálogo-completo) y
   en `docs/ARCHITECTURE.md`.
6. Escribe los tests: caso que dispara, caso que no, y **caso límite en el
   que la regla debe callarse**.
7. Si la interfaz puede ofrecer una acción, añádela a `SummaryScreen._actionFor`.

### Un dato nuevo del sistema operativo

1. Léelo en `AndroidCollectors` y añádelo al mapa de la sección
   correspondiente.
2. Si hay una decisión que tomar sobre él (parsear, clasificar, sumar),
   ponla en `CollectorLogic` **con su test JVM**.
3. Haz lo mismo en `IosCollectors`, o **decláralo honestamente como no
   disponible**.
4. Añade el campo al modelo de `lib/core/models.dart` con su conversor
   defensivo y un valor por defecto seguro.
5. Actualiza `SnapshotJson.toMap` — **añadiendo al final**, nunca
   reordenando (ver §5).
6. Actualiza el contrato en `docs/ARCHITECTURE.md` y en
   [09](09-apis-and-integrations.md).
7. Muéstralo en la interfaz **solo si está disponible**.

### Una pestaña nueva

1. Crea `lib/ui/screens/mi_pestana.dart` con un `StatelessWidget` que reciba
   datos y *callbacks*.
2. Expórtala en `lib/ui/screens.dart`.
3. Añade su `_TabSpec` en `_visibleTabs` **decidiendo en qué modos aparece**.
4. Añade su caso en `_tabView`.
5. Añade `tabMiPestana` a `AppStrings` en los cinco idiomas.

### Un idioma nuevo

1. Añade el valor a `AppLang` y a `resolveLanguage`, `languageNativeName` y
   `languageCodeOf`.
2. Amplía la firma de `_pick` — el compilador te obligará a completar
   **todas** las cadenas, que es exactamente lo que quieres.
3. **No olvides el widget nativo**:
   `RootCauseWidgetProvider.kt` duplica la resolución de idioma y cuatro
   cadenas. Nada te avisará si lo omites (riesgo R-06).

---

## 5. Partes que requieren especial cuidado

> Cinco sitios donde un cambio inocente causa daño real.

### ⚠️ 1. `SnapshotJson.toMap` — el orden de las claves

El sello del historial es `SHA-256(jsonEncode(mapaSinHash))`. **Reordenar,
renombrar o insertar un campo en medio invalida el hash de todas las
capturas ya escritas** en todos los teléfonos, y el informe forense dirá
«cadena alterada» a usuarios que no tocaron nada.

**Regla:** añade siempre **al final**. Nunca reordenes. (Riesgo R-03.)

### ⚠️ 2. `proguard-rules.pro` — no toques los `-keep`

```proguard
-keep class * extends androidx.room.RoomDatabase { <init>(); }
-keep class androidx.work.impl.** { *; }
```

Es la causa raíz, verificada con el stack trace real, del fallo de arranque
de v0.2.0: R8 eliminaba un constructor que WorkManager instancia por
reflexión, y el proceso moría en el primer arranque. **Solo en release.**

### ⚠️ 3. Los umbrales por defecto de `RuleThresholds`

Cambiar uno altera el comportamiento de todas las instalaciones nuevas y
rompe la comparabilidad del puntaje histórico. En un test, **pasa umbrales
explícitos** en vez de cambiar el default.

### ⚠️ 4. Las constantes de `UsageBaselineStore`

`baselineLag = 24 h` no es arbitrario: el sistema operativo entrega ventanas
**móviles** de 24 horas, así que solo lo anterior a eso es independiente de
lo que se está midiendo. Reducirlo haría que el propio pico contaminara su
referencia y **la anomalía se escondería sola**.

`minBaselineSamples = 3` es lo que impide que un teléfono recién instalado
acuse a nadie. Los suelos (50 MB, 30 min) son lo que impide que pasar de
1 MB a 5 MB cuente como anomalía.

### ⚠️ 5. `check-no-internet.sh` — nunca lo silencies

Es el único control automatizado que sostiene el claim central del producto.
Si falla con código 1, **una dependencia introdujo el permiso de internet**:
quítala o exclúyela, no desactives el chequeo.

---

## 6. Convenciones a respetar

### Código

| Convención | Detalle |
|---|---|
| Formato | `dart format` es obligatorio y es puerta de CI |
| Análisis | `flutter analyze` debe salir limpio |
| Inmutabilidad | Los modelos son `const` con campos `final` |
| Privacidad | Todo lo que no sea API pública lleva `_` |
| Nulos | El núcleo evita `null` en el dominio; se usan centinelas (`-1`, `""`, `[]`) |
| Excepciones | Se capturan tipos concretos (`FileSystemException`, `FormatException`), no `Object`, salvo en los dos sitios donde está justificado y comentado |
| Kotlin | 4 espacios, `object` para *singletons*, `catch (_: Throwable)` solo en las fronteras |

### Comentarios

La regla de este repositorio es clara y conviene mantenerla:

> **Explica el porqué, no el qué.** Un comentario que repite la línea de
> código sobra; uno que dice por qué esa línea existe, vale oro.

Los mejores ejemplos del repositorio, para calibrar el tono:

- `UsageBaselineStore` — por qué la línea base excluye las últimas 24 horas.
- `proguard-rules.pro` — la causa raíz del fallo de v0.2.0 con su
  diagnóstico.
- `BaselineStore` — por qué la primera captura no acusa a nadie.
- `integration-android.yml` — por qué el emulador vive fuera de `ci.yml`.

### Nombres de test

Describen la **regla de negocio**, no la implementación:

```text
✅ 'sin muestras independientes no acusa a nadie'
✅ 'editar una captura a mano ROMPE la cadena (evidencia)'
✅ 'el texto deja claro que coincidir no es causar'
❌ 'testUpdateAndDetect'
```

Es una de las mejores cosas de este repositorio: la lista de tests **es** la
especificación del producto. Mantenla así.

### Documentación

| Cambio | Documentos a actualizar |
|---|---|
| Regla nueva | `HEURISTICAS.md`, `ARCHITECTURE.md`, [05](05-technical-reference.md), [06](06-deep-code-explanation.md), [19](19-traceability-matrix.md) |
| Campo nuevo en el canal | `ARCHITECTURE.md`, [07](07-database.md), [09](09-apis-and-integrations.md) |
| Versión nueva | `pubspec.yaml`, `lib/meta.dart`, `README.md` (banner **y** badge), `CHANGELOG.md` |
| Función nueva | `README.md`, `MANUAL_USUARIO.md`, `CHANGELOG.md` |

Tras cambiar cualquier `.md` de esta serie:

```bash
python scripts/docs_to_pdf.py
```

---

## 7. El ciclo de trabajo

```bash
git checkout -b mi-cambio
```

```bash
# Escribe primero el test que falla
flutter test test/mi_test.dart
```

```bash
# Implementa, y valida lo mismo que valida la CI
./scripts/ci-local.sh
```

```bash
git commit -m "Descripción de lo que cambia y por qué"
```

Mira `git log --oneline` antes de escribir tu primer mensaje: el estilo del
repositorio describe **el efecto**, no el archivo tocado
(*«CI: el emulador arranca de verdad — el AVD nunca llegaba a crearse»*).

---

## 8. Preguntas que te vas a hacer

**¿Por qué no hay librería de estado (Provider, Riverpod, Bloc)?**
El estado real es pequeño y vive en un solo sitio. Añadir una librería
significaría una dependencia más en un proyecto cuyo argumento central es no
tener ninguna.

**¿Por qué hay un SHA-256 escrito a mano?**
Para no añadir un paquete de pub.dev ni pagar un viaje al canal nativo por
cada hash. Está verificado contra los vectores oficiales FIPS 180-4.

**¿Por qué hay un generador de PDF escrito a mano?**
La misma razón. Cubre exactamente lo que el informe necesita, ni más.

**¿Por qué `strings/findings.dart` es `part of` y no un import?**
Para poder seguir usando `_pick`, que es privado de la librería. Ser la
misma librería es lo que permite partir el archivo sin volver público el
mecanismo de traducción.

**¿Por qué el test de emulador no corre en cada PR?**
Arrancar un emulador tarda 10–15 minutos y depende de KVM. Meterlo en el
camino crítico haría la CI lenta y frágil por motivos ajenos al código.

**¿Por qué la app no avisa dos veces del mismo problema?**
La alerta suena en la **transición** a crítico, no mientras el estado se
mantiene. Si no, sonaría cada quince minutos.

**¿Puedo añadir una dependencia de pub.dev?**
Técnicamente sí; en la práctica, es una decisión de producto, no técnica.
Cada dependencia amplía la superficie que hay que auditar y podría
introducir el permiso de internet — el guardián lo detectaría, pero
tendrías que quitarla igual. Justifícalo bien.

---

## 9. Tareas iniciales apropiadas

Ordenadas de menor a mayor dificultad. Las cuatro primeras son **defectos
reales ya localizados**: se aprende el código arreglando algo que importa.

| # | Tarea | Dificultad | Qué enseña |
|---|---|---|---|
| 1 | Tests de `formatBytes`, `formatUptime` y `formatTimestamp` en sus fronteras | 🟢 Fácil | El ciclo de trabajo, sin riesgo |
| 2 | Tests de `CrashLog`: rotación a 20 entradas y lectura de archivo vacío | 🟢 Fácil | Un *store* sencillo de principio a fin |
| 3 | Tests de `NearbyStore`: `dayKey`, deduplicación de días, retención, archivo corrupto | 🟡 Media | Persistencia con implicación de privacidad |
| 4 | Test que fije el **orden de claves** de `SnapshotJson.toMap` (R-03) | 🟡 Media | Por qué el orden es un invariante |
| 5 | Test que verifique que **todos** los ids de hallazgo tienen los tres textos en los cinco idiomas | 🟡 Media | El mecanismo de traducción |
| 6 | Test JVM de `widgetLang` equivalente a `resolveLanguage` (R-06) | 🟠 Media-alta | La frontera Dart/Kotlin y su duplicación |
| 7 | Registrar en `CrashLog` las secciones que degradan en el colector (R-05) | 🟠 Media-alta | El borde nativo y la degradación segura |
| 8 | Añadir una regla nueva al motor, de principio a fin | 🔴 Alta | Todo el sistema de una vez |

> Antes había tres tareas más aquí —corregir R-01, corregir R-02 y
> actualizar `SECURITY.md`—. Ya están hechas, y merece la pena **leer esos
> tres diffs**: son el ejemplo más corto de cómo se trabaja en este
> repositorio. En los dos primeros la corrección ataca la causa (una
> duplicación de listas, un contexto que se perdía al cruzar una frontera)
> y no el síntoma, y cada uno llega con las pruebas que lo habrían evitado.

Detalle de cada riesgo en
[15 · Riesgos y deuda técnica](15-risks-and-technical-debt.md); detalle de
cada test propuesto en
[12 §10](12-testing-and-quality.md#10-propuesta-priorizada-de-pruebas-faltantes).

---

## 10. Mapa rápido de «dónde está X»

| Busco… | Está en |
|---|---|
| El umbral de memoria | `RuleThresholds` en `core/rule_engine.dart` |
| Cómo se puntúa una app | `AppRisk.fromMap` en `core/models.dart` |
| Qué permisos se consideran peligrosos | `CollectorLogic.DANGEROUS_PERMISSIONS` |
| El texto de un hallazgo | `ui/strings/findings.dart` |
| El nombre humano de un permiso | `ui/strings/permissions.dart` |
| Qué pestañas se ven en cada modo | `_visibleTabs` en `main.dart` |
| Dónde se sella el historial | `HistoryStore.append` |
| Cómo se detecta el *sideload* | `CollectorLogic.isSideloaded` |
| Cómo se detecta el stalkerware activo | `AndroidCollectors.apps()` + `packagesFromFlattenedComponents` |
| Qué hace la captura en segundo plano | `backgroundCapture()` en `main.dart` |
| Cómo se genera el informe PDF | `ui/report.dart` sobre `ui/pdf.dart` |
| Qué archivos hay en el sandbox | [07 §3](07-database.md#3-inventario-de-archivos-tablas) |
| Qué método del canal hace qué | [09 §2](09-apis-and-integrations.md#2-canal-rootcausecollectors) |
| Por qué el código es así | [06 · Explicación profunda](06-deep-code-explanation.md) |

---

**Anterior:** [17 · Resumen ejecutivo](17-executive-summary.md) ·
**Siguiente:** [19 · Matriz de trazabilidad](19-traceability-matrix.md)
