# Índice de documentación

## Para usuarios

| Documento | Contenido |
|---|---|
| [`MANUAL_PARA_NOVATOS.md`](MANUAL_PARA_NOVATOS.md) | Guía sin tecnicismos: qué es, cómo se instala y cómo se usa |
| [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md) | Qué hace cada pestaña de la app, en claro |
| [`OPERACION.md`](OPERACION.md) | Operación día a día: semáforo, historial, evidencia y qué hacer ante un rojo |
| [`EMULADOR.md`](EMULADOR.md) | Probar la app en un emulador desde el PC (sin teléfono) |
| [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) | Problemas comunes + guía "¿cuál APK descargo?" |
| [`POLITICA_DE_PRIVACIDAD_LOCAL.md`](POLITICA_DE_PRIVACIDAD_LOCAL.md) | Qué datos toca la app y las garantías verificables en el código |

## Para desarrolladores

| Documento | Contenido |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Arquitectura Flutter: núcleo Dart + colectores nativos (con diagramas) |
| [`FLUTTER_PARA_ROOTCAUSE.md`](FLUTTER_PARA_ROOTCAUSE.md) | Por qué Flutter (y no nativo puro, React Native o Rust+FFI) |
| [`HEURISTICAS.md`](HEURISTICAS.md) | Especificación exacta de cada regla: umbral, severidad y evidencia |
| [`TESTING.md`](TESTING.md) | Estrategia de tests, cobertura por archivo y puertas de calidad |
| [`REQUIREMENTS.md`](REQUIREMENTS.md) | Requisitos para usar la app y para desarrollarla |
| [`COMMANDS.md`](COMMANDS.md) | Referencia de comandos: flutter, adb, scripts del repo y gh |
| [`BUILD_MOVIL.md`](BUILD_MOVIL.md) | Compilar Android e iOS desde el código fuente |
| [`CI_GITHUB.md`](CI_GITHUB.md) | Workflows de CI/CD, pinneo a SHA y réplica local (con diagrama) |
| [`RELEASE_MOVIL.md`](RELEASE_MOVIL.md) | Proceso de release: firma Android, secretos, camino a iOS |
| [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md) | Checklist de release: cada paso con su comando de verificación |
| [`DISTRIBUCION.md`](DISTRIBUCION.md) | Firma permanente y envío a IzzyOnDroid / F-Droid |

## Seguridad y producto

| Documento | Contenido |
|---|---|
| [`DETECCION_AMENAZAS.md`](DETECCION_AMENAZAS.md) | Mapa honesto: qué detecta hoy un sensor móvil y qué queda fuera por diseño del SO |
| [`LIMITACIONES.md`](LIMITACIONES.md) | Límites por plataforma (Android vs iOS) |
| [`COMPARATIVA_OSS.md`](COMPARATIVA_OSS.md) | RootCause frente al open source de diagnóstico móvil: complementa, no reemplaza |
| [`PLAN_MAESTRO.md`](PLAN_MAESTRO.md) | Visión del producto y plan por fases (la brújula; el detalle vive en ROADMAP) |
| [`ROADMAP.md`](ROADMAP.md) | Estado actual y evolución prevista |
| [`CATALOGO_PRODUCTO.md`](CATALOGO_PRODUCTO.md) | La familia RootCause: qué cubre cada edición y a quién sirve |
| [`LICENCIA_Y_DECISION.md`](LICENCIA_Y_DECISION.md) | Por qué Apache 2.0 y qué implica para forks y redistribución |
| [`RECLUTADORES.md`](RECLUTADORES.md) | Para reclutadores: qué capacidades demuestra este repositorio |

## Documentación del sistema (auditoría e incorporación)

Serie de 20 documentos organizada por dimensión de auditoría, con versión en
PDF de cada uno. No duplica los documentos de arriba: los enlaza.

| Documento | Contenido |
|---|---|
| [`system-documentation/README.md`](system-documentation/README.md) | Portada, índice, convenciones y pendientes de validar |
| [`01-system-overview.md`](system-documentation/01-system-overview.md) | Qué es, para quién, casos de uso y explicación no técnica |
| [`02-installation-and-execution.md`](system-documentation/02-installation-and-execution.md) | Requisitos, instalación, ejecución y errores frecuentes |
| [`03-architecture.md`](system-documentation/03-architecture.md) | Capas, patrones, estado, errores y despliegue (con diagramas) |
| [`04-code-map.md`](system-documentation/04-code-map.md) | Inventario jerárquico de todo el repositorio |
| [`05-technical-reference.md`](system-documentation/05-technical-reference.md) | Catálogo de constantes, tipos, funciones, ids y comandos |
| [`06-deep-code-explanation.md`](system-documentation/06-deep-code-explanation.md) | Cómo funciona el código por dentro, módulo a módulo |
| [`07-database.md`](system-documentation/07-database.md) | Persistencia, diccionario de datos y migraciones |
| [`08-data-flow.md`](system-documentation/08-data-flow.md) | Origen, validación, transformación y consumo de cada dato |
| [`09-apis-and-integrations.md`](system-documentation/09-apis-and-integrations.md) | Contrato del canal nativo e integraciones |
| [`10-configuration.md`](system-documentation/10-configuration.md) | Configuración de usuario, build y CI/CD |
| [`11-security.md`](system-documentation/11-security.md) | Postura de seguridad, controles presentes y ausentes |
| [`12-testing-and-quality.md`](system-documentation/12-testing-and-quality.md) | Cobertura observable y pruebas faltantes priorizadas |
| [`13-deployment-and-operations.md`](system-documentation/13-deployment-and-operations.md) | Build, release, rollback y mantenimiento |
| [`14-troubleshooting.md`](system-documentation/14-troubleshooting.md) | Síntoma → causa → diagnóstico → solución → riesgo |
| [`15-risks-and-technical-debt.md`](system-documentation/15-risks-and-technical-debt.md) | 23 hallazgos con severidad, evidencia y recomendación |
| [`16-glossary.md`](system-documentation/16-glossary.md) | Glosario comprensible para lectores no técnicos |
| [`17-executive-summary.md`](system-documentation/17-executive-summary.md) | Resumen para dirección y evaluadores |
| [`18-new-developer-guide.md`](system-documentation/18-new-developer-guide.md) | Itinerario de incorporación y zonas delicadas |
| [`19-traceability-matrix.md`](system-documentation/19-traceability-matrix.md) | De la interfaz a la persistencia y su prueba |
| [`pdf/`](system-documentation/pdf/) | Versión PDF de cada documento |

Documentos raíz:

- [`../README.md`](../README.md) — visión general del producto
- [`../SECURITY.md`](../SECURITY.md) — política de seguridad y superficie de la app
- [`../LICENSE`](../LICENSE) — Apache 2.0

Proyecto hermano: [rootcause-windows-inspector](https://github.com/vladimiracunadev-create/rootcause-windows-inspector)
