# Documentación del sistema — RootCause Mobile Inspector

> Portada e índice navegable de la documentación técnica, funcional,
> arquitectónica y operativa del repositorio.

## Identificación

| Campo | Valor |
|---|---|
| **Sistema** | RootCause Mobile Inspector |
| **Descripción breve** | Sensor forense de diagnóstico para Android e iOS. Vigila distorsiones anómalas de los recursos del dispositivo, las evalúa con un motor de reglas local y deja evidencia exportable. Cero telemetría, cero red saliente. |
| **Versión analizada** | `0.8.0+10` (`pubspec.yaml`) |
| **Commit analizado** | [`8009c5f`](https://github.com/vladimiracunadev-create/rootcause-mobile-inspector/commit/8009c5f64e4147c51eceb6fbd87961a4f3e1229a) — *CI: el emulador arranca de verdad…* (2026-08-04) |
| **Rama** | `main` · 6 commits sobre el tag `v0.8.0` |
| **Fecha del análisis** | 2026-08-26 |
| **Licencia** | Apache-2.0 |
| **Autor** | Vladimir Acuña |

## Propósito de esta documentación

Registrar lo que el repositorio **contiene y hace realmente**, con
trazabilidad hasta el archivo y el símbolo, de modo que:

1. Un desarrollador nuevo pueda incorporarse sin tutoría.
2. Una persona ajena al sistema entienda para qué existe.
3. Un desarrollador con experiencia consulte detalles técnicos puntuales.
4. Un auditor revise arquitectura, persistencia, dependencias y seguridad.
5. Otro agente de IA la use como contexto confiable sobre el repositorio.

## Público objetivo por documento

| # | Documento | Para quién | Estado |
|---|---|---|---|
| — | [README (este índice)](README.md) | Todos | ✅ Completo |
| 01 | [Descripción general del sistema](01-system-overview.md) | No técnico · Producto · Nuevo dev | ✅ Completo |
| 02 | [Instalación y ejecución](02-installation-and-execution.md) | Desarrollador | ✅ Completo |
| 03 | [Arquitectura y mapa mental](03-architecture.md) | Desarrollador · Auditor | ✅ Completo |
| 04 | [Mapa completo del código](04-code-map.md) | Desarrollador · Agente IA | ✅ Completo |
| 05 | [Referencia técnica](05-technical-reference.md) | Desarrollador · Agente IA | ✅ Completo |
| 06 | [Explicación profunda del código](06-deep-code-explanation.md) | Desarrollador | ✅ Completo |
| 07 | [Base de datos y persistencia](07-database.md) | Desarrollador · Auditor | ✅ Completo (sin SGBD: ver nota) |
| 08 | [Flujo de datos](08-data-flow.md) | Auditor · Desarrollador | ✅ Completo |
| 09 | [APIs e integraciones](09-apis-and-integrations.md) | Desarrollador | ✅ Completo |
| 10 | [Configuración](10-configuration.md) | Desarrollador · Operación | ✅ Completo |
| 11 | [Seguridad](11-security.md) | Auditor · Seguridad | ✅ Completo |
| 12 | [Pruebas y calidad](12-testing-and-quality.md) | Desarrollador · Auditor | ✅ Completo |
| 13 | [Despliegue y operación](13-deployment-and-operations.md) | Release · Operación | ✅ Completo |
| 14 | [Solución de problemas](14-troubleshooting.md) | Todos | ✅ Completo |
| 15 | [Riesgos y deuda técnica](15-risks-and-technical-debt.md) | Auditor · Mantenedor | ✅ Completo |
| 16 | [Glosario](16-glossary.md) | Todos | ✅ Completo |
| 17 | [Resumen ejecutivo](17-executive-summary.md) | Dirección · Cliente · Evaluador | ✅ Completo |
| 18 | [Guía para un nuevo desarrollador](18-new-developer-guide.md) | Nuevo dev | ✅ Completo |
| 19 | [Matriz de trazabilidad](19-traceability-matrix.md) | Auditor · QA | ✅ Completo |

Carpetas auxiliares: [`assets/`](assets/) (recursos de los documentos) ·
[`pdf/`](pdf/) (versión PDF de cada documento).

## Relación con la documentación existente del repositorio

Este directorio **no reemplaza ni duplica** [`docs/`](../INDEX.md). La
documentación previa está orientada a **públicos** (usuario, desarrollador,
seguridad, release); esta lo está a **dimensiones de auditoría** (mapa de
código, referencia de símbolos, trazabilidad, riesgos).

Cuando un tema ya está tratado en profundidad en `docs/`, aquí se **enlaza**
en lugar de reescribirse. Equivalencias principales:

| Tema | Documento canónico previo | Documento de esta serie |
|---|---|---|
| Arquitectura y contrato del canal | [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md) | [03](03-architecture.md), [09](09-apis-and-integrations.md) |
| Especificación de reglas | [`docs/HEURISTICAS.md`](../HEURISTICAS.md) | [06](06-deep-code-explanation.md), [19](19-traceability-matrix.md) |
| Estrategia de tests | [`docs/TESTING.md`](../TESTING.md) | [12](12-testing-and-quality.md) |
| Build y release | [`docs/BUILD_MOVIL.md`](../BUILD_MOVIL.md), [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md) | [02](02-installation-and-execution.md), [13](13-deployment-and-operations.md) |
| Límites por plataforma | [`docs/LIMITACIONES.md`](../LIMITACIONES.md) | [01](01-system-overview.md), [15](15-risks-and-technical-debt.md) |
| Privacidad | [`docs/POLITICA_DE_PRIVACIDAD_LOCAL.md`](../POLITICA_DE_PRIVACIDAD_LOCAL.md) | [08](08-data-flow.md), [11](11-security.md) |

## Convenciones utilizadas

| Marca | Significado |
|---|---|
| **Hecho verificado** | Afirmación comprobada leyendo el código, ejecutando un comando o inspeccionando un archivo del repositorio. Es el modo por defecto: si no lleva marca, es un hecho verificado. |
| `Inferencia basada en el código` | Conclusión razonada a partir del código, no declarada explícitamente en él. |
| `No documentado en el repositorio` | El repositorio no dice nada al respecto. |
| `No identificado` | No se pudo determinar con la información disponible. |
| `Requiere validación` | Necesita confirmación de una persona (decisión de producto, entorno externo, credencial). |

Otras convenciones:

- Las rutas son **relativas a la raíz del repositorio** y enlazables.
- Los nombres de símbolos (clases, funciones, campos, archivos, claves JSON)
  se conservan **literales** para permitir trazabilidad por búsqueda.
- Ningún documento contiene secretos, credenciales ni datos personales
  reales; los ejemplos usan valores ficticios.
- Los diagramas están en **Mermaid** dentro del propio Markdown y van
  siempre acompañados de texto: el diagrama ilustra, no sustituye.

## Elementos pendientes de validar

Lista viva; el detalle y la severidad están en
[15 — Riesgos y deuda técnica](15-risks-and-technical-debt.md).

| # | Pendiente | Dónde | Ficha |
|---|---|---|---|
| P-1 | La pestaña «Señaladas» filtra por `severity != normal`; una app *sideload* de bajo puntaje no aparece, pese a que el README la menciona. **Es una decisión de producto, no un defecto.** | [`lib/ui/screens/apps.dart`](../../lib/ui/screens/apps.dart) | [R-13 · V-1](15-risks-and-technical-debt.md) |
| P-2 | Los colectores iOS (`IosCollectors`) no tienen pruebas automatizadas de ningún tipo. | [`ios/Runner/AppDelegate.swift`](../../ios/Runner/AppDelegate.swift) | [R-04](15-risks-and-technical-debt.md) |
| P-3 | Distribución iOS en pausa: sin cuenta Apple Developer no hay `.ipa` verificable. | [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md) | [V-2](15-risks-and-technical-debt.md) |
| P-4 | La custodia y la rotación de la clave de firma no están documentadas. | [`docs/RELEASE_MOVIL.md`](../RELEASE_MOVIL.md) | [V-3](15-risks-and-technical-debt.md) |
| P-5 | El build de APK release, el guardián `check-no-internet.sh`, los 20 tests JVM y el test de integración **no se ejecutaron** en este análisis (requieren SDK de Android completo y emulador). | [`scripts/check-no-internet.sh`](../../scripts/check-no-internet.sh) | [N-1…N-4](15-risks-and-technical-debt.md) |

**Resueltos** tras el análisis, con sus pruebas: la línea base de uso no
viajaba en el backup ni se borraba con «Borrar evidencia»
([R-01](15-risks-and-technical-debt.md)); cambiar un ajuste borraba cuatro
familias de hallazgo de la pantalla
([R-02](15-risks-and-technical-debt.md)); y `SECURITY.md` declaraba soporte
para una versión que ya no existe
([R-12](15-risks-and-technical-debt.md)).

## Cómo regenerar los PDF

```bash
python scripts/docs_to_pdf.py
```

Detalle en [13 — Despliegue y operación](13-deployment-and-operations.md#generación-de-la-documentación-en-pdf).
