# 17 · Resumen ejecutivo

> Para dirección, clientes, evaluadores y posibles colaboradores. Sin
> detalle técnico innecesario: solo lo que sirve para decidir.

---

## En una frase

**RootCause Mobile Inspector es una aplicación móvil que diagnostica el
estado de un teléfono y explica, con evidencia, si algo se está comportando
de forma anómala — sin enviar un solo dato fuera del dispositivo.**

---

## 1. Qué es

Una app para Android e iOS que toma «fotografías» del estado del teléfono
—memoria, almacenamiento, batería, red, aplicaciones instaladas y sus
permisos— y las evalúa con un motor de reglas que corre **dentro del propio
dispositivo**. El resultado es un semáforo (verde / amarillo / rojo)
acompañado siempre de la razón concreta y de una recomendación.

Es el hermano móvil de **RootCause Windows Inspector**, con el que comparte
filosofía e identificadores de hallazgo, de modo que la evidencia de ambos
productos es comparable.

## 2. Qué necesidad cubre

Hay una franja amplia de problemas que ni el sistema operativo ni un
antivirus resuelven bien:

> *«Mi teléfono va más lento desde hace semanas y no sé por qué.»*
> *«Creo que alguien me instaló algo.»*
> *«¿Esta aplicación necesita de verdad el micrófono?»*
> *«¿Desde cuándo empeoró esto?»*

El producto parte de una premisa: **cualquier distorsión anómala de los
recursos del dispositivo puede ser el primer indicio de que algo está
ocurriendo.** No busca firmas de malware conocido; busca comportamiento que
se aparta de lo habitual, y lo explica.

Su diferencial más claro frente a un limpiador o un antivirus convencional:
**compara cada aplicación consigo misma**. Una app de notas que siempre
gastó 2 MB al día y hoy sube 700 MB no viola ningún umbral del sistema, pero
se delata contra su propio hábito.

## 3. Quién lo utiliza

| Perfil | Qué obtiene |
|---|---|
| **Persona sin conocimientos técnicos** | Un semáforo y una explicación en lenguaje claro. La app arranca en modo **Simple**: tres pestañas |
| **Persona preocupada por su privacidad** | Auditoría de qué app tiene concedido qué, con las capacidades de espionaje resaltadas |
| **Analista o perito** | Evidencia sellada criptográficamente, informe PDF y export en formato abierto |
| **Organización que evalúa un dispositivo** | Diagnóstico reproducible sin instalar agentes ni exponer datos a terceros |

Está pensado especialmente para el caso más incómodo: quien sospecha que
alguien de su entorno le intervino el teléfono. Por eso la interfaz básica
es la opción por defecto, y por eso nada se envía a ninguna parte.

## 4. Capacidades principales

| Capacidad | Qué aporta |
|---|---|
| **Semáforo con evidencia** | Nunca dice «tu teléfono está en peligro»; dice «te queda el 7 % de memoria» |
| **Auditoría de aplicaciones** | Permisos en lenguaje humano, distinguiendo lo **concedido** de lo solo pedido |
| **Detección de espionaje activo** | Resalta las tres capacidades que usa el *stalkerware*: leer la pantalla, leer notificaciones y administrar el dispositivo |
| **Comportamiento observado** | Detecta que una app se disparó respecto de su propia costumbre |
| **Correlación temporal** | Relaciona un deterioro sostenido con las apps instaladas en esa misma ventana |
| **Evidencia verificable** | Cada captura se sella con SHA-256 encadenado: alterarla es detectable |
| **Informe forense en PDF** | Compartible, en el idioma configurado, con el estado de integridad incluido |
| **Historial y tendencia** | Gráfico y comparación entre dos momentos, con las diferencias |
| **Vigilancia en segundo plano** | Captura periódica con alerta local al pasar a crítico |
| **Cinco idiomas** | Español, inglés, portugués, italiano y francés, con detección automática |

## 5. Tecnologías

| Componente | Elección |
|---|---|
| Multiplataforma | **Flutter** (Dart) — un solo código para Android e iOS |
| Parte específica | Kotlin en Android, Swift en iOS |
| Dependencias externas | **Cero** en producción |
| Almacenamiento | Archivos locales en la carpeta privada de la app |
| Distribución | APK firmado en GitHub Releases, con hashes de integridad |
| Automatización | 4 flujos de CI/CD con verificación en cada cambio |

