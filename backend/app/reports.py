import datetime
import io
import textwrap
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


def pdf(d):
    stream = io.BytesIO()
    c = Canvas(stream, pagesize=A4)
    y = 0
    regular = "Helvetica"
    for path in [
        "C:/Windows/Fonts/Nirmala.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont("body", path))
            regular = "body"
            break

    def stamp(a):
        return datetime.datetime.fromtimestamp(a, datetime.UTC).isoformat(
            timespec="seconds"
        )

    def line(a, b=False):
        nonlocal y
        face = "Helvetica-Bold" if b else regular
        for part in textwrap.wrap(str(a), 66 if b else 76):
            if y < 56:
                if y:
                    c.showPage()
                c.setFillColorRGB(0.04, 0.13, 0.23)
                c.rect(0, 770, 600, 80, fill=1, stroke=0)
                c.setFillColorRGB(1, 0.84, 0.2)
                c.setFont("Helvetica-Bold", 16)
                c.drawString(35, 800, "FieldSathi AI    /    Evidence review")
                c.setFont("Helvetica", 10)
                c.drawString(
                    36, 781, "Documentation only  |  No professional certification"
                )
                c.setFillColorRGB(0.1, 0.2, 0.3)
                c.drawString(35, 25, d["id"] + "    /    " + str(c.getPageNumber()))
                y = 740
            c.setFont(face, 11 if b else 10)
            c.drawString(36, y, part)
            y -= 17 if b else 14
        y -= 4

    line(d["title"], True)
    p = d["pack"]
    line(f"{d['organization']} / {d['worker']} / {stamp(d['created'])}")
    line(f"{p['title']} v{p['version']} - {p['description']}")
    line(f"{d['status']} / {d['readiness']}% / {d['next']}", True)
    line(
        "Calculation "
        + d["calculation"]
        + " | Outstanding "
        + str(d["pending"])
        + " | Conflicts "
        + str(d["conflicts"])
        + " | Expert "
        + str(d["open"])
    )
    for f in d["fields"].values():
        line(f["label"] + " / " + str(f["value"]), True)
        line(
            (f["reason"] or "Rule passed")
            + " | Confirmed "
            + str(f["confirmed"])
            + " | "
            + f.get("evidence", "No file")
        )
    line("Source register and review history", True)
    for e in d["history"]:
        line(stamp(e["at"]) + " / " + e["actor"] + " / " + e["action"], True)
        if e["action"] == "capture":
            line(
                f"{e['field']} • {e['method']} • {e['value']} • {e['confidence']} • {e['reason']}"
            )
            line(e["evidence"] + " SHA256 " + e["digest"])
            line(e["text"][:450])
            for x in e["pages"]:
                line("Page " + str(x["page"]) + " / " + x["text"][:160])
        else:
            line(
                e.get("comment", "")
                + " "
                + e.get("field", "")
                + " "
                + str(e.get("value", ""))
            )
    c.save()
    return stream.getvalue()
