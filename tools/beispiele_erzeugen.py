"""Erzeugt Beispieldokumente für Tests, Screenshots und Vorführungen.

Alle Inhalte sind frei erfunden. Aufruf:
    .venv\\Scripts\\python.exe tools\\beispiele_erzeugen.py [Zielordner]
"""
from __future__ import annotations

import sys
from pathlib import Path

DOCS = {
    "Mietvertrag Bürofläche Hauptstraße.pdf": [
        "Mietvertrag für Gewerberäume\n\nZwischen der Muster Immobilien GmbH (Vermieter) und der Beispiel AG (Mieter) "
        "wird folgender Mietvertrag über die Bürofläche in der Hauptstraße 12 geschlossen.",
        "§ 3 Kündigung\n\nDas Mietverhältnis kann von beiden Seiten mit einer Frist von sechs Monaten zum "
        "Quartalsende gekündigt werden. Die Kündigung bedarf der Schriftform.\n\n§ 4 Miete\n\nDie monatliche "
        "Kaltmiete beträgt 2.450 Euro zuzüglich Nebenkosten.",
    ],
    "Wartungsprotokoll Heizungsanlage 2026.pdf": [
        "Wartungsprotokoll\n\nAm 14. März 2026 wurde die Gasheizung im Keller gewartet. Der Brenner wurde "
        "gereinigt, der Abgaswert gemessen und das Ausdehnungsgefäß geprüft. Nächste Wartung: März 2027.",
    ],
}

WORD = {
    "Protokoll Teamsitzung Oktober.docx": [
        "Protokoll der Teamsitzung vom 12. Oktober 2026",
        "Teilnehmende: Vertrieb, Buchhaltung, Geschäftsführung.",
        "Beschluss: Die Urlaubsplanung für das kommende Jahr muss bis Ende November eingereicht werden.",
        "Die neuen Laptops für den Außendienst werden im Dezember ausgeliefert.",
    ],
    "Angebot Webseite Bäckerei Sonnenschein.docx": [
        "Angebot Nr. 2026-117",
        "Erstellung einer responsiven Webseite mit Online-Speisekarte und Kontaktformular.",
        "Gesamtpreis: 3.900 Euro netto. Das Angebot ist 30 Tage gültig.",
    ],
}


def _pdf_text(pages: list[str]) -> bytes:
    """Minimale PDF mit echtem Text (Helvetica, WinAnsi für Umlaute)."""
    objects: list[bytes] = []
    kids = []
    font_id = 3
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"")  # Platzhalter Pages
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for text in pages:
        lines = []
        for para in text.split("\n"):
            words, line = para.split(" "), ""
            for w in words:
                if len(line) + len(w) > 85:
                    lines.append(line)
                    line = w
                else:
                    line = (line + " " + w).strip()
            lines.append(line)
        body = "BT /F1 11 Tf 14 TL 60 780 Td " + " ".join(
            "(" + l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") '" for l in lines
        ) + " ET"
        stream = body.encode("cp1252")
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        content_id = len(objects)
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
            % (font_id, content_id)
        )
        kids.append(len(objects))
    objects[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % len(kids)
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def _scan_pdf(path: Path, text: str) -> None:
    """Bild-PDF ohne Textebene – simuliert ein eingescanntes Dokument."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1654, 2339), "white")  # A4 bei 200 dpi
    draw = ImageDraw.Draw(img)
    font = None
    for name in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(name, 44)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default(size=44)
    y = 200
    for line in text.split("\n"):
        draw.text((150, y), line, fill="black", font=font)
        y += 70
    img.save(path, "PDF", resolution=200.0)


def build(target: Path) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    sub = target / "Verträge"
    sub.mkdir(exist_ok=True)
    for name, pages in DOCS.items():
        (sub if "Mietvertrag" in name else target).joinpath(name).write_bytes(_pdf_text(pages))

    _scan_pdf(target / "Rechnung Elektro Schmidt (Scan).pdf",
              "Rechnung Nr. 4711\nElektro Schmidt GmbH\n\nAustausch Sicherungskasten\nund Prüfung der Leitungen\n\n"
              "Betrag: 1.280,00 Euro\nZahlbar innerhalb von 14 Tagen")

    from pypdf import PdfReader, PdfWriter

    secret = target / "Gehaltsabrechnung (geschützt).pdf"
    secret.write_bytes(_pdf_text(["Vertraulich: Gehaltsabrechnung Dezember"]))
    writer = PdfWriter(clone_from=PdfReader(str(secret)))
    writer.encrypt(user_password="geheim", owner_password="geheim", algorithm="RC4-128")
    with secret.open("wb") as f:
        writer.write(f)

    (target / "Defekt.pdf").write_bytes(b"%PDF-1.4\nkaputt")
    (target / "Passwortgeschützt.docx").write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 504)

    import docx

    for name, paragraphs in WORD.items():
        d = docx.Document()
        for p in paragraphs:
            d.add_paragraph(p)
        d.save(target / name)

    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventar"
    ws.append(["Gerät", "Standort", "Seriennummer", "Garantie bis"])
    ws.append(["Laserdrucker", "Empfang", "LD-88123", "2027-05-31"])
    ws.append(["Beamer", "Besprechungsraum", "BM-55410", "2026-11-30"])
    ws.append(["Kaffeevollautomat", "Küche", "KV-20077", "2028-01-15"])
    wb.create_sheet("Lieferanten").append(["Büromaterial Meyer", "Hamburg", "Kundennummer 33891"])
    wb.save(target / "Inventarliste Büro.xlsx")
    return target


if __name__ == "__main__":
    out = build(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("beispieldaten"))
    print(f"Beispieldaten in {out.resolve()}")
