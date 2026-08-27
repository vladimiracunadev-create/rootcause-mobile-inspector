# 11 · Seguridad

> Revisión de la postura de seguridad tal como se observa en el código.
> **No se realizaron pruebas destructivas, explotación ni ataques contra
> sistemas externos.** El análisis es estático más la ejecución de la suite
> de pruebas del propio repositorio.

## 1. Modelo de amenazas del producto

Conviene separar dos cosas que suelen confundirse:

| | Descripción |
|---|---|
| **Amenaza que el producto *detecta*** | Que el teléfono del usuario esté comprometido o degradado: stalkerware con capacidades activas, apps con superficie de permisos abusiva, sideload no reconocido, root/jailbreak, parche de seguridad vencido, consumo anómalo, deterioro sostenido de recursos |
| **Amenaza *contra* el producto** | Que RootCause sea el vector: que filtre lo que observa, que sea manipulable, que amplíe la superficie de ataque del dispositivo |

Este documento trata la **segunda**. Para la primera está
[`docs/DETECCION_AMENAZAS.md`](../DETECCION_AMENAZAS.md).

## 2. Autenticación

**No existe.** No hay usuarios, contraseñas, tokens, sesiones, biometría ni
PIN de aplicación.

| Implicación | Valoración |
|---|---|
| No hay credenciales que robar, filtrar o rotar | ✅ Superficie eliminada por diseño |
| No hay servidor que autenticar | ✅ Coherente con «cero red» |
| Quien desbloquee el teléfono ve toda la evidencia acumulada | ⚠️ Aceptado: la app se apoya en el bloqueo de pantalla del dispositivo. Ver R-17 |

## 3. Autorización

No hay roles ni permisos de aplicación. La autorización está **delegada al
sistema operativo**, y el diseño la respeta escrupulosamente.

| Permiso | Nivel | Cuándo se solicita | Si se deniega |
|---|---|---|---|
| `ACCESS_NETWORK_STATE` | Normal | Instalación | — |
| `QUERY_ALL_PACKAGES` | Normal | Instalación | Sin auditoría de apps |
| `BLUETOOTH_SCAN` (API 31+) | Runtime | Al pulsar «Escanear» | `NearbyStatus.denied`, visible |
| `ACCESS_FINE_LOCATION` (≤ API 30) | Runtime | Ídem | Ídem |
| `POST_NOTIFICATIONS` (API 33+) | Runtime | Al activar segundo plano o alerta | La alerta no aparece; el resto funciona |
| `PACKAGE_USAGE_STATS` | **Especial** | **Nunca lo pide la app** | Datos y pantalla en `-1`; reglas de uso omitidas |

Tres observaciones favorables:

1. **`neverForLocation`.** `BLUETOOTH_SCAN` se declara con
   `usesPermissionFlags="neverForLocation"`, lo que hace que Android impida
   usar el escaneo para inferir ubicación.
2. **`maxSdkVersion="30"`** en los tres permisos Bluetooth/ubicación legados:
   en Android 12+ **no se piden en absoluto**.
3. **El acceso de uso no se puede autoconceder.** El código lo **consulta**
   con `AppOpsManager.unsafeCheckOpNoThrow` y, si no está, ni siquiera
   intenta leer las estadísticas.

> `QUERY_ALL_PACKAGES` es el permiso más discutible del manifiesto. Es
> imprescindible para la funcionalidad central (auditar la superficie de
> permisos) y está anotado con `tools:ignore` y un comentario que reconoce
> que Google Play exigiría una declaración de uso. Para distribución directa
> por GitHub Releases es aceptable.

## 4. Gestión de sesiones

No aplica: no hay sesiones. El único estado con vida propia es el de la
instancia de la app y el `NearbySession` en memoria, que se pierde al cerrar.

## 5. El claim «cero red» y su guardián

Es el control de seguridad más importante del producto y **está
automatizado**.

```mermaid
flowchart LR
    A["Manifiesto propio<br/>sin INTERNET"] --> B["Manifiestos de dependencias"]
    B --> C["Manifiesto FUSIONADO de release<br/>(el que se instala)"]
    C --> D{"check-no-internet.sh"}
    D -- "encuentra INTERNET" --> E["exit 1 · CI FALLA"]
    D -- "no encuentra manifiesto" --> F["exit 2 · CI FALLA"]
    D -- "limpio" --> G["exit 0 · build publicable"]
```

### Por qué mira el manifiesto fusionado

El manifiesto que se instala no es el que escribimos: es el **fusionado**
con el de cada dependencia. Una librería añadida mañana podría introducir
`INTERNET` sin que nadie tocara el manifiesto propio, y el claim se rompería
en silencio. El guardián mira lo que manda.

