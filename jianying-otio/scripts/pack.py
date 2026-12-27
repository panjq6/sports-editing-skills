"""Local OTIOZ writer for the Jianying subset. No network, launch, or agent calls."""
import argparse
import json
import math
import re
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4
from zipfile import ZipFile

EXT = {"video": {".mp4", ".mov", ".m4v", ".mkv"},
       "image": {".jpg", ".jpeg", ".png", ".webp"},
       "audio": {".wav", ".m4a", ".mp3", ".aac", ".flac"}}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def fields(obj, allowed):
    check(isinstance(obj, dict), "expected object")
    extra = set(obj) - set(allowed.split())
    check(not extra, f"unsupported fields: {extra}")


def integer(value, minimum=0):
    check(type(value) is int and minimum <= value <= 2**53-1, "invalid time or size")
    return value


def number(value):
    check(type(value) in (int, float) and math.isfinite(value), "invalid number")
    return value


def pack(plan, dest):
    doc = json.loads(plan.read_text(encoding="utf8"))
    fields(doc, "name width height rate tracks")
    name = doc["name"].strip()
    check(name and len(name) <= 100 and not re.search(r'[/\\:\x00-\x1f]', name), "invalid title")
    rate = integer(doc.get("rate", 1000), 1)
    check(rate <= 1000000, "rate > 1 MHz")
    canvas = {k: integer(doc[k], 1) for k in ("width", "height")}
    tracks, files = [], {}

    def span(start, length):
        def rt(n):
            return dict(OTIO_SCHEMA="RationalTime.1", value=n, rate=rate)
        return dict(OTIO_SCHEMA="TimeRange.1", start_time=rt(start), duration=rt(length))

    def reference(c, kind):
        if kind == "text":
            value = c["text"]
            check(isinstance(value, str) and value.strip(), "empty text")
            size = number(c.get("size", 8))
            check(size > 0, "nonpositive font size")
            style = dict(material_id=str(uuid4()), text=value, font_size=size,
                         alignment="center", text_color="#FFFFFF", bold_width=.008,
                         border=dict(color="#10203B", width=.045))
            return dict(OTIO_SCHEMA="MissingReference.1", name=value[:60],
                        metadata={"jianying": style})
        p = (plan.parent / c["file"]).resolve(strict=True)
        check(p.suffix.lower() in EXT[kind] and p.is_file() and p.stat().st_size,
              f"unsupported or empty local media: {p.name}")
        if p not in files:
            files[p] = (f"media/m{len(files):04d}{p.suffix.lower()}", str(uuid4()))
        url, uid = files[p]
        return dict(OTIO_SCHEMA="ExternalReference.1", target_url=url, name=p.name,
                    metadata={"jianying": {"material_id": uid}})

    def clip(c, kind, length):
        allowed = "at duration type "
        allowed += "text size " if kind == "text" else "file "
        if kind in ("video","audio"):
            allowed += "in volume "
        if kind != "audio":
            allowed += "x y scale"
        fields(c, allowed)
        ref = reference(c, kind)
        edit = {}
        if "volume" in c:
            edit["volume"] = number(c["volume"])
            check(edit["volume"] >= 0, "negative gain")
        if kind == "text" or any(k in c for k in ("x","y","scale")):
            scale = number(c.get("scale", 1))
            check(scale > 0, "nonpositive scale")
            edit["clip"] = dict(transform=dict(x=number(c.get("x", 0)),
                                               y=number(c.get("y", -.65 if kind=="text" else 0))),
                                scale=dict(x=scale, y=scale))
        result = dict(OTIO_SCHEMA="Clip.2", name=ref["name"],
                      media_references={"DEFAULT_MEDIA": ref},
                      active_media_reference_key="DEFAULT_MEDIA",
                      source_range=span(integer(c.get("in", 0)), length))
        if edit:
            result["metadata"] = {"jianying": edit}
        return result

    end = 0
    for row in doc["tracks"]:
        fields(row, "name clips")
        children, cursor, mode = [], 0, None
        for c in row["clips"]:
            kind = c["type"]
            check(kind in (*EXT, "text"), "unsupported clip type")
            group = "Audio" if kind == "audio" else "Video"
            check(mode in (None, group), "separate audio and visual tracks")
            mode = group
            at = integer(c.get("at", cursor))
            length = integer(c["duration"], 1)
            check(at >= cursor, "overlap on same track; add another track")
            if at > cursor:
                children.append(dict(OTIO_SCHEMA="Gap.1", source_range=span(0, at-cursor)))
            children.append(clip(c, kind, length))
            cursor = at + length
        check(children, "empty track")
        end = max(end, cursor)
        tracks.append(dict(OTIO_SCHEMA="Track.1", name=row.get("name",""), kind=mode,
                           children=children))
    check(tracks and end/rate < 9e9, "empty or invalid timeline")
    content = dict(OTIO_SCHEMA="Timeline.1", name=name,
                   metadata={"jianying": {"canvas": canvas}},
                   tracks=dict(OTIO_SCHEMA="Stack.1", children=tracks))
    check(dest.suffix==".otioz" and not dest.is_symlink(), "choose new .otioz path")
    with ZipFile(dest, "x", allowZip64=True) as z:
        z.writestr("content.otio", json.dumps(content, ensure_ascii=False, allow_nan=False))
        for src,(key,_) in files.items():
            z.write(src,key)
    with ZipFile(dest) as z:
        check(z.testzip() is None and json.loads(z.read("content.otio"))==content,
              "archive readback failed; do not import")
        for src,(key,_) in files.items():
            check(z.getinfo(key).file_size==src.stat().st_size, "source size changed")
    return dict(name=name, tracks=len(tracks), files=len(files), seconds=end/rate,
                package=str(dest.absolute()))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("plan", type=Path)
    args.add_argument("destination", type=Path)
    args.add_argument("--print-uri", action="store_true", help="Print only; never launches editor")
    opts = args.parse_args()
    result = pack(opts.plan.resolve(),opts.destination)
    if opts.print_uri:
        entry = dict(sence="main", feature="import_otio",
                     feature_context={"otioz_url": str(opts.destination.resolve())})
        uri = "videocut://com.ies.videocut/uganchor/anchor_point/import_otio?featureEntry="
        result["import_uri"] = uri + quote(json.dumps(entry, ensure_ascii=False, separators=(",",":")), safe="")
    print(json.dumps(result, ensure_ascii=False))
