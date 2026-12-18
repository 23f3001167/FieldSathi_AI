from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.pdfgen.canvas import Canvas

p = Path("data/synthetic_samples")
p.mkdir(exist_ok=True, parents=True)
for label in ["A102", "A120", "SITE"]:
    im = Image.new("RGB", (640, 320), "#e3e7ed")
    d = ImageDraw.Draw(im)
    if label == "SITE":
        for x in range(6):
            for y in range(3):
                d.rectangle(
                    (x * 105, y * 105, x * 105 + 99, y * 105 + 99), fill="#183753"
                )
    else:
        d.text(
            (97, 56),
            label,
            font=ImageFont.truetype(
                "arial.ttf" if Path("C:/Windows").exists() else "DejaVuSans.ttf", 170
            ),
            fill="black",
        )
    im.save(p / (label + ".png"))
    if label == "A102":
        im.filter(ImageFilter.GaussianBlur(19)).save(p / "blur.png")
c = Canvas(str(p / "order.pdf"))
c.drawString(55, 750, "Synthetic work order | Serial number A102")
c.save()