### Por qué solo release

`android/app/src/debug/AndroidManifest.xml` **sí** declara `INTERNET`, porque
el tooling de Flutter lo necesita para *hot reload* y *breakpoints*. Ese
permiso no viaja en ningún APK publicado, y el claim es sobre lo que se
distribuye.

### Por qué falla si no revisó nada

```bash
if [ "${#MANIFESTS[@]}" -eq 0 ]; then
  echo "::error::No se encontró ningún AndroidManifest.xml fusionado de release."
  exit 2
fi
```

Un chequeo que no revisó nada **no puede reportarse como aprobado**. Es un
detalle que distingue un control real de un control decorativo.

### Consecuencias de seguridad de no tener `INTERNET`

| Vector eliminado | Cómo |
|---|---|
| Exfiltración de datos por la app | El SO impide cualquier socket saliente |
| Telemetría oculta | Ídem |
| Actualización remota de código | Ídem |
| Command & control | Ídem |
| Descarga de payloads | Ídem |
| SSRF, inyección en peticiones salientes | No hay peticiones |

**Verificación en este análisis:** ⚠️ el script **no se ejecutó** (requiere
un build de release completo con el SDK de Android). Sí se verificó por
inspección que `android/app/src/main/AndroidManifest.xml` no declara
`INTERNET` y que el paso está presente y activo en `ci.yml`.

## 6. Validación y saneamiento de entradas

