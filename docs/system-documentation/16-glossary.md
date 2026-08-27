# 16 · Glosario

> Definiciones pensadas para que las entienda alguien sin formación técnica.
> Cuando un término tiene un significado **específico dentro de este
> proyecto**, se indica aparte del significado general.

---

## A

**Acceso de uso** *(usage access)* — Permiso especial de Android que permite
a una app saber cuánto tiempo has usado cada aplicación y cuántos datos
consumió. **Solo tú puedes concederlo**, entrando a Ajustes; una app no
puede autoconcedérselo. Sin él, RootCause muestra `-1` (no disponible) y las
reglas de comportamiento se omiten.

**ABI** *(Application Binary Interface)* — La «forma» del procesador de tu
teléfono. `arm64-v8a` = 64 bits moderno (2017 en adelante), `armeabi-v7a` =
32 bits antiguo, `x86_64` = emuladores en PC. El APK debe coincidir.

**Anomalía de consumo** — *En este proyecto:* que una app gaste al menos
**tres veces** más datos o tiempo de pantalla que su propia costumbre
histórica, superando además un mínimo absoluto (50 MB de datos, 30 minutos
de pantalla). No se compara con otras apps: cada una consigo misma.

**APK** — El archivo instalable de una app en Android, equivalente a un
`.exe` en Windows.

**AVD** *(Android Virtual Device)* — Un teléfono Android simulado dentro del
ordenador. Sirve para probar la app sin tener un móvil a mano.

---

## B

**Baseline** *(línea base)* — La «foto de referencia» de lo normal.
RootCause guarda dos:

- **Baseline de apps**: qué aplicaciones había la última vez. Sirve para
  detectar instalaciones nuevas.
- **Línea base de uso**: cuánto consumía cada app habitualmente. Sirve para
  detectar que hoy consume mucho más.

**BLE** *(Bluetooth Low Energy)* — La versión de bajo consumo de Bluetooth,
la que usan pulseras, auriculares, balizas y también los rastreadores. Los
aparatos BLE se anuncian continuamente; RootCause **escucha** esos anuncios,
sin conectarse a nada.

**Build** — El proceso de convertir el código fuente en una app instalable.
También el archivo resultante.

---

## C

**Cadena de integridad** — *En este proyecto:* cada captura guardada lleva un
sello (un SHA-256) que incluye el sello de la captura anterior. Si alguien
modifica una captura, su sello deja de cuadrar **y** el de todas las
siguientes también. Permite demostrar que la evidencia no fue alterada.

**Captura** *(snapshot)* — La «fotografía» completa del estado del teléfono
en un instante: memoria, almacenamiento, batería, red, apps y dispositivo.
Es la unidad básica del sistema.

**Colector** — La parte del programa que **lee** un dato del sistema
operativo. Hay uno por cada tipo de dato y viven en la parte específica de
cada plataforma (Kotlin en Android, Swift en iOS).

**CI/CD** *(Integración y Entrega Continuas)* — Robots que, cada vez que
alguien cambia el código, lo verifican automáticamente (formato, análisis,
pruebas, compilación) y, cuando toca, publican una versión nueva.

**Crítico** — El nivel rojo del semáforo. Ver *Severidad*.

---

## D

**Dart** — El lenguaje de programación en el que está escrito casi todo
RootCause. Es el lenguaje de Flutter.

**Degradación segura** — *En este proyecto:* el principio de que, si algo
falla o no está disponible, el sistema devuelve un valor neutro y sigue
funcionando, en vez de cerrarse con un error.

**Device admin** *(administrador de dispositivo)* — Un permiso muy potente
de Android que permite a una app bloquear la pantalla, borrar datos o
imponer políticas. Legítimo en apps corporativas; sospechoso en una linterna.

---

## E

**Evidencia** — *En este proyecto:* todo lo que la app guarda para poder
demostrar después qué estaba pasando: historial de capturas, baselines,
registro de errores, exports e informes.

**Export forense** — Un archivo JSON con toda la captura y su veredicto,
pensado para conservarse o compararse. Los identificadores de hallazgo no se
traducen, así que un export en español y otro en francés son comparables.

---

## F

**Flutter** — El marco de trabajo de Google que permite escribir una app una
sola vez y ejecutarla en Android y en iOS.

**Fusionado, manifiesto** — El manifiesto que realmente se instala en el
teléfono, resultado de combinar el de la app con el de cada librería que
usa. RootCause verifica **ese** —no el suyo propio— para demostrar que no
pide permiso de internet.

---

## H

**Hallazgo** *(finding)* — Cada cosa concreta que el motor de reglas detecta,
con su nivel de gravedad, su evidencia y su recomendación. Ejemplo: «Solo
queda 7 % de memoria disponible».

**Headless** *(sin cabeza)* — Un programa que se ejecuta sin mostrar
pantalla. RootCause lo usa para tomar capturas en segundo plano.

