#!/usr/bin/env python3
# ─────────────────────────────────────────────────────────────────────────────
# Generador de PDF de la documentación del sistema — RootCause Mobile Inspector
#
# Fuente de verdad: los .md de docs/system-documentation/. Este script NO
# mantiene una segunda versión del contenido; renderiza los Markdown tal cual,
# así que un PDF nunca puede quedar desincronizado del texto sin regenerarlo.
#
# Qué produce
#   docs/system-documentation/pdf/<nombre>.pdf   (uno por cada .md)
#
# Qué conserva
#   · Títulos con jerarquía y un índice con números de página reales.
#   · Tablas que NUNCA se desbordan: las columnas se dimensionan al ancho útil
#     y cada celda es un párrafo que envuelve.
#   · Listas (con y sin numeración), citas, reglas y bloques de código.
#   · Enlaces clicables (los relativos se resuelven contra el repositorio).
#   · Diagramas Mermaid renderizados a PNG con `mmdc` y cacheados por hash.
#   · Portada y encabezado/pie con sistema, documento, versión y fecha.
#
# Requisitos
#   · Python 3.10+ y `reportlab`            (obligatorio)
#   · Fuente DejaVu Sans / DejaVu Sans Mono (recomendada: cubre →, ≥, ●, ★…)
#   · `mmdc` (@mermaid-js/mermaid-cli)      (opcional: sin él, los diagramas
#                                            se emiten como código con aviso)
#
# Uso
#   python scripts/docs_to_pdf.py                 # todos los documentos
#   python scripts/docs_to_pdf.py --only 03       # solo los que casen con "03"
#   python scripts/docs_to_pdf.py --no-diagrams   # sin invocar mmdc
#   python scripts/docs_to_pdf.py --check         # solo informa del entorno
#
# Sale con código != 0 si algún documento no pudo generarse: un PDF que no se
# produjo NO puede reportarse como generado.
# ─────────────────────────────────────────────────────────────────────────────
from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        BaseDocTemplate,
        Frame,
        Image,
        NextPageTemplate,
        PageBreak,
        PageTemplate,
        Paragraph,
        Preformatted,
        Spacer,
        Table,
        TableStyle,
    )
    from reportlab.platypus.tableofcontents import TableOfContents
except ImportError:  # pragma: no cover - entorno sin reportlab
    print("ERROR: falta reportlab.  Instálalo con:  pip install reportlab")
    raise SystemExit(2)

# ── Identidad y rutas ────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs" / "system-documentation"
PDF_OUT = DOCS / "pdf"
DIAGRAM_CACHE = DOCS / "assets" / "diagrams"
REPO_URL = "https://github.com/vladimiracunadev-create/rootcause-mobile-inspector"
BLOB_BASE = f"{REPO_URL}/blob/main"
SYSTEM_NAME = "RootCause Mobile Inspector"

# ── Paleta (la misma del producto: lib/ui/theme.dart) ────────────────────────

BRAND = colors.HexColor("#16607F")
INK = colors.HexColor("#1B2733")
MUTED = colors.HexColor("#5A6B78")
RULE = colors.HexColor("#C9D6DF")
CODE_BG = colors.HexColor("#F3F6F8")
HEAD_BG = colors.HexColor("#E8EFF3")
GREEN = "#2E9E5B"
YELLOW = "#C9A227"
RED = "#C0392B"
BLUE = "#1F6FEB"
GREY = "#8A97A0"

PAGE_W, PAGE_H = A4
MARGIN_X = 18 * mm
MARGIN_TOP = 20 * mm
MARGIN_BOTTOM = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X


# ── Fuentes ──────────────────────────────────────────────────────────────────

FONT_CANDIDATES = [
    # (familia reportlab, regular, negrita, cursiva, negrita-cursiva)
    (
        "DejaVuSans",
        ["DejaVuSans.ttf"],
        ["DejaVuSans-Bold.ttf"],
        ["DejaVuSans-Oblique.ttf"],
        ["DejaVuSans-BoldOblique.ttf"],
    ),
]
MONO_CANDIDATES = (
    "DejaVuSansMono",
    ["DejaVuSansMono.ttf"],
    ["DejaVuSansMono-Bold.ttf"],
)

FONT_DIRS = [
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/TTF"),
    Path("/usr/share/fonts"),
    Path("/Library/Fonts"),
    Path.home() / ".fonts",
]


