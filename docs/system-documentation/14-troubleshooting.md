# 14 · Solución de problemas

> Guía práctica: síntoma → causa posible → diagnóstico → solución → riesgo.
> Complementa [`docs/TROUBLESHOOTING.md`](../TROUBLESHOOTING.md), que está
> orientado al usuario final; aquí se cubre también desarrollo, CI y release.

## Cómo usar esta guía

Cada entrada indica **el riesgo de aplicar la solución**. Presta atención a
las marcadas ⚠️: pueden hacerte perder el historial del dispositivo.

---

## 1. Instalación de la app (usuario final)

### 1.1 «App no instalada» al abrir el APK

| | |
|---|---|
| **Causa** | ABI incorrecta, firma distinta a la ya instalada, o espacio insuficiente |
| **Diagnóstico** | `adb shell getprop ro.product.cpu.abi` · comprobar si ya hay una versión instalada |
| **Solución** | Usar el APK **universal**; si el problema persiste, desinstalar la versión previa |
| **Módulos** | — |
| **Riesgo** | ⚠️ Desinstalar **borra el sandbox**: se pierden historial, baselines y configuración. Haz un backup antes (Configuración → Evidencia) |

### 1.2 Android bloquea la instalación

| | |
|---|---|
| **Causa** | «Orígenes desconocidos» no autorizado para el navegador o gestor de archivos |
| **Diagnóstico** | El sistema muestra el diálogo de bloqueo |
| **Solución** | Autorizar la instalación para esa app concreta cuando el sistema lo pida |
| **Riesgo** | Bajo. Es el comportamiento normal para apps fuera de la tienda |

### 1.3 No sé qué APK descargar