La ausencia total de dependencias de terceros no es una casualidad: reduce
la superficie de auditoría a lo que el propio equipo escribió, y elimina de
raíz los ataques a la cadena de suministro que afectan a la mayoría de las
apps móviles.

## 6. Arquitectura resumida

Tres capas, con el cerebro aislado del sistema operativo:

1. **Interfaz** — lo que ve el usuario.
2. **Núcleo compartido** — modelos, motor de reglas y almacenamiento. No
   depende de Android ni de iOS, y por eso se puede verificar
   automáticamente en cada cambio, sin un teléfono de por medio.
3. **Colectores nativos** — la única parte que difiere entre plataformas.

El detalle que más importa desde el punto de vista de gestión: **la política
de captura vive en un único lugar**. La app abierta y la vigilancia en
segundo plano ejecutan exactamente el mismo código, así que no pueden
divergir con el tiempo.

## 7. La garantía central, y por qué es creíble

El producto promete «cero telemetría, cero red saliente». Esa promesa **no
descansa en la confianza**:

- La aplicación **no pide permiso de acceso a internet**. Sin él, el sistema
  operativo impide físicamente cualquier conexión saliente.
- Un script automatizado lo **verifica en cada compilación**, y no sobre el
  archivo que escribió el equipo, sino sobre el que realmente se instala en
  el teléfono — el que resulta de combinar la app con todas sus librerías.
- Ese verificador falla incluso si **no encontró nada que revisar**: un
  control que no revisó nada no se reporta como aprobado.

Es la diferencia entre una política de privacidad y un hecho comprobable.

## 8. Estado actual

| Indicador | Estado |
|---|---|
| **Versión** | 0.8.0 (compilación 10) |
| **Android** | Producción — APK firmado publicado |
| **iOS** | Compila y se valida automáticamente; **distribución en pausa** por falta de cuenta Apple Developer |
| **Pruebas automatizadas** | **159** (139 del núcleo + 20 de la capa Android) |
| **Verificación en este análisis** | Pruebas, análisis estático y formato: **los tres en verde** |
| **Documentación** | 26 documentos previos + esta serie de 20 |
| **Licencia** | Apache 2.0 |

## 9. Fortalezas

1. **La promesa de privacidad es verificable, no declarativa.** Es el punto
   más fuerte del producto y está automatizado.
2. **Honestidad sistemática.** Cuando no se puede saber algo, el sistema lo
   dice: llama «indicio» a lo que es indicio, se calla si no tiene datos
   suficientes, y jamás convierte un dato ausente en un cero. Cada una de
   esas decisiones tiene una prueba automática que la sostiene.
3. **Cero dependencias externas.** Superficie de auditoría mínima y sin
   riesgo de cadena de suministro.
4. **Calidad de ingeniería alta y sostenida.** Análisis estático limpio,
   formato uniforme, cuatro flujos de automatización con permisos mínimos y
   versiones fijadas por identificador exacto.
5. **Documentación excepcional para el tamaño del proyecto**, incluida la
   explicación del *porqué* de cada decisión difícil.
6. **Diferenciación real.** La comparación de cada app consigo misma es una
   capacidad que la mayoría de las herramientas de esta categoría no tiene.

## 10. Riesgos

| Riesgo | Impacto | Naturaleza |
|---|---|---|
| **La parte de iOS no tiene pruebas** | Medio | Bloquea reactivar la distribución iOS con garantías |
| **La copia de seguridad se exporta sin cifrar** | Medio sobre la privacidad | Decisión de producto pendiente |
| **Sin telemetría, el proyecto no sabe qué falla** en los teléfonos reales | Medio, permanente | Contrapartida asumida del modelo |
| **La clave de firma no tiene custodia documentada** | Alto si se materializa | Riesgo operativo, no técnico |
| **Proyecto de una sola persona** | Alto para la continuidad | Riesgo de organización |
| **Distribución fuera de tiendas** | Medio para la adopción | Decisión de producto |

Ninguno es una vulnerabilidad explotable a distancia — algo coherente con
una aplicación que no tiene superficie de red.