def _find_font(names: list[str]) -> Path | None:
    """Primera coincidencia de `names` en los directorios de fuentes conocidos.

    Busca también recursivamente en /usr/share/fonts, donde las distribuciones
    reparten DejaVu en subdirectorios distintos según el empaquetado.
    """
    for directory in FONT_DIRS:
        if not directory.is_dir():
            continue
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate
        for name in names:
            try:
                found = next(directory.rglob(name), None)
            except OSError:
                found = None
            if found is not None:
                return found
    # Último recurso: la copia que trae matplotlib, si está instalado.
    try:
        import matplotlib  # type: ignore

        mpl_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        for name in names:
            candidate = mpl_dir / name
            if candidate.is_file():
                return candidate
    except Exception:
        pass
    return None


@dataclass
class Fonts:
    """Nombres de fuente efectivos y si se logró cargar Unicode completo."""

    body: str = "Helvetica"
    body_bold: str = "Helvetica-Bold"
    body_italic: str = "Helvetica-Oblique"
    mono: str = "Courier"
    mono_bold: str = "Courier-Bold"
    unicode_ok: bool = False


def register_fonts() -> Fonts:
    """Registra DejaVu si está disponible; si no, degrada a las base-14.

    La degradación no es inocua: sin DejaVu, glifos como →, ≥, ●, ★ o los
    caracteres de dibujo de caja aparecerán como cuadros negros. Por eso el
    resultado se informa por pantalla en vez de fallar en silencio.
    """
    fonts = Fonts()
    family, reg, bold, ital, bital = FONT_CANDIDATES[0]
    p_reg, p_bold = _find_font(reg), _find_font(bold)
    p_ital, p_bital = _find_font(ital), _find_font(bital)
    if p_reg and p_bold:
        pdfmetrics.registerFont(TTFont(family, str(p_reg)))
        pdfmetrics.registerFont(TTFont(f"{family}-Bold", str(p_bold)))
        fonts.body, fonts.body_bold = family, f"{family}-Bold"
        if p_ital:
            pdfmetrics.registerFont(TTFont(f"{family}-Italic", str(p_ital)))
            fonts.body_italic = f"{family}-Italic"
        else:
            fonts.body_italic = family
        bi = f"{family}-BoldItalic"
        if p_bital:
            pdfmetrics.registerFont(TTFont(bi, str(p_bital)))
        else:
            bi = f"{family}-Bold"
        pdfmetrics.registerFontFamily(
            family,
            normal=family,
            bold=f"{family}-Bold",
            italic=fonts.body_italic,
            boldItalic=bi,
        )
        fonts.unicode_ok = True

    mono_family, mono_reg, mono_bold = MONO_CANDIDATES
    m_reg, m_bold = _find_font(mono_reg), _find_font(mono_bold)
    if m_reg:
        pdfmetrics.registerFont(TTFont(mono_family, str(m_reg)))
        fonts.mono = mono_family
        if m_bold:
            pdfmetrics.registerFont(TTFont(f"{mono_family}-Bold", str(m_bold)))
            fonts.mono_bold = f"{mono_family}-Bold"
        else:
            fonts.mono_bold = mono_family
        pdfmetrics.registerFontFamily(
            mono_family, normal=mono_family, bold=fonts.mono_bold
        )
    return fonts


# ── Emoji → glifos que una fuente de texto sí tiene ──────────────────────────
# Los pictogramas de color no existen en DejaVu. En vez de dejar cuadros
# negros, se traducen a un glifo equivalente CON el color que ya comunicaban:
# el semáforo del producto sigue leyéndose igual en papel.

