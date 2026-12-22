"""Export figures 2.1 and 2.8 from the slides of report2/so-do-chuong-3.pptx.

    uv run --no-project --with pillow python report2/scripts/ve_hinh_chuong_2.py

Edit the slides in PowerPoint, save, then run this. It reads slide 44 (figure 2.1) and slide 37
(figure 2.8) through Microsoft PowerPoint, trims the white margins and writes PNGs to report2/hinh/.
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

REPORT = Path(__file__).resolve().parents[1]
DECK = REPORT / "so-do-chuong-3.pptx"
FIGURES = {44: "hinh-2-1-kien-truc-tong-the", 37: "hinh-2-8-phan-hoi-thuc-thi"}

EXPORT = f"""
with timeout of 90 seconds
tell application "Microsoft PowerPoint"
 set wasOpen to (name of every presentation) contains "{DECK.name}"
 if not wasOpen then
  open POSIX file "{DECK}"
  delay 2
 end if
 save presentation "{DECK.name}" in (POSIX file "%s") as save as PDF
 if not wasOpen then close presentation "{DECK.name}" saving no
end tell
end timeout"""


def main():
    with tempfile.TemporaryDirectory(dir=REPORT / "hinh") as tmp:
        pdf = Path(tmp) / "slide.pdf"
        subprocess.run(["osascript", "-e", EXPORT % pdf], check=True, timeout=100)
        for page, name in FIGURES.items():
            png = Path(tmp) / name
            subprocess.run(
                ["pdftoppm", "-r", "200", "-f", str(page), "-l", str(page), "-singlefile", "-png", str(pdf), str(png)],
                check=True,
            )
            image = Image.open(f"{png}.png").convert("RGB")
            x0, y0, x1, y1 = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
            image = image.crop((max(x0 - 12, 0), max(y0 - 12, 0), x1 + 12, y1 + 12))
            image.save(REPORT / "hinh" / f"{name}.png", dpi=(300, 300))
            print(name, image.size)


if __name__ == "__main__":
    main()