| | |
|---|---|
| **Solución** | `arm64-v8a` para teléfonos de 2017 en adelante (99 % de los casos); `armeabi-v7a` para 32 bits antiguos; `universal` si hay dudas o es un emulador |
| **Comando** | `adb shell getprop ro.product.cpu.abi` |
| **Guía completa** | [`docs/TROUBLESHOOTING.md`](../TROUBLESHOOTING.md#cuál-apk-descargo-guía-completa) |

### 1.4 Quiero verificar que el APK no fue manipulado

```bash
sha256sum RootCause-Mobile-Inspector-0.8.0-android-arm64-v8a.apk
```

```powershell
Get-FileHash .\RootCause-Mobile-Inspector-0.8.0-android-arm64-v8a.apk -Algorithm SHA256
```

Debe coincidir con la línea correspondiente de `SHA256SUMS.txt` del release.

---

## 2. Uso de la app

### 2.1 La pestaña Apps dice «no disponible»

| | |
|---|---|
| **Causa** | Estás en iOS. `appsAuditSupported = false` |
| **Diagnóstico** | Pestaña Dispositivo → el fabricante es Apple |
| **Solución** | Ninguna: iOS no permite listar apps instaladas. Es un límite del SO, no un fallo |
| **Módulos** | `IosCollectors.device()`, `AppsScreen` |
| **Riesgo** | — |

### 2.2 No veo tiempo en pantalla ni datos por app

| | |
|---|---|
| **Causa** | Falta el **acceso de uso**, un permiso especial que solo concede el usuario |
| **Diagnóstico** | Pestaña Apps → aparece el aviso y el botón «Conceder» |
| **Solución** | Pulsar «Conceder» (abre Ajustes → Acceso de uso) y activar RootCause |
| **Módulos** | `AndroidCollectors.usageAccessGranted`, `openSystemScreen('usage-access')` |
| **Riesgo** | Bajo. Se puede revocar en cualquier momento |

### 2.3 La regla de consumo anómalo nunca se dispara

| | |
|---|---|
| **Causa** | Faltan **muestras independientes**: hacen falta al menos 3 anteriores a las últimas 24 h |
| **Diagnóstico** | Instalación reciente, o acceso de uso concedido hace poco |
| **Solución** | Esperar. Con auto-captura activa, la referencia se forma en 24–48 h |
| **Módulos** | `UsageBaselineStore._detect` (`minBaselineSamples`, `baselineLag`) |
| **Riesgo** | Ninguno. El silencio es deliberado: *un teléfono recién instalado no acusa a nadie* |

### 2.4 La captura en segundo plano no se ejecuta

| | |
|---|---|
| **Causa** | (a) «Solo cargando» activo y el teléfono desconectado; (b) optimización de batería del fabricante; (c) aún no pasaron 15 min |
| **Diagnóstico** | `adb shell dumpsys jobscheduler \| grep -i rootcause` |
| **Solución** | Desactivar «solo cargando», o excluir RootCause de la optimización de batería en Ajustes |
| **Módulos** | `BackgroundCapture.configure`, `AppConfig.backgroundChargingOnly` |
| **Riesgo** | Bajo. Sin «solo cargando» aumenta el consumo de batería |

### 2.5 No llega la notificación de crítico

| | |
|---|---|
| **Causa** | (a) `POST_NOTIFICATIONS` denegado; (b) `notifyCritical` desactivado; (c) la captura anterior **ya era crítica** |
| **Diagnóstico** | Ajustes del sistema → Notificaciones → RootCause |
| **Solución** | Conceder el permiso y activar la opción |
| **Módulos** | `NotificationHelper`, `CaptureService.wentCritical` |
| **Riesgo** | — |
| **Nota** | (c) **no es un fallo**: la alerta avisa solo en la **transición** a crítico, para no repetirse cada 15 minutos |

### 2.6 El escaneo Bluetooth no encuentra nada

| | |
|---|---|
| **Causa** | Bluetooth apagado, permiso denegado, o realmente no hay dispositivos anunciando |
| **Diagnóstico** | La pantalla distingue los tres estados: `denied`, `unsupported`, o lista vacía |
| **Solución** | Activar Bluetooth y conceder el permiso al pulsar «Escanear» |
| **Módulos** | `CollectorsChannel.bleScan`, `NearbyStatus` |
| **Riesgo** | — |

### 2.7 El mismo aparato aparece varias veces en Cercanía

| | |
|---|---|
| **Causa** | **MAC aleatorizada**: los dispositivos BLE modernos rotan su dirección |
| **Solución** | Ninguna. Es un límite del protocolo, declarado en la propia pantalla |
| **Módulos** | `NearbySession` |
| **Riesgo** | — |

### 2.8 El widget muestra «Sin capturas»

| | |
|---|---|
| **Causa** | El historial está vacío (primera instalación, o se borró la evidencia) |
| **Diagnóstico** | Abrir la app y pulsar ↻ |
| **Solución** | Tomar una captura; el widget se refresca al terminar |
| **Módulos** | `RootCauseWidgetProvider.lastCapture` |
| **Riesgo** | — |

### 2.9 El informe PDF dice que la cadena está alterada

| | |
|---|---|
| **Causa** | (a) Una línea del historial se editó o corrompió; (b) se restauró un backup manipulado; (c) escritura interrumpida |
| **Diagnóstico** | El informe imprime `ChainReport`: total, selladas e íntegra |
| **Solución** | Si no reconoces la causa, trátalo como un indicio. Para volver a partir de cero: «Borrar evidencia» |
| **Módulos** | `HistoryStore.verifyChain` |
| **Riesgo** | ⚠️ Borrar evidencia elimina el historial de forma **irreversible** |

### 2.10 La app muestra todo en cero

| | |
|---|---|
| **Causa** | El colector nativo falló en ese dispositivo y degradó a valores neutros |
| **Diagnóstico** | Pestaña Acerca → registro de errores; y `adb logcat` en busca de excepciones |
| **Solución** | Compartir el registro de errores en un *issue* del repositorio |
| **Módulos** | `AndroidCollectors.safe { }`, `Snapshot.fromCollectorMap` |
| **Riesgo** | — |
| **Nota** | Es el riesgo R-05: la UI **no distingue** un cero legítimo de un fallo del colector |

### 2.11 Cambié un umbral y el veredicto no cambió

| | |
|---|---|
| **Causa** | El nuevo umbral no cruza el valor actual, o la relación warning/crítico está invertida |
| **Diagnóstico** | Comparar el porcentaje mostrado con el umbral configurado |
| **Solución** | Restaurar predeterminados desde Configuración |
| **Módulos** | `_updateConfig` (reevalúa **sin** recapturar), `AppConfig.thresholds` |
| **Riesgo** | Bajo |

---

## 3. Entorno de desarrollo

### 3.1 `flutter: command not found`

| | |
|---|---|
| **Solución** | Añadir `<flutter>/bin` al `PATH` y reabrir la terminal |
| **Comando** | `flutter doctor` |
| **Riesgo** | — |

### 3.2 `dart format` pasa en local pero falla en CI

| | |
|---|---|
| **Causa** | Versión de Flutter distinta de **3.44.6**: el formateador cambia entre releases |
| **Diagnóstico** | `flutter --version` frente a `grep FLUTTER_VERSION .github/workflows/ci.yml` |
| **Solución** | Usar exactamente la versión de CI y reformatear |
| **Comando** | `dart format lib test` |
| **Riesgo** | Bajo. El diff puede ser amplio |

### 3.3 `flutter.sdk not set in local.properties`

| | |
|---|---|
| **Causa** | Se invocó Gradle antes de cualquier build de Flutter |
| **Diagnóstico** | `android/local.properties` no existe (está en `.gitignore`) |
| **Solución** | Ejecutar primero `flutter build apk --release` |
| **Módulos** | `android/settings.gradle.kts` |
| **Riesgo** | — |

### 3.4 `./gradlew: No such file or directory`

Misma causa y misma solución que 3.3: el *wrapper* también lo inyecta
`flutter build`. Está documentado en `ci.yml` como *«verificado, no
supuesto»*.

### 3.5 El build de Gradle se queda sin memoria

| | |
|---|---|
| **Causa** | `org.gradle.jvmargs` reducido, o poca RAM disponible |
| **Diagnóstico** | `OutOfMemoryError` o `HeapDumpOnOutOfMemoryError` en la salida |
| **Solución** | Mantener `-Xmx8G` en `android/gradle.properties`; cerrar otros procesos |
| **Riesgo** | Bajo |

### 3.6 `flutter build ios` falla fuera de macOS

Xcode solo existe en macOS. Compilar iOS en macOS, o dejarlo al job
`build-ios` de la CI.

### 3.7 El emulador no aparece en `flutter devices`

```bash
adb devices
```

```bash
adb kill-server && adb start-server
```

Si no hay AVD creado: Android Studio → Device Manager → Create Virtual
Device. Alternativa completa en Windows:

```powershell
.\scripts\emulador.ps1
```

---

## 4. Pruebas

### 4.1 Un test de widget falla con `MissingPluginException`

| | |
|---|---|
| **Causa** | Se está invocando un método del canal que el test no puede resolver |
| **Diagnóstico** | Todos los métodos de `PlatformCollectors` capturan esa excepción; si escapa, es que se llamó al canal fuera de esa clase |
| **Solución** | Encapsular la llamada en `PlatformCollectors` con su degradación |
| **Módulos** | `lib/platform/collectors.dart` |
| **Riesgo** | — |

### 4.2 Un test del motor falla tras cambiar un umbral por defecto

| | |
|---|---|
| **Causa** | Los tests fijan escenarios contra los umbrales por defecto de `RuleThresholds` |
| **Solución** | Pasar umbrales explícitos en el test, en vez de cambiar el default |
| **Módulos** | `RuleThresholds`, `test/helpers.dart` |
| **Riesgo** | ⚠️ Cambiar un default altera el comportamiento de **todas** las instalaciones nuevas |

### 4.3 `gradlew :app:testDebugUnitTest` no encuentra la tarea

Ejecutar antes un `flutter build` (ver 3.3) y comprobar que
`android/app/build.gradle.kts` conserva el bloque
`sourceSets { getByName("test") { java.srcDirs("src/test/kotlin") } }`.

### 4.4 El test de integración no arranca

Requiere dispositivo o emulador conectado y visible en `flutter devices`.
En CI, además, KVM habilitado.

---

## 5. Integración continua

### 5.1 El job `build-android` falla en `check-no-internet.sh`

| | |
|---|---|
| **Causa (exit 1)** | **Alguna dependencia introdujo `android.permission.INTERNET`** en el manifiesto fusionado |
| **Causa (exit 2)** | No había manifiesto fusionado que revisar |
| **Diagnóstico** | El script imprime la ruta de cada manifiesto revisado y la línea infractora |
| **Solución (exit 1)** | Quitar la dependencia, o excluir el permiso con `tools:node="remove"` en el manifiesto principal |
| **Solución (exit 2)** | Compilar release antes de ejecutarlo |
| **Módulos** | `scripts/check-no-internet.sh` |
| **Riesgo** | ⚠️ **No silencies este chequeo.** Es el único control que sostiene el claim central del producto |

### 5.2 El job de integración expira

| | |
|---|---|
| **Causas históricas** | `cmdline-tools` fuera del `PATH`; KVM no habilitado; `avdmanager` colgado en un prompt **saliendo con código 0**; `adb wait-for-device` sin límite |
| **Diagnóstico** | El paso `Diagnóstico si falla` vuelca `adb logcat -d -t 500` |
| **Solución** | Las cuatro causas ya tienen mitigación en el workflow; si reaparecen, revisar los `::error::` explícitos |
| **Riesgo** | Bajo: no bloquea PRs |

### 5.3 El release falla en «Verificar coherencia tag ↔ pubspec.yaml»

| | |
|---|---|
| **Causa** | El tag no coincide con la versión de `pubspec.yaml` |
| **Solución** | Borrar el tag, corregir la versión y volver a etiquetar |
| **Comando** | `git tag -d v0.9.0 && git push --delete origin v0.9.0` |
| **Riesgo** | ⚠️ Borrar un tag ya publicado confunde a quien lo hubiera clonado |

### 5.4 El release avisa `ephemeral-ci-key`

| | |
|---|---|
| **Causa** | Los secretos de firma no están configurados |
| **Consecuencia** | El APK es instalable, pero **la firma cambia entre releases**: actualizar sobre una instalación previa fallará |
| **Solución** | Configurar los cuatro secretos en GitHub |
| **Módulos** | `release-android.yml`, `android/app/build.gradle.kts` |
| **Riesgo** | ⚠️ Cambiar de clave efímera a permanente **también** obliga a desinstalar |

### 5.5 Un release salió firmado en debug

| | |
|---|---|
| **Causa** | `ANDROID_KEYSTORE_PATH` no estaba definida en el build |
| **Diagnóstico** | `apksigner verify --print-certs <apk>` — el CN sería «Android Debug» |
| **Solución** | Volver a compilar con las variables exportadas |
| **Riesgo** | ⚠️ Un APK firmado en debug **no debe publicarse** |

---

## 6. Documentación y PDF

### 6.1 `python scripts/docs_to_pdf.py` sale con código 2

| | |
|---|---|
| **Causa** | Falta `reportlab` |
| **Solución** | `pip install reportlab` |

### 6.2 Los diagramas salen como bloques de código

| | |
|---|---|
| **Causa** | `mmdc` no está instalado o falló |
| **Diagnóstico** | `python scripts/docs_to_pdf.py --check` lo indica |
| **Solución** | `npm install -g @mermaid-js/mermaid-cli` |
| **Riesgo** | Ninguno. El script lo avisa; no lo oculta |

### 6.3 Los símbolos salen como cuadros negros

| | |
|---|---|
| **Causa** | No se encontró DejaVu Sans y se degradó a Helvetica |
| **Diagnóstico** | `--check` muestra qué fuente se usará y avisa |
| **Solución** | Instalar `fonts-dejavu` (Linux), o `pip install matplotlib` (trae una copia embebida) |

### 6.4 Un diagrama sale ilegible

| | |
|---|---|
| **Causa** | El diagrama es mucho más alto que ancho: al ajustarlo al alto de página, el texto queda diminuto |
| **Diagnóstico** | Suele ocurrir con `flowchart LR` y varios *subgraphs* **desconectados**: Mermaid los apila en columna |
| **Solución** | Reestructurar el diagrama para que sea ancho (conectar los bloques a un nodo común, o usar `TB` con filas) |
| **Riesgo** | Ninguno: es un cambio en el Markdown |

### 6.5 Un diagrama no refleja el cambio que hice

El renderizado se **cachea por hash** en `assets/diagrams/`. Si el contenido
cambió, el hash cambia y se regenera. Para forzarlo por completo:

```bash
rm -rf docs/system-documentation/assets/diagrams
```

---

## 7. Comandos de diagnóstico rápido

```bash
flutter doctor -v
```

```bash
flutter devices
```

```bash
adb logcat -s flutter:V AndroidRuntime:E
```

```bash
adb shell dumpsys package com.rootcause.mobileinspector | grep -i permission
```

```bash
adb shell run-as com.rootcause.mobileinspector ls -l files/
```

```bash
adb shell getprop ro.product.cpu.abi
```

```bash
bash scripts/check-no-internet.sh
```

```bash
python scripts/docs_to_pdf.py --check
```

> `run-as` solo funciona con builds **debuggables**. En un APK de release
> firmado, el sandbox no es accesible por `adb` — que es exactamente lo que
> se espera de él.

---

## 8. Cuándo NO es un problema

Situaciones que parecen fallos y son comportamiento deliberado:

| Parece un fallo | Es el diseño |
|---|---|
| La app no pide permisos al instalar | Todos los sensibles son opt-in, al activar lo que los usa |
| No hay pantalla de error nunca | Todo degrada a valores neutros: la app no se cae por el nativo |
| La regla de tendencia «no funciona» | Necesita ≥ 4 puntos dentro de una ventana de 6 h |
| Una app nueva deja de reportarse | El hallazgo es **transitorio**: el baseline la absorbe |
| El parche de seguridad no genera hallazgo en iOS | iOS reporta una versión, no una fecha → la regla se omite |
| Cercanía no guarda nada | El histórico es opt-in y está apagado por defecto |
| La app no avisa dos veces de lo mismo | La alerta suena en la **transición** a crítico |
| No hay actualización automática | Sin `INTERNET` no puede haberla |
| No hay cuenta ni registro | No hay servidor |

---

**Anterior:** [13 · Despliegue y operación](13-deployment-and-operations.md) ·
**Siguiente:** [15 · Riesgos y deuda técnica](15-risks-and-technical-debt.md)