EMOJI_MAP = {
    "\U0001f7e2": f'<font color="{GREEN}">\u25cf</font>',   # 🟢
    "\U0001f7e1": f'<font color="{YELLOW}">\u25cf</font>',  # 🟡
    "\U0001f534": f'<font color="{RED}">\u25cf</font>',     # 🔴
    "\U0001f535": f'<font color="{BLUE}">\u25cf</font>',    # 🔵
    "\u26aa": f'<font color="{GREY}">\u25cf</font>',        # ⚪
    "\u2705": f'<font color="{GREEN}">\u2714</font>',       # ✅
    "\u274c": f'<font color="{RED}">\u2718</font>',         # ❌
    "\u26a0": f'<font color="{YELLOW}">\u25b2</font>',      # ⚠
    "\u2b50": "\u2605",                                     # ⭐
    "\u2753": "?",                                          # ❓
    "\ufe0f": "",                                           # selector de variación
}
# Pictogramas puramente decorativos (encabezados y etiquetas de diagrama).
EMOJI_DROP = "\U0001f464\U0001f916\U0001f5bc\U0001f9e0\U0001f50c\U0001f4df" \
             "\U0001f4bb\u2601\U0001f4e6\U0001f4f1\U0001f5c3\U0001f4e4" \
             "\U0001f4d8\U0001f4c2\U0001f4d0\U0001f4da\U0001f6e1\U0001f4c4" \
             "\u26a1\U0001f50d\U0001f4f8\U0001f680\u270d\U0001f4cb\U0001f9ed"


def demojify(text: str) -> str:
    """Sustituye pictogramas por glifos disponibles en la fuente del PDF."""
    for src, dst in EMOJI_MAP.items():
        text = text.replace(src, dst)
    for ch in EMOJI_DROP:
        text = text.replace(ch, "")
    # Cualquier pictograma restante fuera del BMP se elimina en vez de
    # convertirse en un cuadro negro.
    return "".join(c for c in text if ord(c) < 0x1F000)


# ── Inline Markdown → marcado de reportlab ───────────────────────────────────

_CODE_TOKEN = "\x00CODE%d\x00"


def inline(text: str, fonts: Fonts) -> str:
    """Convierte el Markdown en línea al mini-HTML que entiende `Paragraph`.

    Orden deliberado: primero se escapa XML, luego se apartan los tramos de
    código (para que ni `*` ni `[` dentro de ellos se interpreten), después el
    resto de marcas, y al final se reinsertan.
    """
    text = html.escape(text, quote=False)

    codes: list[str] = []

    def _stash(match: re.Match[str]) -> str:
        codes.append(match.group(1))
        return _CODE_TOKEN % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", _stash, text)

    # Enlaces [texto](destino). Los relativos apuntan al repositorio en GitHub
    # para que sigan funcionando fuera del árbol de archivos.
    def _link(match: re.Match[str]) -> str:
        label, href = match.group(1), match.group(2)
        if not href.startswith(("http://", "https://", "#", "mailto:")):
            target = (DOCS / href.split("#")[0]).resolve()
            try:
                rel = target.relative_to(ROOT).as_posix()
                href = f"{BLOB_BASE}/{rel}"
            except ValueError:
                href = REPO_URL
        if href.startswith("#"):
            # Ancla interna: el PDF no navega entre secciones, así que se
            # conserva el texto resaltado en vez de un enlace muerto.
            return f'<font color="#16607F">{label}</font>'
        safe = href.replace("&", "&amp;")
        return f'<link href="{safe}" color="#16607F">{label}</link>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", text)

    for i, code in enumerate(codes):
        text = text.replace(
            _CODE_TOKEN % i,
            f'<font face="{fonts.mono}" size="8.2" backColor="#F3F6F8">'
            f"{code}</font>",
        )
    return demojify(text)


def plain(text: str) -> str:
    """Texto sin marcas, para medir anchos de columna y para el índice."""
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    return demojify(text).strip()


# ── Diagramas Mermaid ────────────────────────────────────────────────────────


