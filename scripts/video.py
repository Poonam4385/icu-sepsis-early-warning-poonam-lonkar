import subprocess as sp, fitz, textwrap, wave
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

w = Path("data/interim/video")
w.mkdir(exist_ok=True)
c = Canvas(str(w / "frames.pdf"), pagesize=(1280, 720))
captions = []
for n, line in enumerate(Path("reports/walkthrough.txt").read_text().splitlines()):
    k, title, txt = line.split("|")
    img = (
        f"dashboard/view{k[1:]}.png"
        if k.startswith("v")
        else f"reports/figures/F{k}.png"
    )
    c.setFillColor(HexColor("#123449"))
    c.rect(0, 0, 1280, 720, fill=1, stroke=0)
    c.setFillColor(HexColor("#85ded0"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(
        32,
        682,
        f"ICU    /    {n + 1:02}   OF   20       +       CAPSTONE WALKTHROUGH                                          POONAM SUNIL LONKAR     /     EDUCATION ONLY",
    )
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 32)
    c.drawString(32, 625, title)
    c.rect(32, 44, 820, 551, fill=1, stroke=0)
    c.drawImage(img, 40, 53, 804, 532, preserveAspectRatio=True)
    c.setFont("Helvetica", 21)
    for j, s in enumerate(textwrap.wrap(txt, 35)):
        c.drawString(881, 564 - j * 29, s)
    c.setFillColor(HexColor("#85ded0"))
    c.rect(32, 19, (n + 1) * 60, 4, fill=1, stroke=0)
    c.showPage()
    captions.append(txt)
c.save()
for i, page in enumerate(fitz.open(w / "frames.pdf")):
    page.get_pixmap().save(w / f"{i}.png")

sp.run(["ffmpeg","-loglevel","error","-y","-framerate","1/30","-i",str(w/"%d.png"),"-vf","fps=2","-t","600","-an","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","ICU_Visuals.mp4"],check=True)
