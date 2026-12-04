"""Render a course document to PDF in the same style as the final specification.

Uses the same optional tools as render.py (see its docstring):

    uv run --with playwright==1.65.2 python docs/course/render_report.py \\
        /tmp/commerce-pdf-tools docs/course/final-report.md "Final report"

Split pages with <!-- page --> markers. The script stops if a page overflows.
Set PDF_BROWSER_CHANNEL=chrome to use installed Google Chrome.
"""

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

STYLE = """
* { box-sizing:border-box }
@page {size: letter; margin:0}
html, body { margin:0; background:white; }
body {color:#1a2630; font-family:Arial, Helvetica, sans-serif; }
.page {width:8.5in; height:11in; padding:32px 48px 38px; position:relative; break-after:page; }
.page:last-child {break-after:auto}
header {display:flex; justify-content:space-between; text-transform:uppercase; font:700 11px Arial; letter-spacing:1.5px; color:#27565c; border-bottom:2px solid #297e7c; padding-bottom:10px; margin-bottom:17px}
footer {position:absolute; left:48px; right:48px; bottom:23px; color:#526368; padding-top:8px; border-top:1px solid #adc5c5; display:flex; justify-content:space-between; font-size:10px; letter-spacing:0.6px;}
h1 {font: bold 31px/1.05 Georgia,'Times New Roman',serif; letter-spacing:-1px; margin:0 0 10px; color:#143842;}
h1+p {font-size:12.6px; color:#38656b; font-weight:bold; margin:-3px 0 10px;}
h2 {font:bold 18.5px/1.1 Georgia,serif; margin:15px 0 6px; color:#154851;}
h3 {font:bold 13.6px/1.16 Arial,sans-serif; margin:10px 0 3px; color:#1c4f58;}
p, td, th, li {font-size:12.4px; line-height:1.36;}
p {margin:5px 0;}
ul {margin:4px 0; padding-left:18px;}
table {border-collapse:collapse; width:100%; margin:6px 0;}
td,th {text-align:left; vertical-align:top; padding:3.5px 8px; border-bottom:1px solid #d5e0e0;}
thead th {background:#e2eded; color:#1c474e; font-size:11.5px;}
code {font:11.4px Menlo, Consolas, monospace; color:#1c474e;}
blockquote {margin:6px 0; padding:2px 10px; border-left:3px solid #297e7c; background:#eef4f4;}
a {color:#126567;}
"""

parser = argparse.ArgumentParser(description="Render a course document in the final-spec style")
parser.add_argument("tool_directory", type=Path, help="npm prefix containing markdown-it")
parser.add_argument("source", type=Path, help="Markdown file; the PDF is written beside it")
parser.add_argument("label", help="Right-hand header text, for example 'Final report'")
args = parser.parse_args()
pages = args.source.read_text().split("<!-- page -->")
out = args.source.with_suffix(".pdf")

with sync_playwright() as p:
    browser = p.chromium.launch(channel=os.getenv("PDF_BROWSER_CHANNEL"), headless=True)
    page = browser.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=1)
    page.set_content(f'<!doctype html><html lang="en"><head><title>E-commerce Operations Agent | {args.label}</title><style>{STYLE}</style></head><body></body></html>')
    page.add_script_tag(path=str(args.tool_directory.resolve() / "node_modules/markdown-it/dist/markdown-it.min.js"))
    page.evaluate(
        """({pages, label}) => {
            const md = window.markdownit({html: false});
            pages.forEach((text, i) => {
                const s = document.createElement('section');
                s.className = 'page';
                s.innerHTML = '<header><span>Commerce Lens</span><span>' + label + '</span></header><main>'
                    + md.render(text) + '</main><footer><span>DSC 200 · Fall 2026</span><span>'
                    + (i + 1) + ' / ' + pages.length + '</span></footer>';
                document.body.appendChild(s);
            });
        }""",
        {"pages": pages, "label": args.label},
    )
    free = page.locator(".page").evaluate_all(
        "ss => ss.map(s => s.querySelector('footer').getBoundingClientRect().top - s.querySelector('main').getBoundingClientRect().bottom)"
    )
    for number, space in enumerate(free, 1):
        if space < 10:
            raise SystemExit(f"Page {number} exceeds its text area by {10 - space:.0f}px. Shorten it or move the page marker.")
    page.emulate_media(media="print")
    page.pdf(path=str(out), prefer_css_page_size=True, print_background=True, tagged=True)
    print(f"Rendered {len(pages)} pages to {out.name}; free space per page: {[round(x) for x in free]}")
    browser.close()
