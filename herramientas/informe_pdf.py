"""Genera docs/informe_tecnico.pdf a partir de docs/05_informe_tecnico.md (prompt 23).

Convierte el Markdown a HTML con la librería `markdown` y lo imprime a PDF con el Chromium de Playwright, el mismo
que usan las pruebas de interfaz. Las imágenes se cargan desde docs/capturas/ con rutas relativas.

    python herramientas/informe_pdf.py
"""
import re
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent / "docs"
ORIGEN = DOCS / "05_informe_tecnico.md"
DESTINO = DOCS / "informe_tecnico.pdf"

ESTILO = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: "DejaVu Sans", "Segoe UI", Arial, sans-serif; font-size: 9.5pt; line-height: 1.4; color: #222; }
h1 { font-size: 18pt; color: #1b4d3e; border-bottom: 2px solid #1b4d3e; padding-bottom: 4pt; }
h2 { font-size: 13.5pt; color: #1b4d3e; margin-top: 18pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt;
     break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 8.5pt; break-inside: auto; }
tr { break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #e8f0ec; }
code { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 8pt; background: #f3f3f3; padding: 0 2pt;
       overflow-wrap: anywhere; }
pre { background: #f3f3f3; padding: 6pt; font-size: 8pt; white-space: pre-wrap; }
pre code { background: none; }
blockquote { border-left: 3px solid #1b4d3e; margin: 6pt 0; padding: 2pt 8pt; color: #444; background: #f7faf8; }
img { max-width: 100%; border: 1px solid #ccc; margin-top: 4pt; break-inside: avoid; }
p.pie { font-size: 8pt; color: #555; text-align: center; margin-top: 2pt; }
a { color: #1b4d3e; }
"""


def main() -> None:
    cuerpo = markdown.markdown(ORIGEN.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
    # El texto alternativo de cada imagen se muestra también como pie
    cuerpo = re.sub(r'(<img alt="([^"]*)"[^>]*>)', r'\1<p class="pie">\2</p>', cuerpo)
    html = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>{ESTILO}</style></head>' \
           f"<body>{cuerpo}</body></html>"
    temporal = DOCS / "_informe_tecnico.html"
    temporal.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as p:
            navegador = p.chromium.launch()
            pagina = navegador.new_page()
            pagina.goto(temporal.as_uri())
            pagina.pdf(path=str(DESTINO), format="A4", print_background=True, display_header_footer=True,
                       header_template="<span></span>",
                       footer_template='<div style="font-size:7pt;width:100%;text-align:center;color:#777">'
                                       'Informe técnico, actividad 2 · página <span class="pageNumber"></span> de '
                                       '<span class="totalPages"></span></div>',
                       margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
            navegador.close()
    finally:
        temporal.unlink(missing_ok=True)
    print(f"Generado {DESTINO.relative_to(DOCS.parent)}")


if __name__ == "__main__":
    main()
