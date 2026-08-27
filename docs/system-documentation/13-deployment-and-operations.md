# 13 · Despliegue y operación

> Complementa [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md),
> [`docs/CI_GITHUB.md`](../CI_GITHUB.md) y
> [`docs/RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md) con la lectura
> operativa completa.

## 1. Entornos existentes

**No hay entornos en el sentido habitual.** No existe dev/staging/prod, ni
servidores, ni configuración por entorno. Lo que sí existe:

| «Entorno» | Qué es | Cómo se obtiene | Firma |
|---|---|---|---|
| **Local debug** | La app en un dispositivo o emulador conectado | `flutter run` | Debug (declara `INTERNET`) |
| **Local release** | APK release en la máquina del desarrollador | `flutter build apk --release` | Debug, salvo que se exporten las variables de firma |
| **Artefacto de CI** | APK release de cada push a `main` | Artefacto del job `build-android`, retención 7 días | Debug |
| **Release publicado** | 3 APK + `SHA256SUMS.txt` en GitHub Releases | Tag `v*` | `release-key` o `ephemeral-ci-key` |
| **Landing** | Sitio estático en GitHub Pages | Push bajo `landing/**` | — |
| **iOS** | Build sin firma, **no distribuible** | `flutter build ios --no-codesign` | Ninguna |

La app instalada es **idéntica en todos los teléfonos**: no hay
configuración remota, ni banderas de servidor, ni cohortes.

## 2. Proceso de construcción

```mermaid
flowchart TB
    SRC["Código fuente"] --> PUB["flutter pub get"]
    PUB --> DART["Compilación AOT del Dart"]
    DART --> GRADLE["Gradle: Kotlin + recursos + manifiestos"]
    GRADLE --> MERGE["Fusión de manifiestos"]
    MERGE --> R8["R8: shrink + ofuscación<br/>(con proguard-rules.pro)"]
    R8 --> SIGN{"¿ANDROID_KEYSTORE_PATH?"}
    SIGN -- "sí" --> KEY["Firma con keystore"]
    SIGN -- "no" --> DBG["Firma debug"]
    KEY --> APK["APK release"]
    DBG --> APK
    APK --> GUARD["check-no-internet.sh<br/>sobre el manifiesto fusionado"]
```

Puntos que conviene conocer antes de tocar el build:

- **R8 está activo en release** con `proguard-android-optimize.txt` más
  reglas propias. Quitar `-keep class androidx.work.impl.** { *; }`
  reintroduce el crash de arranque de v0.2.0, cuya causa raíz está
  documentada con su stack trace en `proguard-rules.pro`.
- **La firma es condicional**: sin `ANDROID_KEYSTORE_PATH` el release se
  firma en debug, deliberadamente, para que el build funcione sin secretos.
- **El guardián corre después del build**, porque el manifiesto fusionado de
  release solo existe entonces.

## 3. Empaquetado

| Comando | Salida | Peso aprox. |
|---|---|---|
| `flutter build apk --release` | `app-release.apk` (universal) | ≈ 45 MB |
| `flutter build apk --release --split-per-abi` | `app-arm64-v8a-release.apk` | ≈ 16 MB |
| | `app-armeabi-v7a-release.apk` | ≈ 13 MB |
| | `app-x86_64-release.apk` | — |
| `flutter build ios --release --no-codesign` | `Runner.app` sin firmar | — |

El release publica **tres** APK renombrados con la versión, más
`SHA256SUMS.txt`. El `x86_64` no se publica: el emulador se cubre con el
universal.

> El desglose del peso (engine de Flutter ≈ 9–10 MB **por arquitectura**) y
> el trade-off frente al binario Rust de la edición Windows están en
> [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md#trade-off-honesto-peso-del-apk-flutter-vs-rust).

## 4. Contenedores e infraestructura

**No hay contenedores.** Sin Dockerfile, sin Compose, sin Kubernetes, sin
IaC. La única infraestructura es GitHub Actions (runners efímeros) y GitHub
Pages. No hay nada que aprovisionar, escalar ni parchear.

## 5. CI/CD

### 5.1 `ci.yml` — validación continua

| Job | Runner | Timeout | Pasos |
|---|---|---|---|
| `quality` | ubuntu-latest | 30 min | checkout → Flutter 3.44.6 → `pub get` → `dart format` → `analyze` → `test` |
| `build-android` | ubuntu-latest | 40 min | checkout → JDK 17 → Flutter → `pub get` → `build apk --release` → `gradlew testDebugUnitTest` → `check-no-internet.sh` → `upload-artifact` |
| `build-ios` | macos-latest | 45 min | checkout → Flutter → `pub get` → `build ios --no-codesign` |

Los tres corren en paralelo. `concurrency: ci-${{ github.ref }}` con
`cancel-in-progress: true`.

### 5.2 `release-android.yml` — publicación por tag

```mermaid
sequenceDiagram
    autonumber
    actor D as Mantenedor
    participant G as GitHub
    participant W as Workflow release
    participant R as GitHub Releases

    D->>G: git tag v0.9.0 && git push --tags
    G->>W: dispara con refs/tags/v*
    W->>W: TAG_VERSION == version de pubspec.yaml
    Note over W: si no coincide → ::error:: y aborta
    W->>W: JDK 17 + Flutter 3.44.6 + pub get
    W->>W: flutter test  (puerta previa)
    alt hay secretos de firma
        W->>W: decodifica keystore → SIGNING_MODE=release-key
    else no hay secretos
        W->>W: keytool -genkeypair RSA 4096 → SIGNING_MODE=ephemeral-ci-key
        Note over W: emite ::warning::
    end
    W->>W: build --split-per-abi  +  build universal
    W->>W: renombra a dist/ y calcula SHA256SUMS.txt
    W->>R: gh release create con notas generadas
    W->>G: upload-artifact (respaldo, 30 días)
```

Salvaguardas incorporadas:

1. **Coherencia tag ↔ `pubspec.yaml`** antes de compilar nada.
2. **Tests como puerta** antes de firmar.
3. **`cancel-in-progress: false`**: un release a medio publicar no se cancela.
4. **`SIGNING_MODE` visible** en las notas del release.
5. **`if-no-files-found: error`** en el artefacto de respaldo.

### 5.3 `integration-android.yml` — emulador nocturno

Cron `17 4 * * *` (minuto arbitrario para evitar el pico en punto) y a
demanda. Vive fuera de `ci.yml` porque arrancar un emulador tarda 10–15 min
y depende de KVM.

Cuatro lecciones ya incorporadas al workflow, todas visibles en sus
comentarios:

| Problema encontrado | Solución aplicada |
|---|---|
| El runner dejó de publicar `cmdline-tools`/`platform-tools` en el `PATH` | Se resuelven **por búsqueda**, no por ruta fija |
| Sin KVM el emulador arranca por software y agota el timeout | Regla `udev` explícita para habilitarlo |
| `avdmanager` sin `-d` se cuelga en un prompt **saliendo con código 0** | Se pasa perfil `pixel_6` y se **verifica que el `.ini` existe** |
| `adb wait-for-device` sin límite consumía los 60 min sin decir nada | `timeout 300` para el dispositivo y `timeout 600` para el boot |

El paso final `Diagnóstico si falla` vuelca `adb logcat -d -t 500`.

### 5.4 `deploy-landing.yml` — GitHub Pages

Se dispara solo si cambia `landing/**` o el propio workflow. Usa las tres
*actions* oficiales de Pages, pinneadas a SHA, con
`concurrency: pages`.

## 6. Publicación

### Procedimiento de release

```bash
# 1. Actualizar la versión (fuente de verdad)
#    pubspec.yaml → version: 0.9.0+11
#    lib/meta.dart → static const String version = '0.9.0';
#    README.md → banner y badge de versión
```

```bash
# 2. Validar en local exactamente lo que valida la CI
./scripts/ci-local.sh
```

```bash
# 3. Actualizar CHANGELOG.md y commitear
git add -A && git commit -m "Release v0.9.0"
```

```bash
# 4. Tag y push — dispara el workflow
git tag v0.9.0 && git push && git push --tags
```

```bash
# 5. Verificar el release publicado
gh release view v0.9.0
```

Checklist paso a paso con verificación en
[`docs/RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md).

> **Punto de fallo conocido.** El workflow verifica el tag contra
> `pubspec.yaml`, pero **no** contra `lib/meta.dart` ni contra el README. Un
> olvido en cualquiera de esos dos deja la app mostrando una versión
> equivocada en la pestaña Acerca y en el informe PDF. Riesgo R-14 en
> [15](15-risks-and-technical-debt.md).

### Distribución iOS

**En pausa.** El código compila en CI (`--no-codesign`), pero producir un
`.ipa` distribuible requiere cuenta Apple Developer, que el proyecto no
tiene. Detalle en [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md).

### Tiendas

No hay publicación en Google Play ni App Store. Los textos de tienda ya
están preparados en `fastlane/metadata/` para F-Droid e IzzyOnDroid; el
camino está descrito en [`docs/DISTRIBUCION.md`](../DISTRIBUCION.md).

## 7. Migraciones

No hay migraciones que ejecutar en un despliegue. Toda la compatibilidad de
datos se resuelve **al leer**, dentro de la propia app, y está catalogada en
[07 · Base de datos §7](07-database.md#7-migraciones).

Consecuencia operativa: **actualizar la app nunca requiere una ventana de
mantenimiento** ni un paso previo. Instalar el APK nuevo sobre el anterior
conserva el sandbox, y cada *store* migra su formato en la primera lectura.

La única excepción práctica: si el release anterior se firmó con una **clave
efímera** distinta, Android rechazará la actualización y habrá que
desinstalar primero, perdiendo el sandbox.

## 8. Logs

| Ámbito | Dónde | Retención | Acceso |
|---|---|---|---|
| Errores de la app | `rootcause-crashlog.txt` (sandbox) | 20 entradas | El usuario, desde la pestaña Acerca |
| Historial de capturas | `rootcause-history.jsonl` | 500 capturas | El usuario |
| Logs del sistema | `adb logcat` | Del dispositivo | El desarrollador |
| Logs de CI | GitHub Actions | Según la política de GitHub | El mantenedor |

**No hay logging centralizado ni remoto**, y no puede haberlo: sin
`INTERNET` no hay a dónde enviarlo. Es una limitación asumida y declarada.

Diagnóstico en un dispositivo real:

```bash
adb logcat -s flutter:V RootCause:V AndroidRuntime:E
```

## 9. Métricas, monitoreo y alertas

| Concepto | Estado |
|---|---|
| Métricas de producto (instalaciones, uso, retención) | ❌ Imposible por diseño |
| APM / trazas | ❌ No aplica |
| Alertas operativas | ❌ No hay servicio que alertar |
| Alertas **al usuario** | ✅ Notificación local en la transición a crítico |
| Widget de estado | ✅ Semáforo en la pantalla de inicio |
| Estado del CI | ✅ Badges en el README |
| Errores en producción | ⚠️ Solo si el usuario comparte su crashlog |

> Esta es la contrapartida real de «cero telemetría»: el proyecto **no sabe**
> cuántas personas lo usan ni qué falla en sus teléfonos. Es una decisión de
> producto, no un descuido, y el `CrashLog` local es la mitigación explícita
> — el propio archivo dice que «habría convertido el diagnóstico del crash de
> v0.2.0 en dos minutos».

## 10. Respaldos y recuperación

### Del usuario

| Operación | Cómo | Nota |
|---|---|---|
| Respaldo | Configuración → Evidencia → «Copia de seguridad» | Genera `rootcause-backup-<ts>.json` y lo ofrece por el *share sheet* |
| Restauración | Configuración → Evidencia → «Restaurar» | Valida antes de escribir |
| Borrado | Configuración → Evidencia → «Borrar evidencia» | **Exige confirmación**; conserva la configuración |
| Verificación | El informe PDF imprime el estado de la cadena | `ChainReport` |

Desde la corrección de R-01, el backup incluye **toda** la evidencia y el
borrado la elimina **toda**, línea base de uso incluida. Un backup exportado
antes de esa corrección sigue restaurando sin problema: la clave que le
falta simplemente no se aplica.

### Del proyecto

| Activo | Respaldo |
|---|---|
| Código | Git + GitHub |
| Artefactos publicados | GitHub Releases (permanentes) |
| Artefactos de CI | 7 días (`ci.yml`) / 30 días (`release-android.yml`) |
| Clave de firma | `Requiere validación` — el repositorio no documenta dónde se custodia |

> **La clave de firma es el activo crítico del proyecto.** Perderla impide
> publicar actualizaciones que los usuarios puedan instalar encima. El
> repositorio describe cómo configurarla como secreto, pero no documenta su
> custodia ni su rotación.

## 11. Rollback

| Escenario | Procedimiento |
|---|---|
| Release defectuoso | Publicar un release nuevo con la corrección. **No** borrar el anterior: su `SHA256SUMS.txt` es evidencia publicada |
| El usuario quiere volver atrás | Descargar el APK de un release previo. Si la firma difiere, desinstalar primero (se pierde el sandbox) |
| Landing defectuosa | Revertir el commit en `landing/` y volver a pushear |
| CI roto | Revertir el cambio en el workflow; los workflows son código versionado |
| Datos corruptos en el dispositivo | Cada *store* se reconstruye solo; alternativamente, «Borrar evidencia» o restaurar un backup |

**No hay rollback automático** ni despliegue por fases: el usuario decide
cuándo instalar y qué versión.

## 12. Procedimiento básico de mantenimiento

### Cadencia sugerida

| Frecuencia | Tarea |
|---|---|
| Cada PR | Revisar que `ci.yml` esté en verde |
| Semanal | Revisar el resultado del workflow nocturno de integración |
| Mensual | Comprobar si hay versiones nuevas de `androidx.core-ktx` y `androidx.work` |
| Por release | Ejecutar [`docs/RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md) completo |
| Trimestral | Revisar `FLUTTER_VERSION` frente al canal estable |
| Al cambiar el código | Regenerar esta documentación y sus PDF |

### Actualizar la versión de Flutter

```bash
# 1. Cambiar FLUTTER_VERSION en LOS TRES workflows
grep -rn "FLUTTER_VERSION:" .github/workflows/
```

```bash
# 2. Reformatear con la versión nueva (el formateador cambia entre releases)
dart format lib test
```

```bash
# 3. Validar en local antes de pushear
./scripts/ci-local.sh
```

### Regenerar los íconos

```bash
python scripts/make_app_icons.py
```

La fuente de verdad del ícono es el script, no los PNG. Se regeneran y se
commitean.

## 13. Generación de la documentación en PDF

Cada documento de esta serie tiene su equivalente en
[`docs/system-documentation/pdf/`](pdf/), generado desde el **mismo
Markdown**: no se mantienen dos versiones independientes que puedan
desincronizarse.

```bash
python scripts/docs_to_pdf.py
```

### Qué hace el script

| Aspecto | Comportamiento |
|---|---|
| Entrada | Todos los `.md` de `docs/system-documentation/` |
| Salida | Un PDF por documento en `pdf/` |
| Portada | Sistema, documento, primer párrafo, versión, commit, fecha, licencia |
| Índice | Se incluye cuando el documento tiene ≥ 3 secciones, con **números de página reales** (doble pasada) |
| Encabezado / pie | Sistema · documento · versión · número de página |
| Tablas | Columnas dimensionadas al ancho útil; cada celda envuelve → **no se desbordan** |
| Código | Líneas largas partidas al ancho de página → **no se cortan** |
| Diagramas | Bloques `mermaid` renderizados a PNG con `mmdc`, cacheados por hash en `assets/diagrams/` |
| Enlaces | Clicables; los relativos se resuelven contra el repositorio en GitHub |
| Tipografía | DejaVu Sans / DejaVu Sans Mono, para cubrir `→ ≥ ● ★` y el dibujo de caja |
| Pictogramas | Los emoji de color se traducen a glifos equivalentes **conservando el color** (el semáforo se sigue leyendo en papel) |

### Opciones

```bash
python scripts/docs_to_pdf.py --check
```

```bash
python scripts/docs_to_pdf.py --only 03
```

```bash
python scripts/docs_to_pdf.py --no-diagrams
```

### Requisitos

| Requisito | Obligatorio | Si falta |
|---|---|---|
| `reportlab` | ✅ | El script sale con código 2 y explica cómo instalarlo |
| DejaVu Sans / Mono | Recomendado | Degrada a Helvetica/Courier **y lo avisa por pantalla**; los glifos Unicode saldrían como cuadros |
| `mmdc` (`@mermaid-js/mermaid-cli`) | Opcional | Los diagramas se emiten como código fuente con un aviso explícito |

```bash
pip install reportlab
```

```bash
npm install -g @mermaid-js/mermaid-cli
```

El script **sale con código distinto de cero si algún documento no pudo
generarse**: un PDF que no se produjo no se reporta como generado.

### Cuándo regenerarlos

Siempre que cambie un `.md` de esta carpeta. No están integrados en CI: es un
paso manual y deliberado, porque requiere Chrome (vía `mmdc`) y añadiría
varios minutos a cada push.

---

**Anterior:** [12 · Pruebas y calidad](12-testing-and-quality.md) ·
**Siguiente:** [14 · Solución de problemas](14-troubleshooting.md)