**Ya corregidos**, con sus pruebas: un archivo de evidencia sobrevivía al
borrado y faltaba en la copia de seguridad (el de mayor severidad de todo el
análisis, porque afectaba directamente a la promesa de privacidad), cambiar
un ajuste ocultaba parte del diagnóstico hasta la siguiente captura, y la
política de seguridad declaraba soporte para una versión que ya no existe.

Detalle completo, con severidad y probabilidad, en
[15 · Riesgos y deuda técnica](15-risks-and-technical-debt.md).

## 11. Oportunidades de mejora

**A corto plazo — ya aplicadas**

1. ✅ Corregidos los dos defectos de prioridad 1, atacando su causa y no solo
   su síntoma, y cubiertos con 12 pruebas nuevas.
2. ✅ Añadidas pruebas a la parte que manipula la evidencia del usuario — es
   justamente donde aparecieron ambos defectos.
3. ✅ Actualizada la política de seguridad, que declaraba soporte para una
   versión que ya no existe.

**A medio plazo**

4. Cifrado opcional de la copia de seguridad y bloqueo de la app por
   biometría: ambos refuerzan la promesa central frente al escenario de
   amenaza más realista (acceso físico al teléfono).
5. Cubrir la parte de iOS con pruebas antes de reactivar su distribución.
6. Vigilancia automática de vulnerabilidades en las dos librerías externas.

**A largo plazo**

7. Publicación en catálogos de código abierto (IzzyOnDroid, F-Droid): los
   textos ya están preparados y encajan con el posicionamiento del producto.
8. Distribución iOS, sujeta a decisión presupuestaria.

## 12. Próximos pasos recomendados

| # | Acción | Esfuerzo | Decisión requerida | Estado |
|---|---|---|---|---|
| 1 | Corregir el borrado y la copia de seguridad de la evidencia de uso | Horas | No | ✅ Hecho |
| 2 | Corregir la pérdida de hallazgos al cambiar un ajuste | Horas | No | ✅ Hecho |
| 3 | Añadir pruebas al servicio de evidencia | 1 día | No | ✅ Hecho (9 pruebas) |
| 4 | Actualizar la política de seguridad | Minutos | No | ✅ Hecho |
| 5 | Documentar dónde se custodia la clave de firma y cómo se rota | Horas | **Sí** | Pendiente |
| 6 | Decidir si la copia de seguridad se cifra | 1–2 días | **Sí** | Pendiente |
| 7 | Decidir si se añade bloqueo de la app | 2–3 días | **Sí** | Pendiente |
| 8 | Decidir sobre la distribución iOS | Presupuesto | **Sí** | Pendiente |

Los cuatro primeros no requerían ninguna decisión de negocio —eran
correcciones acotadas sobre defectos ya localizados— y **ya están
aplicados**. Los cuatro restantes esperan una decisión.

## 13. Valoración de conjunto

RootCause Mobile Inspector es un producto **maduro para su versión**, con una
propuesta de valor clara y —lo más difícil de encontrar— una **coherencia
poco habitual entre lo que promete y lo que hace**.

Su mayor activo no es una funcionalidad concreta, sino un principio aplicado
con disciplina: **no afirmar más de lo que se puede demostrar**. Se refleja
en la ausencia verificada de red, en el vocabulario de la interfaz, en las
reglas que prefieren callarse antes que acusar sin datos, y en un conjunto de
pruebas cuyos nombres describen esas decisiones de negocio una por una.

Las debilidades encontradas fueron acotadas y localizadas, y se concentraban
exactamente en los dos módulos donde faltaban pruebas — lo que confirma la
eficacia del enfoque en el resto del sistema. **Las dos de mayor prioridad ya
están corregidas**, junto con las pruebas que faltaban en esos módulos.

Los riesgos serios que quedan no son técnicos, sino **de organización**:
depende de una sola persona, la custodia de la clave de firma no está
documentada, y el modelo sin telemetría implica que los fallos en teléfonos
reales solo se conocen si un usuario los reporta.

---

**Anterior:** [16 · Glosario](16-glossary.md) ·
**Siguiente:** [18 · Guía para un nuevo desarrollador](18-new-developer-guide.md)