---

## I

**Indicio** — *En este proyecto, es una palabra deliberada:* una señal que
**sugiere** algo, sin probarlo. Los indicadores de root, la persistencia de
un Bluetooth cercano o la coincidencia temporal entre un deterioro y una
instalación son indicios, no pruebas. La app lo dice explícitamente cada vez.

---

## J

**Jailbreak** — El equivalente de *root* en iOS: eliminar las restricciones
del fabricante. Ver *Root*.

**JSON** — Un formato de texto para guardar datos estructurados, legible
tanto por máquinas como por personas.

**JSON Lines** *(`.jsonl`)* — Un archivo donde **cada línea** es un JSON
completo e independiente. Así se puede añadir una captura al final sin
reescribir el archivo entero.

---

## K

**Kotlin** — El lenguaje en el que está escrita la parte específica de
Android de RootCause.

---

## L

**Lector de notificaciones** *(notification listener)* — Un permiso de
Android que permite a una app **leer todas tus notificaciones**, incluidos
mensajes y códigos de verificación. Es uno de los tres vectores clásicos de
espionaje que RootCause vigila.

---

## M

**MAC aleatorizada** — Los dispositivos Bluetooth modernos cambian su
identificador cada cierto tiempo, precisamente para que no se les pueda
seguir. El efecto secundario: un mismo aparato puede aparecer varias veces
en la lista de Cercanía.

**Mediana** — El valor del medio de una serie ordenada. RootCause la usa en
vez del promedio porque un solo día extraordinario no la desplaza: si una
app gastó 2, 2, 3 y 700 MB, la mediana sigue siendo 2,5.

**MethodChannel** *(canal de métodos)* — El «teléfono interno» por el que la
parte común de la app (Dart) le pide datos a la parte específica de cada
sistema operativo (Kotlin o Swift).

**Motor de reglas** *(rule engine)* — El componente que mira una captura y
decide qué hallazgos hay y de qué gravedad. Es el cerebro del producto y no
depende del sistema operativo.

---

## O

**Onboarding** *(introducción)* — Las cuatro pantallas que aparecen la
primera vez que abres la app: qué es, qué **no** es, privacidad y elección
de interfaz.

**Opt-in** — Que está apagado por defecto y solo se activa si tú lo pides
expresamente. En RootCause son opt-in: el escaneo Bluetooth, su histórico, la
captura en segundo plano y el acceso de uso.

**Overlay** *(superposición)* — Un permiso que permite a una app dibujar
encima de otras. Útil para burbujas de chat, y también la técnica con la que
se falsifican pantallas de contraseña.

---

## P

**Parche de seguridad** — La fecha de la última vez que el fabricante
corrigió fallos de seguridad conocidos en tu teléfono. Cada mes sin parches
acumula vulnerabilidades **públicas**. RootCause avisa a partir de 180 días
y lo marca como crítico a partir de 365.

**Permiso peligroso** — Categoría oficial de Android para los permisos que
afectan a tu privacidad: cámara, micrófono, ubicación, contactos, SMS,
llamadas, almacenamiento, sensores, calendario. RootCause vigila 32 de ellos.

**Persistencia** — Tiene dos significados distintos:

1. *Guardar datos* de forma que sobrevivan al cierre de la app.
2. *En Cercanía:* que un dispositivo Bluetooth siga apareciendo escaneo tras
   escaneo (al menos 3 veces a lo largo de 10 minutos o más).

**Puntaje de riesgo** — Un número que resume cuánta superficie peligrosa
tiene una app: +1 por cada permiso peligroso, +2 o +3 por señales especiales,
+2 si viene de fuera de una tienda, y +3 o +4 por capacidad de espionaje
activa. A partir de 8 es advertencia; a partir de 12, crítica.

---

## R

**R8** — La herramienta que reduce y ofusca el código al compilar la versión
final de Android. Es la que, mal configurada, causó el fallo de arranque de
la v0.2.0.

**Root** — Obtener control total sobre el sistema Android, saltándose las
protecciones del fabricante. Puede hacerlo el dueño a propósito, o un
atacante. RootCause busca señales de que ocurrió, y las llama **indicios**.

---

## S

**Sandbox** *(caja de arena)* — La carpeta privada de cada app, a la que
ninguna otra puede acceder. Todo lo que RootCause guarda vive ahí, y
desaparece si desinstalas la app.

**Semáforo** — La forma en que la app resume el estado: verde (normal),
amarillo (advertencia), rojo (crítico).

**Servicio de accesibilidad** — Un servicio pensado para personas con
discapacidad, que puede **leer todo lo que aparece en pantalla** y actuar
por ti. Es la capacidad más potente que una app puede tener en Android, y el
vector preferido del *stalkerware*.

**Severidad** — El nivel de gravedad: `normal`, `warning` (advertencia) o
`critical` (crítico). El veredicto global es la severidad **más alta** de
todos los hallazgos.