def render_mermaid(source: str, enabled: bool) -> Path | None:
    """Renderiza un bloque Mermaid a PNG con `mmdc`, cacheando por hash.

    Devuelve `None` si mmdc no está disponible o falla; el llamador emite
    entonces el código fuente del diagrama con un aviso, en vez de dejar un
    hueco silencioso.
    """
    if not enabled:
        return None
    mmdc = shutil.which("mmdc") or shutil.which("mmdc.cmd")
    if not mmdc:
        return None
    digest = hashlib.sha1(source.encode("utf-8")).hexdigest()[:16]
    out = DIAGRAM_CACHE / f"{digest}.png"
    if out.is_file():
        return out
    DIAGRAM_CACHE.mkdir(parents=True, exist_ok=True)
    src = DIAGRAM_CACHE / f"{digest}.mmd"
    src.write_text(source, encoding="utf-8")
    try:
        subprocess.run(
            [mmdc, "-i", str(src), "-o", str(out), "-b", "white",
             "-w", "1600", "-s", "2", "-q"],
            check=True,
            capture_output=True,
            timeout=180,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return None
    finally:
        src.unlink(missing_ok=True)
    return out if out.is_file() else None


# ── Estilos ──────────────────────────────────────────────────────────────────


def build_styles(fonts: Fonts) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    s: dict[str, ParagraphStyle] = {}
    s["body"] = ParagraphStyle(
        "body", parent=base["BodyText"], fontName=fonts.body, fontSize=9.2,
        leading=13.2, textColor=INK, spaceAfter=5, alignment=TA_LEFT,
    )
    s["h1"] = ParagraphStyle(
        "h1", parent=s["body"], fontName=fonts.body_bold, fontSize=18,
        leading=22, textColor=BRAND, spaceBefore=4, spaceAfter=10,
    )
    s["h2"] = ParagraphStyle(
        "h2", parent=s["body"], fontName=fonts.body_bold, fontSize=13.5,
        leading=17, textColor=BRAND, spaceBefore=14, spaceAfter=6,
    )
    s["h3"] = ParagraphStyle(
        "h3", parent=s["body"], fontName=fonts.body_bold, fontSize=11,
        leading=14, textColor=INK, spaceBefore=10, spaceAfter=4,
    )
    s["h4"] = ParagraphStyle(
        "h4", parent=s["body"], fontName=fonts.body_bold, fontSize=9.8,
        leading=13, textColor=MUTED, spaceBefore=8, spaceAfter=3,
    )
    s["li"] = ParagraphStyle(
        "li", parent=s["body"], leftIndent=11, bulletIndent=2, spaceAfter=2.5,
    )
    s["li2"] = ParagraphStyle(
        "li2", parent=s["li"], leftIndent=24, bulletIndent=14,
    )
    s["quote"] = ParagraphStyle(
        "quote", parent=s["body"], leftIndent=9, rightIndent=4,
        textColor=MUTED, fontName=fonts.body_italic, spaceBefore=3,
        spaceAfter=5, borderPadding=0,
    )
    s["code"] = ParagraphStyle(
        "code", parent=s["body"], fontName=fonts.mono, fontSize=7.6,
        leading=9.6, textColor=INK, backColor=CODE_BG, borderPadding=5,
        spaceBefore=4, spaceAfter=6,
    )
    s["th"] = ParagraphStyle(
        "th", parent=s["body"], fontName=fonts.body_bold, fontSize=7.9,
        leading=10, spaceAfter=0, textColor=INK,
    )
    s["td"] = ParagraphStyle(
        "td", parent=s["body"], fontSize=7.9, leading=10, spaceAfter=0,
    )
    s["caption"] = ParagraphStyle(
        "caption", parent=s["body"], fontSize=7.8, leading=10,
        textColor=MUTED, alignment=TA_CENTER, spaceBefore=2, spaceAfter=8,
    )
    s["cover_title"] = ParagraphStyle(
        "cover_title", parent=s["body"], fontName=fonts.body_bold,
        fontSize=25, leading=30, textColor=BRAND, alignment=TA_CENTER,
    )
    s["cover_sub"] = ParagraphStyle(
        "cover_sub", parent=s["body"], fontSize=12.5, leading=17,
        textColor=INK, alignment=TA_CENTER,
    )
    s["cover_meta"] = ParagraphStyle(
        "cover_meta", parent=s["body"], fontSize=9, leading=14,
        textColor=MUTED, alignment=TA_CENTER,
    )
    # Estilo propio para el título "Índice": idéntico a h2 pero con otro
    # nombre, para que `afterFlowable` no lo registre dentro del propio índice.
    s["toc_head"] = ParagraphStyle("toc_head", parent=s["h2"])
    s["toc1"] = ParagraphStyle(
        "toc1", parent=s["body"], fontName=fonts.body_bold, fontSize=9.6,
        leading=15, spaceBefore=5,
    )
    s["toc2"] = ParagraphStyle(
        "toc2", parent=s["body"], fontSize=9, leading=13, leftIndent=14,
    )
    return s


# ── Plantilla del documento ──────────────────────────────────────────────────


class DocTemplate(BaseDocTemplate):
    """Portada + páginas de contenido, con índice de páginas reales.

    El índice necesita dos pasadas (`multiBuild`): la primera descubre en qué
    página cae cada título y la segunda lo imprime.
    """

    def __init__(self, path: Path, title: str, meta: str, fonts: Fonts):
        super().__init__(
            str(path),
            pagesize=A4,
            title=f"{SYSTEM_NAME} — {title}",
            author="Vladimir Acuña",
            subject="Documentación del sistema",
            leftMargin=MARGIN_X,
            rightMargin=MARGIN_X,
            topMargin=MARGIN_TOP,
            bottomMargin=MARGIN_BOTTOM,
        )
        self.doc_title = title
        self.doc_meta = meta
        self.fonts = fonts
        frame_cover = Frame(
            MARGIN_X, MARGIN_BOTTOM, CONTENT_W,
            PAGE_H - MARGIN_TOP - MARGIN_BOTTOM, id="cover",
        )
        frame_body = Frame(
            MARGIN_X, MARGIN_BOTTOM, CONTENT_W,
            PAGE_H - MARGIN_TOP - MARGIN_BOTTOM - 8 * mm, id="body",
        )
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame_cover]),
            PageTemplate(id="body", frames=[frame_body],
                         onPage=self._decorate),
        ])

    def _decorate(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setFont(self.fonts.body, 7.4)
        canvas.setFillColor(MUTED)
        top = PAGE_H - MARGIN_TOP + 5 * mm
        canvas.drawString(MARGIN_X, top, SYSTEM_NAME)
        canvas.drawRightString(PAGE_W - MARGIN_X, top, self.doc_title)
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_X, top - 2 * mm, PAGE_W - MARGIN_X, top - 2 * mm)
        bottom = MARGIN_BOTTOM - 6 * mm
        canvas.line(MARGIN_X, bottom + 4 * mm, PAGE_W - MARGIN_X, bottom + 4 * mm)
        canvas.drawString(MARGIN_X, bottom, self.doc_meta)
        canvas.drawRightString(PAGE_W - MARGIN_X, bottom, f"Página {doc.page - 1}")
        canvas.restoreState()

    def afterFlowable(self, flowable) -> None:
        """Notifica al índice cada título de nivel 1 y 2."""
        style = getattr(flowable, "style", None)
        if style is None or not isinstance(flowable, Paragraph):
            return
        if style.name == "h2":
            self.notify("TOCEntry", (0, plain(flowable.getPlainText()), self.page))
        elif style.name == "h3":
            self.notify("TOCEntry", (1, plain(flowable.getPlainText()), self.page))


