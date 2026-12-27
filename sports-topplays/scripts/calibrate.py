"""Local synthetic layout probes. No private footage, media inputs or network."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw
from series import WIDE, TALL, INK, PAPER, ACCENT, card, corner, caption, dot, write

def court(size, phase):
    w, h = size
    im = Image.new("RGB", size, "#116959")
    d = ImageDraw.Draw(im)
    for y in (.29, .57, .85):
        d.line((0, h*y, w, h*y), "#9EBFB0", 6)
    for x in (.14, .48, .86):
        d.line((w*x, .29*h, w*(x-.11), .85*h), "#9EBFB0", 6)
    d.line((0, .56*h, w, .56*h), INK, 14)
    def pos(t):
        return round(w*(.18+.59*t)), round(h*(.69-.30*t-.17*4*t*(1-t)))
    d.line([pos(i/100) for i in range(round(100*phase)+1)], PAPER, 6)
    dot(im, *pos(phase), 32)
    return im

def panel(size):
    w, h = size
    wide = w > h
    name = "抢出半步"
    clean = court(size, .43)
    frames = [card(clean, name, 5, 5, t, tag="PLAY") for t in (.065, .65)]
    for review in (False, True):
        if review:
            im = Image.new("RGB", size, INK)
            box = (936, 620) if wide else (980, 578)
            for k, t in enumerate((.3, .82)):
                xy = (16+k*952, 208) if wide else (50, 298+k*600)
                im.paste(court(box, t), xy)
        else:
            im = court(size, .76)
        im = Image.alpha_composite(im.convert("RGBA"), corner(
            size, name, 5, replay="REVIEW" if review else "", context="示意"))
        line = "提前占住中路，才有变线的空间" if review else "看触球前的站位"
        frames.append(Image.alpha_composite(im, caption(size, line, review)).convert("RGB"))
    tw, th = (640, 360) if wide else (360, 640)
    cols = 2 if wide else 4
    board = Image.new("RGB", (cols*(tw+12)+12, (4//cols)*(th+56)+12), INK)
    for i, (im, title) in enumerate(zip(frames, ["揭幕", "落版", "实况", "对照"])):
        x, y = 12+i%cols*(tw+12), 12+i//cols*(th+56)
        board.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        write(board, x+tw//2, y+th+22, title+"  /  示意", 23)
    return board

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory")
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    # 60 fps. Each list: entrance, action, reaction, optional review.
    plans = {"wide": (WIDE, [66, 246, 57, 0], [96, 310, 72, 270]),
             "tall": (TALL, [81, 360, 67, 0], [102, 353, 72, 360])}
    timing = {"fps": 60, "units": "frames", "order": ["entry", "action", "reaction", "review"],
              "entry_keys": {"wipe_end": .13, "number_settled": .24, "fade_start": .93}}
    for key, (size, short, feature) in plans.items():
        panel(size).save(out/(key+".png"))
        timing[key] = {"short":short, "feature":feature}
    (out/"timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