**SHA-256** — Una función que convierte cualquier texto en una huella de 64
caracteres. Cambiar una sola letra del texto cambia la huella por completo.
Sirve para detectar manipulaciones.

**Sideload** — Instalar una app desde fuera de una tienda conocida: un APK
descargado, un archivo enviado por mensajería, o `adb`. No es
necesariamente malo —así se instala RootCause—, pero es una señal a tener en
cuenta.

**Snapshot** — Ver *Captura*.

**Stalkerware** — Software de espionaje instalado en el teléfono de alguien,
normalmente por una persona de su entorno, para vigilarlo. Suele apoyarse en
los tres permisos que RootCause resalta en rojo: accesibilidad, lector de
notificaciones y administrador de dispositivo.

**Superficie de permisos** — El conjunto de permisos que una app pide.
RootCause distingue entre los que **pidió** y los que realmente le
**concediste**: la diferencia entre lo que una app querría poder hacer y lo
que puede hacer ahora mismo.

**Swift** — El lenguaje en el que está escrita la parte específica de iOS.

---

## T

**Telemetría** — Datos que una app envía a sus creadores sobre cómo la usas.
RootCause tiene **cero**: no puede enviarlos porque no tiene permiso de
internet.

**Tendencia** — *En este proyecto:* que la memoria disponible o el espacio
libre lleven **cayendo de forma sostenida** a lo largo de varias capturas
recientes, aunque todavía no hayan cruzado ningún umbral. Es el indicio
temprano por excelencia.

**Transición a crítico** — El momento en que el veredicto pasa a rojo
**desde otro color**. La alerta suena en la transición, no mientras el estado
se mantiene: así avisa una vez en vez de cada quince minutos.

---

## U

**Umbral** — El valor a partir del cual una medida se considera problemática
(por ejemplo, menos del 20 % de memoria). En RootCause los umbrales
principales son **modificables** desde Configuración.

---

## V

**Veredicto** — El resultado de evaluar una captura: color del semáforo,
puntaje acumulado y lista de hallazgos que lo sustentan.

**Verified boot** — Un mecanismo de Android que comprueba, al arrancar, que
el sistema no fue modificado. Si el estado no es «verde», es un indicio de
que sí lo fue.

**VPN** — Una conexión que hace pasar todo tu tráfico por un servidor
intermedio. Puede ser algo que instalaste tú (privacidad, trabajo) o algo que
instaló otra persona (para ver lo que haces). RootCause solo informa de si
hay una activa.

---

## W

**Widget** — Tiene dos significados:

1. *En la pantalla de inicio:* el recuadro pequeño que muestra el semáforo
   sin abrir la app.
2. *En Flutter:* cada pieza de la interfaz. Un botón es un widget, y una
   pantalla entera también.

**WorkManager** — El componente de Android que ejecuta tareas periódicas
aunque la app esté cerrada. Impone un mínimo de **15 minutos** entre
ejecuciones; RootCause lo documenta en vez de prometer algo que el sistema
no permite.

---

## Estados y valores especiales

| Valor | Dónde aparece | Qué significa |
|---|---|---|
| `-1` | Tiempo de pantalla, datos, temperatura | **No disponible**. Nunca significa «cero» |
| `""` (vacío) | Capa del fabricante, ícono | No disponible; la app omite esa fila |
| `"?"` | Nombre de app o de dispositivo Bluetooth | Valor desconocido |
| `[]` (lista vacía) | Volúmenes, indicadores de root, apps | Vacío legítimo, no un error |
| `false` en `appsAuditSupported` | Pestaña Apps en iOS | El sistema operativo no lo permite |
| `×∞` | Anomalía de consumo | La app **no lo hacía antes**: no hay múltiplo que calcular |

## Modos de visualización

| Modo | Para quién | Pestañas |
|---|---|---|
| **Simple** (por defecto) | Personas no técnicas | 3: Resumen, Señaladas, Configuración |
| **Normal** | Uso general | 9: todas menos Cercanía |
| **Avanzado** | Uso técnico | 10: todas |

## Nombres históricos del proyecto

| Nombre | Qué es |
|---|---|
| **RootCause Windows Inspector** | El proyecto hermano, escrito en Rust, del que este hereda filosofía e identificadores de hallazgo |
| **`persistence-change`** | El nombre del hallazgo en la edición Windows; en móvil se llama `new-apps` |
| **v0.2.0** | Se cita a menudo en el código: es la versión cuyo fallo de arranque motivó las reglas de R8 y el registro local de errores |

## Idiomas soportados

`es` español · `en` inglés · `pt` portugués · `it` italiano · `fr` francés ·
`""` automático (el del teléfono).

---

**Anterior:** [15 · Riesgos y deuda técnica](15-risks-and-technical-debt.md) ·
**Siguiente:** [17 · Resumen ejecutivo](17-executive-summary.md)