# ── Conversión Markdown → flowables ──────────────────────────────────────────


class Renderer:
    def __init__(self, fonts: Fonts, styles: dict[str, ParagraphStyle],
                 diagrams: bool):
        self.f = fonts
        self.s = styles
        self.diagrams = diagrams
        self.warnings: list[str] = []
        self.diagram_count = 0
        self.table_count = 0

    # -- utilidades ---------------------------------------------------------

    def _mono_cols(self, size: float) -> int:
        """Cuántos caracteres monoespaciados caben en el ancho útil."""
        width = pdfmetrics.stringWidth("0", self.f.mono, size)
        return max(20, int((CONTENT_W - 12) / width))

    def _wrap_code(self, lines: list[str], size: float) -> list[str]:
        """Parte a mano las líneas largas: `Preformatted` no envuelve solo."""
        cols = self._mono_cols(size)
        out: list[str] = []
        for line in lines:
            line = line.replace("\t", "    ")
            while len(line) > cols:
                cut = line.rfind(" ", 0, cols)
                if cut < cols // 2:
                    cut = cols
                out.append(line[:cut])
                line = "  " + line[cut:].lstrip()
            out.append(line)
        return out

    # -- bloques ------------------------------------------------------------

    def table(self, rows: list[list[str]]) -> list:
        """Tabla que jamás desborda: anchos proporcionales al contenido,
        normalizados al ancho útil, y celdas que envuelven."""
        self.table_count += 1
        ncols = max(len(r) for r in rows)
        rows = [r + [""] * (ncols - len(r)) for r in rows]

        # Peso de cada columna: la mediana entre el máximo y el promedio de
        # longitudes evita que una sola celda enorme se coma la tabla.
        weights: list[float] = []
        floors: list[float] = []
        for c in range(ncols):
            cells = [plain(r[c]) for r in rows]
            lengths = [len(x) for x in cells] or [1]
            longest = max(lengths)
            average = sum(lengths) / len(lengths)
            weights.append(max(4.0, (longest + 2 * average) / 3))
            # Suelo: la palabra más larga de la columna, para que un
            # encabezado corto ("Cantidad") no se parta por la mitad.
            words = [w for cell in cells for w in cell.split()] or [""]
            widest = max(words, key=len)
            floors.append(
                min(
                    CONTENT_W * 0.30,
                    pdfmetrics.stringWidth(widest[:22], self.f.body_bold, 7.9) + 12,
                )
            )
        total = sum(weights)
        min_w = 16 * mm if ncols <= 4 else 11 * mm
        widths = [
            max(min_w, floors[c], CONTENT_W * weights[c] / total)
            for c in range(ncols)
        ]
        if sum(widths) > CONTENT_W:  # re-normaliza si los mínimos se pasaron
            scale = CONTENT_W / sum(widths)
            widths = [w * scale for w in widths]

        data = [[Paragraph(inline(cell, self.f), self.s["th"]) for cell in rows[0]]]
        for row in rows[1:]:
            data.append(
                [Paragraph(inline(cell, self.f), self.s["td"]) for cell in row]
            )
        table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, BRAND),
            ("GRID", (0, 0), (-1, -1), 0.25, RULE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CODE_BG]),
        ]))
        return [Spacer(1, 3), table, Spacer(1, 7)]

    def diagram(self, source: str) -> list:
        png = render_mermaid(source, self.diagrams)
        if png is None:
            self.warnings.append(
                "diagrama Mermaid emitido como código (mmdc no disponible o falló)"
            )
            lines = self._wrap_code(source.splitlines(), 7.0)
            return [
                Paragraph("<i>Diagrama (código Mermaid):</i>", self.s["caption"]),
                Preformatted("\n".join(lines), self.s["code"]),
            ]
        self.diagram_count += 1
        iw, ih = ImageReader(str(png)).getSize()
        max_w = CONTENT_W
        max_h = (PAGE_H - MARGIN_TOP - MARGIN_BOTTOM) * 0.78
        scale = min(max_w / iw, max_h / ih)
        return [
            Spacer(1, 4),
            Image(str(png), width=iw * scale, height=ih * scale, hAlign="CENTER"),
            Spacer(1, 8),
        ]

    # -- bucle principal ----------------------------------------------------

    def convert(self, text: str) -> tuple[list, str]:
        """Devuelve (flowables, título del documento)."""
        lines = text.replace("\r\n", "\n").split("\n")
        flow: list = []
        title = ""
        i = 0
        n = len(lines)

        while i < n:
            line = lines[i]
            stripped = line.strip()

            # Bloque cercado ```
            if stripped.startswith("```"):
                lang = stripped[3:].strip().lower()
                i += 1
                buf: list[str] = []
                while i < n and not lines[i].strip().startswith("```"):
                    buf.append(lines[i])
                    i += 1
                i += 1
                body = "\n".join(buf)
                if lang == "mermaid":
                    flow.extend(self.diagram(body))
                else:
                    wrapped = self._wrap_code(buf, 7.6)
                    flow.append(Preformatted("\n".join(wrapped), self.s["code"]))
                continue

            # Regla horizontal
            if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
                flow.append(Spacer(1, 5))
                flow.append(HRule())
                flow.append(Spacer(1, 5))
                i += 1
                continue

            # Encabezados
            heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if heading:
                level = len(heading.group(1))
                content = heading.group(2)
                if level == 1 and not title:
                    title = plain(content)
                    i += 1
                    continue  # el H1 ya está en la portada
                key = {1: "h1", 2: "h2", 3: "h3"}.get(level, "h4")
                flow.append(Paragraph(inline(content, self.f), self.s[key]))
                i += 1
                continue

            # Tabla
            if stripped.startswith("|") and i + 1 < n and re.match(
                r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]
            ):
                rows: list[list[str]] = []
                while i < n and lines[i].strip().startswith("|"):
                    raw = lines[i].strip().strip("|")
                    if not re.match(r"^[\s:|-]+$", raw):
                        rows.append([c.strip() for c in raw.split("|")])
                    i += 1
                if rows:
                    flow.extend(self.table(rows))
                continue

            # Cita
            if stripped.startswith(">"):
                buf = []
                while i < n and lines[i].strip().startswith(">"):
                    buf.append(lines[i].strip().lstrip(">").strip())
                    i += 1
                flow.append(Paragraph(inline(" ".join(buf), self.f), self.s["quote"]))
                continue

            # Lista (con o sin numeración, un nivel de anidado)
            if re.match(r"^(\s*)([-*+]|\d+\.)\s+", line):
                items, i = self._collect_list(lines, i)
                flow.extend(items)
                continue

            # Línea en blanco
            if not stripped:
                i += 1
                continue

            # Párrafo
            buf = []
            while i < n and lines[i].strip() and not re.match(
                r"^\s*(#{1,6}\s|[-*+]\s|\d+\.\s|\||>|```|-{3,}$)", lines[i]
            ):
                buf.append(lines[i].strip())
                i += 1
            if buf:
                flow.append(Paragraph(inline(" ".join(buf), self.f), self.s["body"]))
            else:
                i += 1
        return flow, title

    def _collect_list(self, lines: list[str], i: int) -> tuple[list, int]:
        out: list = []
        n = len(lines)
        while i < n:
            match = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", lines[i])
            if not match:
                if lines[i].strip() and lines[i].startswith(("   ", "\t")) and out:
                    # Continuación de la viñeta anterior.
                    i += 1
                    continue
                break
            indent, marker, content = match.group(1), match.group(2), match.group(3)
            i += 1
            # Absorbe las líneas de continuación de este ítem.
            while i < n and lines[i].strip() and not re.match(
                r"^\s*([-*+]|\d+\.)\s+", lines[i]
            ) and lines[i].startswith((" ", "\t")):
                content += " " + lines[i].strip()
                i += 1
            style = self.s["li2"] if len(indent) >= 2 else self.s["li"]
            bullet = marker if marker[0].isdigit() else "\u2022"
            out.append(
                Paragraph(inline(content, self.f), style, bulletText=bullet)
            )
        return out, i


