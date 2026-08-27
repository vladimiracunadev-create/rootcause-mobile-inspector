# Recursos de la documentación del sistema

## `diagrams/`

PNG de los diagramas Mermaid que `scripts/docs_to_pdf.py` embebe en los PDF.

- **Se generan automáticamente**: no se editan a mano.
- El nombre de cada archivo es el **SHA-1 (16 hex) del código fuente del
  diagrama**. Cambiar el diagrama en el Markdown cambia el hash y provoca
  que se regenere; el PNG antiguo queda huérfano.
- Están **versionados a propósito**: permiten regenerar los PDF con los
  diagramas dibujados en una máquina que no tenga `mmdc` (Node) instalado.
  Sin ellos y sin `mmdc`, el generador degrada a mostrar el código del
  diagrama, avisando por pantalla.

Para forzar la regeneración completa, borra el directorio y vuelve a
ejecutar el generador:

```bash
rm -rf docs/system-documentation/assets/diagrams
```

```bash
python scripts/docs_to_pdf.py
```

> Los PNG huérfanos (de diagramas ya modificados) no rompen nada, pero
> conviene podarlos al regenerar para no acumular peso muerto.

## Capturas de pantalla

Las capturas de la aplicación viven en [`docs/images/`](../../images/), que
es donde las referencian el `README.md` y los manuales de usuario. No se
duplican aquí.