| Entrada | Confianza | Validación | Riesgo residual |
|---|---|---|---|
| Mapa del canal nativo | No confiable en tipo | `_asInt`/`_asDouble`/`_asBool`/`_asString`/`_asStringList` en todos los campos | Ninguno de memoria; sí de **silencio** (ver §11, R-05) |
| Etiquetas de apps (`label`) | Controladas por terceros | Se muestran como texto en Flutter y se escapan al serializar JSON | Bajo. Hay test: *«caracteres especiales en etiquetas no rompen el JSON»* |
| Íconos Base64 | Controlados por terceros | `base64Decode` en `try/catch`; `Image.memory` con `errorBuilder` | Bajo |
| Resultados BLE | No confiables | Se descartan entradas sin `address` `String` no vacía | Bajo. Hay test |
| Archivo de backup | **No confiable** — lo elige el usuario | Límite de 20 MB, UTF-8, JSON válido, `rootcauseBackup` numérico | **Ver §7** |
| `rootcause-config.json` | Escrito por la app | Tipos y `viewMode` validados; **rangos NO revalidados** | R-07 |
| Historial en disco | Escrito por la app | Línea corrupta ignorada; cadena verificable | Bajo |
| Texto para el PDF | Interno + etiquetas de apps | Escape de `(`, `)`, `\`; conversión a WinAnsi | Bajo. Hay test |

**Riesgos de inyección: ninguno aplicable.** No hay SQL, ni comandos de
shell, ni `eval`, ni plantillas HTML, ni deserialización de objetos. El
único formato que se deserializa es JSON, con `jsonDecode` y comprobación de
tipos posterior.

## 7. Restauración de backup: la entrada de mayor confianza depositada

Es el único punto donde el sistema **acepta un archivo elegido por el
usuario y escribe con él en su propio sandbox**.

Controles presentes:

- Límite de 20 MB en la lectura nativa.
- Decodificación UTF-8; si falla, `null`.
- `jsonDecode` en `try/catch` de `FormatException`.
- Comprobación de que el resultado es un `Map` con `rootcauseBackup`
  numérico.
- **Solo se escriben cinco rutas fijas y conocidas**, tomadas del mapa
  interno `_files`. El nombre del archivo destino **nunca** proviene del
  contenido del backup → no hay *path traversal* posible.
- Se valida **antes** de tocar disco.

Riesgos residuales:

| Riesgo | Severidad | Comentario |
|---|---|---|
| Un backup manipulado puede inyectar un historial falso | Media | La cadena SHA-256 lo detectaría solo si el atacante no recalculó los hashes; con el algoritmo público, puede recalcularlos |
| Un backup manipulado puede fijar umbrales absurdos | Baja | Se corrige en la UI |
| Restauración parcial si falla a mitad | Baja | No hay atomicidad entre los cinco archivos |
| No se valida que `history` sea JSON Lines válido | Baja | Las líneas corruptas se ignoran al leer |

> **Matiz importante sobre la cadena de integridad.** Protege contra
> **manipulación accidental o descuidada** de la evidencia y demuestra que
> una copia no fue alterada tras extraerse. **No** es un mecanismo
> anti-falsificación: no hay clave secreta ni firma, así que quien controle
> el archivo puede reconstruir una cadena coherente. El repositorio lo
> describe correctamente como «evidencia verificable», no como «evidencia
> irrefutable».

## 8. Cifrado

| Elemento | Cifrado | Comentario |
|---|---|---|
| Datos en reposo | ❌ Propio · ✅ Heredado | Se apoya en el cifrado de disco del dispositivo (obligatorio en Android moderno) |
| Backup exportado | ❌ | JSON en claro con el historial completo |
| Informe PDF | ❌ | Sin contraseña |
| Datos en tránsito | N/A | No hay tránsito |
| Hashing | ✅ SHA-256 | Solo integridad, sin clave |
| Firma del APK | ✅ | RSA 4096 (efímera) o keystore permanente |

**No se usa criptografía para confidencialidad en ningún punto.** Es
coherente con el modelo (todo local, cifrado por el dispositivo), pero
implica que un backup exportado a Descargas o compartido por mensajería
queda expuesto según lo permita el destino.

## 9. Gestión de secretos

| Aspecto | Estado |
|---|---|
| Secretos en el código | **Ninguno** — verificado por búsqueda de patrones |
| Secretos en el historial de Git | `Requiere validación` — no se auditó el histórico completo en este análisis |
| `.gitignore` | ✅ Excluye `*.jks`, `*.keystore`, `keystore.properties`, `key.properties`, `local.properties` |
| Secretos de CI | ✅ En GitHub Secrets; nunca impresos |
| Fallback sin secretos | ✅ Keystore efímero + `::warning::` explícito |
| Contraseña efímera | ✅ `openssl rand -hex 24`, solo en `$GITHUB_ENV` del job |
| Rotación | `No documentado en el repositorio` |

> **Recomendación de auditoría (no ejecutada aquí):** correr `gitleaks` o
> equivalente sobre el histórico completo para descartar un secreto
> commiteado y luego eliminado. Es la única comprobación de esta sección que
> el análisis estático no cubre.

## 10. Registro y auditoría

| Mecanismo | Qué registra | Dónde | Retención |
|---|---|---|---|
| `CrashLog` | Errores no capturados de la UI, con stack trace | `rootcause-crashlog.txt` (sandbox) | 20 entradas |
| Historial sellado | Cada captura con su veredicto y evidencia | `rootcause-history.jsonl` | 500 capturas |
| `ChainReport` | Estado de integridad del historial | En memoria; se imprime en el PDF | — |

**Nunca se envía nada.** El usuario decide si comparte el crashlog desde la
pestaña Acerca.

Huecos de registro observados:

- Los `catch (_: Throwable)` de la capa nativa son **silenciosos**: un
  colector que falla sistemáticamente en un fabricante concreto no deja
  ningún rastro. Riesgo R-05.
- No se registra cuándo se concede o revoca un permiso, ni cuándo se
  restaura un backup.

## 11. Superficie de ataque

### 11.1 Superficie expuesta a otras aplicaciones

| Componente | `exported` | Comentario |
|---|---|---|
| `MainActivity` | `true` | Necesario: es el *launcher*. Sin `intent-filter` adicional |
| `FileProvider` | **`false`** | ✅ Correcto; solo concede URIs puntuales con `FLAG_GRANT_READ_URI_PERMISSION` |
| `RootCauseWidgetProvider` | **`false`** | ✅ Correcto |
| `InitializationProvider` | **`false`** | ✅ De AndroidX |
| Servicios | Ninguno | ✅ No hay servicios propios |
| *Broadcast receivers* dinámicos | Solo `registerReceiver(null, ACTION_BATTERY_CHANGED)` | ✅ Lectura de *sticky broadcast*, no registra receptor |
| *Deep links* | Ninguno | ✅ |
| Esquemas de URL propios | Ninguno | ✅ |

`file_paths.xml` limita el `FileProvider` a `<files-path name="rootcause_docs" path="." />`:
**nada fuera del directorio de archivos de la app es compartible por esa
vía**.

### 11.2 Superficie de entrada

| Vector | Presente | Control |
|---|---|---|
| Red entrante | ❌ | No hay `INTERNET` ni servicios |
| IPC exportado | ❌ | Ver tabla anterior |
| Intents entrantes | Solo `MAIN`/`LAUNCHER` | — |
| Archivos elegidos por el usuario | ✅ | §7 |
| Datos de otras apps | ✅ (lectura de metadatos) | Solo lectura vía `PackageManager` |
| Radio BLE | ✅ | Solo lectura de anuncios; **no se conecta a nada** |
| Reflexión | ✅ `android.os.SystemProperties` | Lectura, con `catch (Throwable)` |

### 11.3 Subida de archivos

**No aplica en sentido estricto**: no hay servidor. La única «subida» es
`pickAndReadFile`, cubierta en §7.

### 11.4 CORS y CSRF

**No aplican.** No hay navegador embebido (`WebView`), ni formularios web,
ni peticiones HTTP.

## 12. Dependencias y cadena de suministro

| Aspecto | Estado |
|---|---|
| Dependencias de producción de pub.dev | **Cero** |
| Dependencias de desarrollo | `flutter_lints ^6.0.0` (+ SDK) |
| Dependencias nativas Android | 2: `androidx.core-ktx:1.15.0`, `androidx.work-runtime-ktx:2.10.0` |
| Dependencias de test JVM | `junit:4.13.2`, `kotlin-test-junit:2.3.20` (no entran en el APK) |
| Lockfile | ✅ `pubspec.lock` versionado |
| Versiones pinneadas | ✅ Todas exactas en Gradle |
| *Actions* de CI | ✅ **Pinneadas a commit SHA**, no a tags móviles |
| Instalación de Flutter en CI | ✅ Clon del tag exacto, **sin action de terceros** |
| Escaneo automático de vulnerabilidades | ❌ No hay Dependabot, `osv-scanner` ni equivalente |
| Verificación de firma de dependencias | ❌ No configurada |

**Valoración.** La superficie de terceros es excepcionalmente pequeña: no
hay riesgo realista de un ataque tipo *typosquatting* en pub.dev porque no
se instala nada de pub.dev en producción. Las tres dependencias nativas son
de AndroidX (Google) con versión exacta.

**Vulnerabilidades potenciales no verificadas:** no se consultó ninguna base
de CVE en este análisis. `androidx.work:2.10.0` y `androidx.core-ktx:1.15.0`
`Requieren validación` contra OSV/GHSA si el auditor lo necesita.

## 13. Protección de datos personales

| Principio | Cumplimiento |
|---|---|
| **Minimización** | ✅ Alta. `NearbyStore` guarda solo el **día** de cada avistamiento, no la hora. `iconBase64` se omite del export. Las apps de sistema y la propia RootCause se excluyen |
| **Limitación de finalidad** | ✅ Todo lo recogido se usa exclusivamente para el diagnóstico local |
| **Consentimiento** | ✅ Las tres funciones sensibles (BLE, histórico BLE, acceso de uso) son opt-in explícito y están apagadas por defecto |
| **Derecho de acceso** | ✅ Export JSON y backup completos |
| **Derecho de supresión** | ✅ «Borrar evidencia» elimina toda la evidencia, incluida la línea base de uso (R-01 corregido) |
| **Derecho de portabilidad** | ✅ El backup incluye la configuración y toda la evidencia |
| **Transferencia a terceros** | ✅ Ninguna. Técnicamente imposible sin `INTERNET` |
| **Transparencia** | ✅ Política de privacidad propia, introducción de primera vez y notas de honestidad en la UI |

> El dato más sensible que maneja el sistema es la **lista completa de apps
> instaladas con su uso**, que puede revelar creencias, estado de salud,
> orientación, afiliación política o situación económica. Que nunca salga del
> dispositivo es lo que hace la recogida proporcional.

## 14. Controles implementados

| # | Control | Evidencia |
|---|---|---|
| C-01 | Sin permiso `INTERNET` en release | `AndroidManifest.xml` |
| C-02 | Verificación automatizada del anterior sobre el manifiesto fusionado | `check-no-internet.sh` en `ci.yml` |
| C-03 | Cadena de integridad SHA-256 del historial | `HistoryStore` + 4 tests |
| C-04 | Validación defensiva de todo lo que cruza el canal | `models.dart` + 8 tests |
| C-05 | Aislamiento por sección en el colector nativo | `AndroidCollectors.safe { }` |
| C-06 | Permisos sensibles opt-in y apagados por defecto | `AppConfig` + manifiesto |
| C-07 | `neverForLocation` en `BLUETOOTH_SCAN` | `AndroidManifest.xml` |
| C-08 | `maxSdkVersion="30"` en permisos legados | Ídem |
| C-09 | `FileProvider` no exportado y limitado a `files-path` | `AndroidManifest.xml`, `file_paths.xml` |
| C-10 | Widget y receivers no exportados | `AndroidManifest.xml` |
| C-11 | Validación previa a escribir en `restoreBackup` | `evidence_service.dart` |
| C-12 | Rutas de destino fijas al restaurar (sin *path traversal*) | Ídem |
| C-13 | Límite de 20 MB al leer un archivo elegido | `MainActivity` |
| C-14 | *Actions* de CI pinneadas a SHA | Los 4 workflows |
| C-15 | Permisos mínimos por workflow | Ídem |
| C-16 | Tests como puerta previa al release | `release-android.yml` |
| C-17 | Coherencia tag ↔ `pubspec.yaml` verificada | Ídem |
| C-18 | `SHA256SUMS.txt` publicado con cada release | Ídem |
| C-19 | Secretos fuera del repositorio + `.gitignore` de keystores | `.gitignore` |
| C-20 | Registro de errores **local**, nunca enviado | `crash_log.dart` |
| C-21 | Confirmación explícita antes de borrar evidencia | `_wipe` |
| C-22 | R8 conserva WorkManager (previene el crash de v0.2.0) | `proguard-rules.pro` |
| C-23 | Política de divulgación responsable publicada | `SECURITY.md` |
| C-24 | Lectura, no intervención: la app nunca actúa por el usuario | `openSystemScreen` |

## 15. Controles ausentes o no comprobados

| # | Control | Estado | Severidad | Comentario |
|---|---|---|---|---|
| A-01 | Escaneo de dependencias (Dependabot / OSV) | Ausente | Baja | La superficie es mínima, pero AndroidX evoluciona |
| A-02 | Escaneo de secretos en el histórico (gitleaks) | No comprobado | Media | Recomendado antes de una auditoría formal |
| A-03 | SAST específico (más allá de `flutter analyze`) | Ausente | Baja | El analizador cubre lo esencial en Dart; **no hay lint de Kotlin** (`detekt`/`ktlint`) |
| A-04 | Cifrado del backup exportado | Ausente | Media | Un JSON con el historial completo viaja en claro |
| A-05 | Bloqueo de la app (PIN/biometría) | Ausente | Media | Quien desbloquee el teléfono ve toda la evidencia |
| A-06 | Declaración explícita de `android:allowBackup` | Ausente | **Media** | Sin declararlo aplica el default de la plataforma; para una app cuya premisa es «nada sale del dispositivo», conviene fijarlo explícitamente |
| A-07 | Firma reproducible / *build attestation* | Ausente | Baja | El `SHA256SUMS.txt` da integridad, no procedencia |
| A-08 | Rotación documentada de la clave de firma | Ausente | Baja | Ver [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md) |
| A-09 | Tests de la capa nativa iOS | Ausente | Media | Solo se valida por compilación |
| A-10 | Ejecución del guardián `check-no-internet.sh` en este análisis | No ejecutado | — | Requiere build de release |
| A-11 | `SECURITY.md` desactualizado | ✅ **Corregido** | — | Declaraba soporte para «0.1.x»; ahora dice `0.8.x` y enuncia la política |
| A-12 | Verificación de integridad de la propia app en tiempo de ejecución | Ausente | Baja | Un APK modificado no se autodetecta |

## 16. Resumen para un auditor con prisa

**Lo que está muy bien resuelto:**

- La ausencia de red no es una promesa: es una restricción del SO,
  **verificada automáticamente en cada build sobre el artefacto que se
  instala**, con un guardián que falla si no pudo revisar nada.
- La superficie de terceros es prácticamente nula (cero dependencias de
  pub.dev en producción, dos de AndroidX, *actions* pinneadas a SHA).
- La superficie IPC está correctamente cerrada: ningún componente exportado
  salvo el *launcher*.
- Los permisos sensibles son opt-in real y están apagados por defecto, con
  `neverForLocation` y `maxSdkVersion` donde corresponde.
- Toda entrada externa se valida; no hay ninguna clase de inyección
  aplicable.

**Lo que merece atención:**

1. El backup exportado es un JSON en claro con la lista completa de apps y
   su uso (A-04).
2. `android:allowBackup` no se declara explícitamente (A-06).
3. La capa nativa iOS no tiene ninguna prueba (A-09).
4. No se auditó el histórico de Git en busca de secretos (A-02).

**Ya corregidos** en el commit que publica esta documentación: la línea
base de uso sobrevivía a «Borrar evidencia» y faltaba en el backup (R-01,
que afectaba al derecho de supresión), y `SECURITY.md` declaraba soporte
para una versión que ya no existe (R-12, antes A-11).

Ninguno de los puntos abiertos es una vulnerabilidad explotable remotamente
—algo coherente con una aplicación sin superficie de red—, pero los dos
primeros tienen implicación directa sobre la privacidad, que es la promesa
central del producto.

---

**Anterior:** [10 · Configuración](10-configuration.md) ·
**Siguiente:** [12 · Pruebas y calidad](12-testing-and-quality.md)