class HRule(Spacer):
    """Regla horizontal fina, del ancho del marco."""

    def __init__(self) -> None:
        super().__init__(1, 3)

    def draw(self) -> None:  # pragma: no cover - dibujo
        self.canv.setStrokeColor(RULE)
        self.canv.setLineWidth(0.6)
        self.canv.line(0, 1, CONTENT_W, 1)


# ── Portada e índice ─────────────────────────────────────────────────────────


def cover(title: str, subtitle: str, version: str, commit: str,
          styles: dict[str, ParagraphStyle]) -> list:
    today = date.today().isoformat()
    return [
        Spacer(1, 52 * mm),
        Paragraph(SYSTEM_NAME, styles["cover_title"]),
        Spacer(1, 4 * mm),
        Paragraph("Documentación del sistema", styles["cover_meta"]),
        Spacer(1, 16 * mm),
        HRule(),
        Spacer(1, 7 * mm),
        Paragraph(title, styles["cover_sub"]),
        Spacer(1, 7 * mm),
        HRule(),
        Spacer(1, 14 * mm),
        Paragraph(subtitle, styles["cover_meta"]),
        Spacer(1, 22 * mm),
        Paragraph(
            f"Versión analizada: <b>{version}</b><br/>"
            f"Commit: <b>{commit}</b><br/>"
            f"Generado: <b>{today}</b><br/>"
            f"Licencia: Apache-2.0",
            styles["cover_meta"],
        ),
    ]


