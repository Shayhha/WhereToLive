"""Turn docs/report.md into docs/report.pdf, the report we submit (at most 5 pages).

    python docs/build_report.py

Needs the markdown package (in requirements.txt) and Microsoft Edge or Google Chrome, which
prints the page to PDF. It also writes docs/report.html, which any browser can open.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

DOCS = Path(__file__).resolve().parent

STYLE = """
@page { size: A4; margin: 14mm 15mm 13mm 15mm; }
body { font-family: "Segoe UI", Helvetica, Arial, sans-serif; font-size: 10pt; line-height: 1.33;
       color: #111; margin: 0; }
h1 { font-size: 16pt; margin: 0 0 2pt; }
h1 + p { margin-top: 0; color: #444; font-size: 9pt; }
h2 { font-size: 12pt; margin: 9pt 0 3pt; border-bottom: 1px solid #bbb; padding-bottom: 1pt; }
h3 { font-size: 10.2pt; margin: 7pt 0 2pt; }
p { margin: 3pt 0; text-align: justify; }
ul { margin: 3pt 0; padding-left: 15pt; }
li { margin: 1pt 0; text-align: justify; }
table { border-collapse: collapse; margin: 4pt 0; font-size: 8.9pt; width: 100%; }
th, td { border: 1px solid #c8c8c8; padding: 1.6pt 4pt; text-align: left; vertical-align: top; }
th { background: #f0f0f0; }
code { font-family: Consolas, monospace; font-size: 8.6pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 4pt 6pt; margin: 4pt 0;
      font-size: 8.2pt; line-height: 1.25; page-break-inside: avoid; }
pre code { font-size: 8.2pt; }
a { color: #0645ad; text-decoration: none; }
figure { margin: 5pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; }
figure img.screen { width: 52%; border: 1px solid #ccc; }
figcaption { font-size: 8.4pt; color: #444; margin-top: 2pt; }
tr { page-break-inside: avoid; }
h2, h3 { page-break-after: avoid; }
"""


def html_of(text):
    body = markdown.markdown(text, extensions=["tables", "fenced_code"])
    # An image alone in a paragraph becomes a figure, and its alt text the caption.
    def figure(match):
        tag = match.group(1)
        src = re.search(r'src="([^"]+)"', tag).group(1)
        alt = re.search(r'alt="([^"]*)"', tag).group(1)
        extra = ' class="screen"' if src.endswith(".jpg") else ""
        return f'<figure><img src="{src}" alt=""{extra}><figcaption>{alt}</figcaption></figure>'

    body = re.sub(r"<p>(<img [^>]+>)</p>", figure, body)
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>WhereToLive report</title>' \
           f"<style>{STYLE}</style></head><body>{body}</body></html>"


def browser():
    candidates = [
        shutil.which("msedge"), shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"), shutil.which("chromium"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    sys.exit("Edge or Chrome is needed to print the PDF. docs/report.html was written.")


def main():
    html_file = DOCS / "report.html"
    pdf_file = DOCS / "report.pdf"
    html_file.write_text(html_of((DOCS / "report.md").read_text("utf-8")), "utf-8")
    subprocess.run(
        [browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf_file}", html_file.as_uri()],
        check=True, capture_output=True,
    )
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf_file.read_bytes()))
    print(f"{pdf_file.name}: {pages} pages" + ("" if pages <= 5 else "  (the limit is 5)"))


if __name__ == "__main__":
    main()