def toc_flowables(styles: dict[str, ParagraphStyle]) -> list:
    toc = TableOfContents()
    toc.levelStyles = [styles["toc1"], styles["toc2"]]
    toc.dotsMinLevel = 0
    return [
        Paragraph("Índice", styles["toc_head"]),
        Spacer(1, 3),
        toc,
        PageBreak(),
    ]


# ── Metadatos del repositorio ────────────────────────────────────────────────


def repo_version() -> str:
    pubspec = ROOT / "pubspec.yaml"
    if pubspec.is_file():
        for line in pubspec.read_text(encoding="utf-8").splitlines():
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip()
    return "desconocida"


def repo_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=15, check=True,
        )
        return out.stdout.strip() or "sin-git"
    except Exception:
        return "sin-git"


# ── Generación ───────────────────────────────────────────────────────────────


def first_paragraph(text: str) -> str:
    """Primer bloque (cita o párrafo) del documento, para la portada.

    Se toma el bloque COMPLETO, no la primera línea: los documentos abren con
    una cita de varias líneas y truncarla dejaría la portada a medias.
    """
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (not lines[i].strip() or lines[i].startswith("#")):
        i += 1
    buf: list[str] = []
    quote = i < len(lines) and lines[i].strip().startswith(">")
    while i < len(lines) and lines[i].strip():
        s = lines[i].strip()
        if quote and not s.startswith(">"):
            break
        buf.append(s.lstrip(">").strip() if quote else s)
        i += 1
    joined = plain(" ".join(buf))
    if not joined:
        return "Documentación técnica del sistema."
    return joined if len(joined) <= 320 else joined[:317].rstrip() + "…"


def build_pdf(md_path: Path, out_dir: Path, fonts: Fonts,
              styles: dict[str, ParagraphStyle], diagrams: bool,
              version: str, commit: str) -> tuple[bool, str]:
    text = md_path.read_text(encoding="utf-8")
    renderer = Renderer(fonts, styles, diagrams)
    body, title = renderer.convert(text)
    title = title or md_path.stem
    subtitle = first_paragraph(text)
    out_path = out_dir / f"{md_path.stem}.pdf"

    doc = DocTemplate(out_path, title, f"{SYSTEM_NAME} · v{version}", fonts)
    story: list = cover(title, subtitle, version, commit, styles)
    story.append(NextPageTemplate("body"))
    story.append(PageBreak())
    # El índice solo se justifica cuando hay varias secciones.
    if sum(1 for f in body if getattr(f, "style", None) is not None
           and f.style.name == "h2") >= 3:
        story.extend(toc_flowables(styles))
    story.append(Paragraph(title, styles["h1"]))
    story.extend(body)

    try:
        doc.multiBuild(story)
    except Exception as exc:  # pragma: no cover
        return False, f"{md_path.name}: ERROR al renderizar — {exc}"

    size_kb = out_path.stat().st_size / 1024
    note = (
        f"{out_path.name:<36} {size_kb:7.1f} KB  "
        f"tablas={renderer.table_count:<3} diagramas={renderer.diagram_count}"
    )
    if renderer.warnings:
        note += "  [" + "; ".join(sorted(set(renderer.warnings))) + "]"
    return True, note


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera los PDF de docs/system-documentation/."
    )
    parser.add_argument("--only", help="subcadena del nombre de archivo a generar")
    parser.add_argument("--no-diagrams", action="store_true",
                        help="no invocar mmdc; emitir el código Mermaid")
    parser.add_argument("--out", default=str(PDF_OUT), help="directorio de salida")
    parser.add_argument("--check", action="store_true",
                        help="solo informar del entorno y salir")
    args = parser.parse_args()

    fonts = register_fonts()
    mmdc = shutil.which("mmdc") or shutil.which("mmdc.cmd")

    print("── Entorno ───────────────────────────────────────────────")
    print(f"  reportlab      : OK")
    print(f"  fuente cuerpo  : {fonts.body}"
          f"{'' if fonts.unicode_ok else '  (¡sin DejaVu! glifos Unicode en riesgo)'}")
    print(f"  fuente código  : {fonts.mono}")
    print(f"  mermaid (mmdc) : {'OK — ' + mmdc if mmdc else 'NO ENCONTRADO'}")
    if args.check:
        return 0

    if not DOCS.is_dir():
        print(f"ERROR: no existe {DOCS}")
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    styles = build_styles(fonts)

    sources = sorted(DOCS.glob("*.md"))
    if args.only:
        sources = [p for p in sources if args.only in p.name]
    if not sources:
        print("ERROR: no hay documentos que generar.")
        return 2

    version = repo_version()
    commit = repo_commit()
    print(f"\n── Generando {len(sources)} PDF (v{version} · {commit}) ──")

    failures = 0
    for md in sources:
        ok, note = build_pdf(md, out_dir, fonts, styles,
                             not args.no_diagrams, version, commit)
        print(("  ✔ " if ok else "  ✘ ") + note)
        if not ok:
            failures += 1

    print("─────────────────────────────────────────────────────────")
    if failures:
        print(f"FALLARON {failures} de {len(sources)} documentos.")
        return 1
    print(f"{len(sources)} PDF generados en {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
