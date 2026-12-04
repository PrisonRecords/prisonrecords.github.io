"""Offline, original cartoon motion graphics for the bilingual Prison Money course.

Use the installed voice, Pillow, and Qt runtimes for their corresponding phases.
No network, package installation, publication, portrait imitation, or stock art.
The graphics are schematic illustrations; source claims live in the manifest.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import wave

sys.dont_write_bytecode = True
SCHEMA = "prison-money-course/1"
OWNER = "prison-money-case-files-renderer/1"
W, H, FPS = 1080, 1920, 24
INK, PAPER = "#18212a", "#fff7e7"
COLORS = ["#ffcb44", "#6fd7ce", "#bba4ff", "#ff9a7b"]
VOICES = {"en": {"name": "af_heart", "language": "en-us", "speed": 1.03},
          "es": {"name": "ef_dora", "language": "es", "speed": 1.03}}
SUPPORTED_ICONS = frozenset("coin money dollar cash official politician governor president chair worker person people family prisoner human bed prison jail company corporate business llc vault law doc contract file check policy store food shop scales oversight court vote ballot time clock history state government capitol bank shield shielded lock network ownership boxes question".split())


def digest(p):
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def canonical(x):
    return (json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_json(p, x):
    p = Path(p)
    tmp = p.with_suffix(p.suffix + ".writing")
    tmp.write_bytes(canonical(x))
    tmp.replace(p)


def stamp(t, sep="."):
    ms = round(t * 1000)
    hr, ms = divmod(ms, 3600000)
    mn, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{hr:02}:{mn:02}:{sec:02}{sep}{ms:03}"


def render_context(m, film):
    """Bind manifest-level labels that affect rendered pixels."""
    return hashlib.sha256(canonical({"release_id": m["release_id"],
        "course_title": m["course_title"][film["language"]]})).hexdigest()


def load(args):
    actual = digest(args.manifest)
    assert not args.manifest_sha256 or actual == args.manifest_sha256, "Script changed after freeze"
    m = json.loads(args.manifest.read_text("utf-8-sig"))
    assert m["schema"] == SCHEMA
    assert re.fullmatch(r"course-[a-z0-9-]+", m["release_id"])
    if args.phase != "check":
        assert m.get("frozen") is True and args.manifest_sha256, "Frozen script and hash required"
    assert isinstance(m.get("course_title"), dict)
    assert all(isinstance(m["course_title"].get(lang), str) and m["course_title"][lang].strip() for lang in VOICES)
    series_total = m.get("total_per_language")
    assert type(series_total) is int and series_total > 0
    assert m["sources"]
    for key, source in m["sources"].items():
        assert re.fullmatch(r"[A-Za-z0-9_-]+", key)
        assert source.get("title") and source.get("url", "").startswith("https://")
    keys = [f["key"] for f in m["films"]]
    assert len(keys) == len(set(keys))
    for f in m["films"]:
        assert re.fullmatch(r"[a-z][a-z0-9-]{0,40}", f["key"])
        assert f["language"] in VOICES and f["title"]
        assert isinstance(f["part"], int) and 1 <= f["part"] <= f["total"]
        assert f["total"] == series_total
        assert 3 <= len(f["scenes"]) <= 12
        assert len({r["id"] for r in f["scenes"]}) == len(f["scenes"])
        for i, r in enumerate(f["scenes"]):
            assert all(isinstance(r.get(k), str) and r[k].strip() for k in ["id", "head", "speak", "cite"]), (f["key"], i)
            ids = r["source_id"] if isinstance(r["source_id"], list) else [r["source_id"]]
            assert ids and set(ids) <= set(m["sources"]), (f["key"], i, ids)
            assert not any(k in r for k in ["wav", "start", "dur"])
            assert len(r["speak"].split()) <= 65, "Split a long scene into smaller units"
            if r.get("roster"):
                assert 1 <= len(r["roster"]) <= 14 and r.get("roster_title")
                assert len(r["roster"]) == len(set(r["roster"]))
            v = r.get("visual", {})
            assert len(v.get("nodes", r.get("nodes", []))) <= 3
            assert all(node.get("icon", "company").lower() in SUPPORTED_ICONS for node in v.get("nodes", r.get("nodes", []))), "Unsupported node icon: use a documented cartoon icon"
            assert v.get("layout","linear") in {"linear","parallel","equal-owners"}, "Supported layouts: linear / parallel / equal-owners"
            if v.get("layout")=="equal-owners":
                assert v.get("kind")=="ownership" and len(v.get("nodes",[]))==2 and v.get("metric")
    if m.get("frozen") is True:
        expected = {(lang, part) for lang in VOICES for part in range(1, series_total + 1)}
        assert len(m["films"]) == len(expected)
        assert {(f["language"], f["part"]) for f in m["films"]} == expected
    return m


def selected(m, arg):
    lookup = {f["key"]: f for f in m["films"]}
    keys = arg.split(",") if arg else list(lookup)
    assert keys and len(keys) == len(set(keys)) and set(keys) <= set(lookup)
    return [lookup[k] for k in keys]


def output(args, m, film):
    return args.production / "outputs" / film["key"]


def prepare(args, m, film):
    out = output(args, m, film)
    marker = out / "owner.json"
    if out.exists():
        assert marker.is_file() or not any(out.iterdir()), f"Unowned output: {out}"
        if marker.is_file():
            old = json.loads(marker.read_text("utf-8"))
            assert old["owner"] == OWNER and old["film"] == film["key"]
            assert old.get("release") == m["release_id"], "Output belongs to a different release"
    out.mkdir(parents=True, exist_ok=True)
    write_json(marker, {"owner": OWNER, "film": film["key"], "release": m["release_id"]})
    return out


def spoken(text, lang):
    from num2words import num2words
    text = text.replace("~", " ").replace("\u00a0", " ")
    if lang == "en":
        text = text.replace("U.S.", "United States")
        for a, b in [("CoreCivic", "Core Civic"), ("LaSalle", "La Salle"), ("GEO", "Geo"), ("LLC", "L L C"), ("ICE", "Ice"), ("GAO", "G A O"), ("DHS", "D H S"), ("UST", "U S T")]:
            text = text.replace(a, b)
        text = re.sub(r"\$([\d,]+(?:\.\d+)?)(?:\s+(billion|million|thousand)\b)?", lambda q: num2words(float(q[1].replace(",", "")), lang="en") + (" " + q[2] if q[2] else "") + " dollars", text)
        text = re.sub(r"(?<=\d)[–—](?=\d)", " through ", text)
        text = text.replace("%", " percent")
    else:
        def number(token):
            whole, sep, frac = token.replace(",", "").partition(".")
            value = num2words(int(whole), lang="es")
            if sep and int(frac):
                value += " punto " + " ".join(num2words(int(c), lang="es") for c in frac)
            return value
        def money(q):
            amount, scale = q[1], q[2]
            if scale:
                return number(amount) + " " + scale + " de dólares"
            whole, sep, frac = amount.replace(",", "").partition(".")
            value = num2words(int(whole), lang="es")
            if value.endswith("uno"):
                value = value[:-3] + "un"
            value += " dólar" if int(whole) == 1 else " dólares"
            if sep and int(frac):
                value += " con " + num2words(int(frac.ljust(2, "0")), lang="es") + " centavos"
            return value
        pattern = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
        text = re.sub(r"\$(" + pattern + r")(?:\s+(mil millones|millones|millón))?", money, text)
        text = re.sub(r"(" + pattern + r")\s*%", lambda q: number(q[1]) + " por ciento", text)
        for a, b in [("EE. UU.", "Estados Unidos"), ("EE.UU.", "Estados Unidos"), ("U.S.", "Estados Unidos"), ("CoreCivic", "Core Civic"), ("LaSalle", "La Salle"), ("LLC", "ele ele ce"), ("LP", "ele pe"), ("GEO", "Geo"), ("ICE", "ais"), ("GAO", "ge a o"), ("DHS", "de hache ese"), ("HB", "hache be"), ("SB", "ese be"), ("UST", "u ese te")]:
            text = text.replace(a, b)
        text = re.sub(r"(?<=\d)[–—](?=\d)", " a ", text)
        text = re.sub(r"(?<![\w])" + pattern + r"(?![\w])", lambda q: number(q[0]), text)
    return re.sub(r"\s+", " ", text).strip()


def caption_pieces(text, max_words=7):
    """Phrase subtitles, timed approximately within a whole verified scene WAV."""
    words = text.split()
    result = []
    while words:
        n = min(max_words, len(words))
        while n > 2 and len(" ".join(words[:n])) > 46:
            n -= 1
        if len(words) > n:
            for j in range(n, max(4, n - 4), -1):
                if re.search(r"[,.!?;:]$", words[j-1]):
                    n = j
                    break
        # Keep short connective words with the phrase that follows them.
        while n > 4 and words[n-1].lower().strip(",;:") in {"the", "a", "an", "to", "of", "and", "for", "de", "del", "la", "el", "los", "las", "y", "en", "por", "para", "un", "una"}:
            n -= 1
        result.append(" ".join(words[:n]))
        words = words[n:]
    return result


def captions(out, film, rows):
    cues, srt, vtt = [], [], ["WEBVTT", ""]
    for row in rows:
        parts = caption_pieces(row["speak"])
        weights = [sum(max(2, len(re.sub(r"\W", "", w))) for w in p.split()) for p in parts]
        total = sum(weights)
        start = row["start"] + .13
        for piece, weight in zip(parts, weights):
            end = start + row["narration_seconds"] * weight / total
            cues.append({"start": start, "end": end, "text": piece, "scene": row["id"]})
            start = end
    for i, cue in enumerate(cues, 1):
        srt.extend([str(i), f'{stamp(cue["start"], ",")} --> {stamp(cue["end"], ",")}', cue["text"], ""])
        vtt.extend([str(i), f'{stamp(cue["start"])} --> {stamp(cue["end"])}', cue["text"], ""])
    assert " ".join(c["text"] for c in cues) == " ".join(r["speak"] for r in rows)
    (out / "captions.srt").write_text("\n".join(srt) + "\n", encoding="utf-8")
    (out / "captions.vtt").write_text("\n".join(vtt) + "\n", encoding="utf-8")
    (out / "Narration.txt").write_text(film["title"] + "\n\n" + "\n\n".join(r["speak"] for r in rows) + "\n", encoding="utf-8")
    write_json(out / "caption-cues.json", cues)
    return cues


def voice(args, m, films):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    start_wall = time.monotonic()
    explain = args.root / "video/explain"
    engine = None
    for f in films:
        out = prepare(args, m, f)
        cfg = VOICES[f["language"]]
        rows, t = [], 0.
        for index, original in enumerate(f["scenes"]):
            row = dict(original)
            text = spoken(row["speak"], f["language"])
            key = hashlib.sha256(canonical({"voice": cfg, "text": text, "version": 1})).hexdigest()[:32]
            wav = out / (key + ".wav")
            prototype_cache=args.production / "prototype/outputs" / f["key"] / wav.name
            if not wav.exists() and prototype_cache.is_file():
                # Reuse this renderer's exact-text prototype speech; never another film.
                marker=prototype_cache.parent/"owner.json"
                if marker.is_file() and json.loads(marker.read_text("utf-8")).get("owner")==OWNER:
                    wav.write_bytes(prototype_cache.read_bytes())
            if not wav.exists():
                if time.monotonic() - start_wall >= args.time_budget:
                    print(json.dumps({"phase": "voice", "pending": True, "film": f["key"], "next_scene": index + 1}), flush=True)
                    return
                if engine is None:
                    engine = Kokoro(str(explain / "kokoro-v1.0.onnx"), str(explain / "voices-v1.0.bin"))
                samples, rate = engine.create(text, voice=cfg["name"], speed=cfg["speed"], lang=cfg["language"])
                assert rate == 24000 and np.isfinite(samples).all()
                active = np.where(np.abs(samples) > .005)[0]
                assert len(active) and float(np.max(np.abs(samples))) > .05
                samples = samples[max(0, int(active[0])-1200):min(len(samples), int(active[-1])+1800)]
                peak = float(np.max(np.abs(samples)))
                if peak > .92:
                    samples *= .92 / peak
                sf.write(str(wav), samples, rate, subtype="PCM_16")
            info = sf.info(str(wav))
            assert info.samplerate == 24000 and info.channels == 1 and info.duration > 0
            dur = max(2.5, float(row.get("min_duration",row.get("minimum_seconds",0))), math.ceil((info.duration + .38) * FPS) / FPS)
            dur = math.ceil(dur * FPS) / FPS
            row.update(wav=wav.name, start=t, dur=dur, narration_seconds=info.duration, narration_text=text)
            rows.append(row)
            t += dur
        # Normalize narration consistently, with quiet original transition clicks.
        mix = np.zeros((round(t * 48000), 2), dtype="float32")
        for row in rows:
            samples, rate = sf.read(str(out / row["wav"]), dtype="float32")
            samples = np.interp(np.arange(len(samples) * 2) / 2., np.arange(len(samples)), samples).astype("float32")
            rms = max(1e-5, float(np.sqrt(np.mean(samples * samples))))
            samples = .73 * np.tanh(samples * (.14 / rms) / .73)
            pos = round((row["start"] + .13) * 48000)
            mix[pos:pos+len(samples)] += samples[:, None]
            # A quiet nonmusical 90ms transition tick; generated, no licensed audio.
            n = np.arange(4320, dtype="float32") / 48000
            tick = (.011 * np.sin(2*np.pi*(580 + 280*n)*n) * np.exp(-n*65)).astype("float32")
            pos = round(row["start"] * 48000)
            mix[pos:pos+len(tick)] += tick[:, None]
        assert float(np.max(np.abs(mix))) < .9
        sf.write(str(out / "mix.wav"), mix, 48000, subtype="PCM_16")
        write_json(out / "timed.json", rows)
        cues = captions(out, f, rows)
        write_json(out / "voice-receipt.json", {"film": f["key"], "film_sha256": hashlib.sha256(canonical(f)).hexdigest(), "seconds": t,
            "scenes": len(rows), "caption_cues": len(cues), "voice": cfg, "synthetic_narration": True, "no_spend": True,
            "timed_sha256": digest(out / "timed.json"), "mix_sha256": digest(out / "mix.wav"), "caption_timing": "phrase estimates within verified scene narration"})
        print(json.dumps({"phase": "voice", "film": f["key"], "seconds": round(t,3), "scenes": len(rows)}), flush=True)


def font_path(bold=True):
    win = Path("C:/Windows/Fonts")
    if win.exists():
        return str(win / ("segoeuib.ttf" if bold else "segoeui.ttf"))
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans" + ("-Bold" if bold else "") + ".ttf"


def pill(draw, box, fill, radius=28, outline=INK, width=5):
    draw.rounded_rectangle(tuple(round(v) for v in box), radius=radius, fill=fill, outline=outline, width=width)


def text_fit(image, text, box, size=58, minimum=35, fill=INK, bold=True, align="left", max_lines=None):
    from PIL import ImageDraw, ImageFont
    draw = ImageDraw.Draw(image)
    x, y, w, h = box
    text = str(text).replace("~", " ")
    while size >= minimum:
        font = ImageFont.truetype(font_path(bold), size)
        lines = []
        for para in text.splitlines() or [""]:
            line = ""
            for word in para.split():
                cand = (line + " " + word).strip()
                if line and draw.textlength(cand, font=font) > w:
                    lines.append(line); line = word
                else:
                    line = cand
            if line:
                lines.append(line)
        if max_lines and len(lines) > max_lines:
            size -= 1; continue
        step = round(size * 1.2)
        if len(lines) * step <= h and all(draw.textlength(line, font=font) <= w for line in lines):
            break
        size -= 1
    assert size >= minimum, f"Text does not fit at readable minimum: {text!r} in {box}"
    for i, line in enumerate(lines):
        xx = x + ((w-draw.textlength(line, font=font))/2 if align == "center" else 0)
        draw.text((round(xx), round(y+i*step)), line, font=font, fill=fill, stroke_width=0)
    return {"text": text, "size": size, "lines": len(lines), "box": box}


def cartoon(kind, size=250, color="#ffcb44"):
    """Original outline cartoons; no person is a likeness of a real official."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (300,300))
    d = ImageDraw.Draw(im)
    k = kind.lower()
    def line(points, fill=INK, width=9): d.line(points, fill=fill, width=width, joint="curve")
    def rect(box, fill=PAPER, radius=14, width=8): pill(d,box,fill,radius,INK,width)
    def face(cx,cy,r=38,fill="#f0ba8d"):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=fill,outline=INK,width=7)
        d.ellipse((cx-15,cy-8,cx-10,cy-2),fill=INK);d.ellipse((cx+10,cy-8,cx+15,cy-2),fill=INK)
        d.arc((cx-15,cy+3,cx+15,cy+19),0,180,fill=INK,width=4)
    if k in {"coin","money","dollar","cash"}:
        d.ellipse((40,42,264,266),fill=color,outline=INK,width=10)
        d.ellipse((57,59,247,249),outline=INK,width=4)
        f=ImageFont.truetype(font_path(),145)
        d.text((96,57),"$",font=f,fill=INK)
    elif k in {"official","politician","governor","president","chair"}:
        face(150,80,42)
        d.pieslice((108,37,192,94),180,355,fill=INK)
        d.polygon([(96,147),(124,128),(149,153),(176,128),(205,147),(221,236),(79,236)],fill=color,outline=INK,width=8)
        d.polygon([(135,139),(166,139),(156,182),(143,182)],fill="#fb7569",outline=INK,width=4)
        rect((55,200,245,257),PAPER,10)
        d.rectangle((80,256,220,277),fill=INK)
        line([(202,198),(204,160),(179,142)],width=5)
        d.ellipse((174,135,187,149),fill=INK)
    elif k in {"worker","person","people","family","prisoner","human"}:
        face(147,81,42)
        d.polygon([(94,137),(124,123),(150,139),(179,123),(205,141),(222,226),(79,226)],fill=color,outline=INK,width=8)
        line([(113,167),(106,220)]);line([(187,166),(197,219)])
        line([(122,227),(118,274)],width=20);line([(179,227),(184,274)],width=20)
        if k == "worker":
            d.pieslice((99,32,195,108),180,360,fill="#ffcb44",outline=INK,width=6)
            rect((93,69,201,85),"#ffcb44",5,5)
    elif k in {"bed","prison","jail"}:
        rect((32,172,270,228),color,10)
        rect((48,126,123,174),PAPER,15)
        rect((126,134,265,176),color,12)
        line([(35,111),(35,265)],width=14);line([(268,169),(268,265)],width=14)
        if k in {"prison","jail"}:
            for x in [78,146,214]:line([(x,30),(x,113)],width=10)
            line([(54,33),(240,33)],width=8)
    elif k == "vault":
        # An asset-holding trust is not a corporation: no CO./LLC mark.
        rect((42,43,258,265),color,18)
        rect((61,62,238,246),PAPER,12,6)
        rect((72,83,86,115),color,3,4)
        rect((72,190,86,222),color,3,4)
        d.ellipse((112,113,205,206),fill=color,outline=INK,width=7)
        line([(158,125),(158,194)],width=7)
        line([(124,159),(193,159)],width=7)
        d.ellipse((147,148,169,170),fill=PAPER,outline=INK,width=5)
        line([(50,268),(250,268)],width=9)
    elif k in {"company","corporate","business","llc"}:
        rect((49,46,250,263),color,13)
        rect((67,65,232,120),PAPER,9,5)
        f=ImageFont.truetype(font_path(),42)
        label="LLC" if k=="llc" else "CO."
        d.text((97,67),label,font=f,fill=INK)
        for yy in [145,194]:
            for xx in [77,143,209]:rect((xx-16,yy,xx+15,yy+30),PAPER,3,4)
        line([(31,266),(271,266)],width=10)
    elif k in {"law","doc","contract","file","check","policy"}:
        d.polygon([(61,29),(197,29),(249,81),(249,267),(61,267)],fill=PAPER,outline=INK,width=8)
        d.polygon([(197,29),(197,82),(249,82)],fill=color,outline=INK,width=6)
        for yy in [116,146,176]:line([(88,yy),(218,yy)],width=8)
        if k in {"check","contract"}:
            line([(106,220),(129,243),(179,202)],fill="#17867e",width=13)
        else:
            rect((96,209,213,247),color,9,5)
    elif k in {"store","food","shop"}:
        rect((51,110,250,264),PAPER,10)
        d.polygon([(57,70),(245,70),(271,124),(31,124)],fill=color,outline=INK,width=8)
        for xx in [55,103,151,199]:d.rectangle((xx,77,xx+19,120),fill="#fb7569")
        rect((77,160,149,264),color,8,5);rect((171,161,228,217),"#6fd7ce",8,5)
        d.ellipse((126,211,135,220),fill=INK)
    elif k in {"scales","oversight","court"}:
        line([(150,47),(150,246)],width=12);line([(67,87),(234,87)],width=11)
        d.ellipse((136,31,165,60),fill=color,outline=INK,width=5)
        for xx in [77,225]:
            line([(xx,87),(xx-40,166)],width=4);line([(xx,87),(xx+40,166)],width=4)
            d.pieslice((xx-49,128,xx+49,206),0,180,fill=color,outline=INK,width=7)
        rect((96,243,207,267),color,8,6)
    elif k in {"vote","ballot"}:
        rect((48,137,258,270),color,12)
        line([(96,157),(207,157)],width=10)
        d.polygon([(95,26),(224,53),(193,178),(64,151)],fill=PAPER,outline=INK,width=7)
        line([(110,99),(134,126),(182,76)],fill="#17867e",width=12)
    elif k in {"time","clock","history"}:
        d.ellipse((44,40,263,260),fill=PAPER,outline=INK,width=10)
        for angle in range(0,360,30):
            a=math.radians(angle)
            line([(153+87*math.sin(a),150+87*math.cos(a)),(153+99*math.sin(a),150+99*math.cos(a))],width=5)
        line([(153,83),(153,150),(207,172)],width=12)
        d.ellipse((142,139,164,161),fill=color,outline=INK,width=4)
    elif k in {"state","government","capitol","bank"}:
        d.polygon([(35,110),(153,38),(271,110)],fill=color,outline=INK,width=8)
        rect((39,112,267,136),PAPER,4,6)
        for xx in [65,139,213]:rect((xx,137,xx+24,238),PAPER,3,6)
        rect((32,239,275,266),color,4,7)
    elif k in {"shield","shielded","lock"}:
        d.polygon([(150,31),(258,77),(242,195),(150,274),(58,195),(42,77)],fill=color,outline=INK,width=9)
        line([(100,139),(139,181),(207,102)],width=15)
    elif k in {"network","ownership","boxes"}:
        rect((103,28,204,101),color,12)
        line([(154,103),(154,145),(54,145),(54,184)],width=7)
        line([(154,145),(255,145),(255,184)],width=7)
        rect((11,184,103,262),PAPER,12);rect((208,184,295,262),PAPER,12)
    else:
        d.ellipse((44,40,263,260),fill=color,outline=INK,width=9)
        f=ImageFont.truetype(font_path(),160)
        d.text((99,38),"?",font=f,fill=INK)
    return im.resize((size,size),Image.Resampling.LANCZOS)


def graphics(args, m, films):
    from PIL import Image, ImageDraw
    from canonical_visuals import comic_stage
    for f in films:
        out = output(args,m,f)
        rows = json.loads((out/"timed.json").read_text("utf-8"))
        cues = json.loads((out/"caption-cues.json").read_text("utf-8"))
        voice_info = json.loads((out/"voice-receipt.json").read_text("utf-8"))
        assert voice_info["film_sha256"] == hashlib.sha256(canonical(f)).hexdigest()
        accent = COLORS[(f["part"]-1)%len(COLORS)]
        all_scenes, assets, audit = [], {}, []
        def asset(im, name):
            im.save(out/(name+".png"))
            assets[name]=digest(out/(name+".png"))
            return name
        def add_layer(layers,im,name,x,y,delay=.1,mode="up",**kwargs):
            layers.append({"asset":asset(im,name),"x":x,"y":y,"delay":delay,"mode":mode,**kwargs})
        for i,row in enumerate(rows):
            a=[]
            bg=Image.new("RGBA",(W,H),PAPER)
            d=ImageDraw.Draw(bg)
            # A quiet editorial page with a cropped, colorful chapter tab.
            d.rectangle((0,0,1080,20),fill=accent)
            d.ellipse((865,-65,1185,255),fill=accent,outline=INK,width=5)
            for yy in range(350,1550,80):
                d.ellipse((22,yy,28,yy+6),fill="#d8d0bf")
            lang=f["language"]
            brand=m["course_title"][lang]
            a.append(text_fit(bg,brand,(62,176,805,48),size=35,minimum=28,max_lines=1))
            pill(d,(63,241,308,302),INK,22,INK,4)
            a.append(text_fit(bg,("PART" if lang=="en" else "PARTE")+f' {f["part"]:02}/{f["total"]:02}',(81,248,214,43),size=30,minimum=27,fill=PAPER,max_lines=1))
            module=f.get("module", "")
            a.append(text_fit(bg,module.upper(),(334,252,529,47),size=31,minimum=26,max_lines=1))
            a.append(text_fit(bg,row["head"].upper(),(62,344,811,243),size=94,minimum=66,max_lines=3))
            v=row.get("visual",{})
            identity=" · ".join(str(row.get(k,"")).strip() for k in ["date","politician","party"] if row.get(k))
            if row.get("roster"):
                identity=row["roster_title"]
            if not identity and v.get("caption") and (not v.get("metric") or v.get("kind")=="ownership"):
                identity=v["caption"]
            if identity:
                a.append(text_fit(bg,identity,(64,583,807,85),size=35,minimum=29,max_lines=2))
            # Stage panel separates the illustration from text without decoration overload.
            is_roster=bool(row.get("roster"))
            is_comic=bool(v.get("scene_style"))
            pill(d,(63,693,874,1284 if (is_roster or is_comic) else 1116),"#f0e7d6",30,INK,5)
            kind=v.get("kind","flow")
            nodes=v.get("nodes",row.get("nodes",[]))
            if not nodes and not is_roster and not is_comic:
                mapping={"beds":"bed","policy":"law","vote":"vote","ownership":"network","oversight":"scales","timeline":"time","ledger":"money","question":"question","flow":"company"}
                nodes=[{"icon":mapping.get(kind,"company"),"label":v.get("label","")}]
            metric=v.get("metric",row.get("metric",""))
            is_owners=kind=="ownership" and len(nodes)==2 and bool(metric)
            if is_comic:
                nodes=[];centers=[];node_size=0;node_y=0
            elif is_roster:
                nodes=[];centers=[];node_size=0;node_y=0
                # Short rosters keep full names and party labels in one wide
                # column. Longer rosters retain the two-column presentation.
                roster_tiles=[]
                short_roster=len(row["roster"])<=4
                tile_width=784 if short_roster else 378
                for name in row["roster"]:
                    tile=Image.new("RGBA",(tile_width,110))
                    layout=text_fit(tile,name,(2,0,tile_width-4,109),size=44,minimum=44,max_lines=2)
                    height=round(44*1.2)*layout["lines"]
                    roster_tiles.append((tile.crop((0,0,tile_width,height)),layout,height))
                if short_roster:
                    stack_height=sum(t[2] for t in roster_tiles)+18*(len(roster_tiles)-1)
                    assert stack_height<=540,("Roster does not fit44px",f["key"],row["id"])
                    offset=724+(540-stack_height)//2
                    for tile,layout,height in roster_tiles:
                        bg.alpha_composite(tile,(78,offset))
                        a.append(layout);offset+=height+18
                else:
                    candidates=[]
                    for split in range(1,len(roster_tiles)):
                        sums=[sum(t[2]+5 for t in roster_tiles[:split]),sum(t[2]+5 for t in roster_tiles[split:])]
                        if max(sums)<=540:candidates.append((max(sums),abs(sums[0]-sums[1]),split))
                    assert candidates,("Roster does not fit44px; split into another scene",f["key"],row["id"])
                    split=min(candidates)[2]
                    offset=0
                    for rn,(tile,layout,height) in enumerate(roster_tiles):
                        col=0 if rn<split else 1
                        if rn==split:offset=0
                        bg.alpha_composite(tile,(82+col*393,724+offset))
                        a.append(layout);offset+=height+5
            elif is_owners:
                a.append(text_fit(bg,str(metric),(89,714,757,93),size=73,minimum=58,align="center",max_lines=1))
                centers=[271,665];node_size=176;node_y=815
            elif metric:
                # Prominent verified number with one supporting illustration.
                a.append(text_fit(bg,str(metric),(340,758,495,141),size=92,minimum=51,max_lines=2))
                label=v.get("caption",nodes[0].get("label",""))
                a.append(text_fit(bg,label,(340,917,495,131),size=42,minimum=34,max_lines=3))
                centers=[204]
                node_size=264
                node_y=782
                nodes=nodes[:1]
            else:
                centers={1:[467],2:[271,665],3:[212,467,722]}[len(nodes)]
                node_size=330 if len(nodes)==1 else 276 if len(nodes)==2 else 207
                node_y=714 if len(nodes)==1 else 728 if len(nodes)==2 else 754
                human=any(n.get("icon") in {"worker","person","family","people","human","prisoner"} for n in nodes)
                if human:
                    # A simple environment gives our recurring adult a place to act.
                    d.rectangle((70,1056,866,1107),fill="#ded2bb")
                    d.rounded_rectangle((740,720,837,815),radius=8,fill="#d4eee8",outline="#a59c8b",width=3)
                    d.line((789,721,789,814),fill="#a59c8b",width=3)
                    d.line((741,768,836,768),fill="#a59c8b",width=3)
            layers=[]
            comic_info=None
            if is_comic:
                comic_info=comic_stage(bg,layers,row,f,i,add_layer,a,cartoon,text_fit,pill,font_path)
                if comic_info.get("exact_bar"):
                    # Use the same verified font file as every other label.
                    # Qt's offscreen font fallback can silently emit boxes.
                    comic_info["counter_assets"] = []
                    for taken in range(65):
                        counter = Image.new("RGBA", (734, 102))
                        a.append(text_fit(counter,"$"+str(taken),(0,0,402,102),size=76,minimum=76,align="center",max_lines=1))
                        a.append(text_fit(counter,"$"+str(100-taken),(449,0,285,102),size=76,minimum=76,align="center",max_lines=1))
                        comic_info["counter_assets"].append(asset(counter,f"s{i:02}-counter-{taken:02}"))
            for j,(node,cx) in enumerate(zip(nodes,centers)):
                ico=cartoon(node.get("icon","company"),node_size,accent if j%2==0 else COLORS[(f["part"]+1)%4])
                beat=.1+j*min(1.15,row["dur"]*.17)
                add_layer(layers,ico,f"s{i:02}-node{j}",cx-node_size//2,node_y,delay=beat,mode="pop",float=1.3)
                if not metric or is_owners:
                    label_height=87 if len(nodes)==1 else 129
                    label_width=740 if len(nodes)==1 else 240 if len(nodes)==3 else 345
                    label_im=Image.new("RGBA",(label_width,label_height))
                    a.append(text_fit(label_im,node.get("label",""),(3,3,label_im.width-6,label_height-6),size=40,minimum=32,align="center",max_lines=2 if len(nodes)==1 else 3))
                    add_layer(layers,label_im,f"s{i:02}-label{j}",cx-label_im.width//2,1024 if len(nodes)==1 else 981,delay=beat+.12,mode="up")
            # Distinct flow types animate only the relationships the script explicitly states.
            flows=[]
            if not metric and len(nodes)>1 and v.get("layout")!="parallel":
                edges=v.get("edges",row.get("edges",[]))
                for j in range(len(nodes)-1):
                    edge=edges[j] if j<len(edges) else {"label":"","status":"documented"}
                    flow_delay=.15+(j+1)*min(1.15,row["dur"]*.17)
                    flows.append({"x1":centers[j]+node_size*.39,"x2":centers[j+1]-node_size*.39,"y":860,"delay":flow_delay,"status":edge.get("status","documented"),"money":edge.get("money",False)})
                    if edge.get("label"):
                        lab=Image.new("RGBA",(242,70))
                        a.append(text_fit(lab,edge["label"],(3,3,236,64),size=26,minimum=23,align="center",max_lines=2))
                        add_layer(layers,lab,f"s{i:02}-edge{j}",(centers[j]+centers[j+1])/2-121,710,delay=flow_delay,mode="up")
            body=row.get("body") or (v.get("caption", "") if identity and identity!=v.get("caption") and not metric else "")
            if body and not is_roster and not is_comic:
                a.append(text_fit(bg,body,(65,1141,805,145),size=49,minimum=38,max_lines=3))
            # Phrase captions are large, steady, and never overlap source footnotes.
            pill(d,(62,1314,878,1514),INK,24,INK,3)
            a.append(text_fit(bg,row["cite"],(65,1541,805,86),size=27,minimum=25,bold=False,max_lines=3))
            foot="SYNTHETIC VOICE · SOURCES: GITHUB" if lang=="en" else "VOZ SINTÉTICA · FUENTES: GITHUB"
            a.append(text_fit(bg,foot,(65,1655,805,43),size=25,minimum=23,max_lines=1))
            # Course progress, static numbers tell viewers exactly where they are.
            for n in range(len(rows)):
                x1=65+n*(805/len(rows))
                d.rounded_rectangle((round(x1),1711,round(x1+805/len(rows)-9),1719),radius=3,fill=accent if n<=i else "#d4ccbb")
            name=asset(bg,f"s{i:02}-background")
            caption_layers=[]
            for ci,cue in enumerate(cues):
                if cue["scene"]!=row["id"]:continue
                tile=Image.new("RGBA",(784,178))
                a.append(text_fit(tile,cue["text"],(8,29,768,138),size=52,minimum=43,fill=PAPER,max_lines=2))
                caption_layers.append({"asset":asset(tile,f"c{ci:03}"),"x":78,"y":1325,"start":cue["start"]-row["start"],"end":cue["end"]-row["start"]})
            all_scenes.append({"id":row["id"],"start":row["start"],"dur":row["dur"],"bg":name,"layers":layers,"captions":caption_layers,"flows":flows,"accent":accent,"comic":comic_info})
            audit.append({"scene":row["id"],"visible_text":a})
        # Small moving token reused by every explicit monetary flow.
        asset(cartoon("coin",42,accent),"flow-coin")
        write_json(out/"seq.json",all_scenes)
        write_json(out/"graphics-receipt.json",{"film":f["key"],"render_context_sha256":render_context(m,f),"film_sha256":hashlib.sha256(canonical(f)).hexdigest(),"timed_sha256":digest(out/"timed.json"),"mix_sha256":digest(out/"mix.wav"),"seq_sha256":digest(out/"seq.json"),"renderer_sha256":digest(__file__),"assets":assets,"layout":audit,"visuals_sha256":digest(Path(__file__).with_name("canonical_visuals.py")),"style":"original cartoon line art; schematic, not document facsimiles","width":W,"height":H,"layout_only":voice_info.get("layout_only",False)})
        print(json.dumps({"phase":"graphics","film":f["key"],"scenes":len(rows),"assets":len(assets)}),flush=True)


def qt_context(out,m,f):
    from PySide6.QtGui import QImage,QPainter,QColor,QPen
    from PySide6.QtCore import Qt,QPointF,QRectF
    seq=json.loads((out/"seq.json").read_text("utf-8"))
    receipt=json.loads((out/"graphics-receipt.json").read_text("utf-8"))
    assert receipt["renderer_sha256"]==digest(__file__),"Renderer changed: regenerate graphics"
    assert receipt["visuals_sha256"]==digest(Path(__file__).with_name("canonical_visuals.py")),"Comic assets code changed: regenerate graphics"
    assert receipt["render_context_sha256"]==render_context(m,f),"Series branding changed: regenerate graphics"
    assert receipt["film_sha256"]==hashlib.sha256(canonical(f)).hexdigest(),"Film changed: regenerate graphics"
    assert receipt["seq_sha256"]==digest(out/"seq.json")
    assert receipt["mix_sha256"]==digest(out/"mix.wav")
    tiles={name:QImage(str(out/(name+".png"))).convertToFormat(QImage.Format_ARGB32_Premultiplied) for name in receipt["assets"]}
    assert all(not t.isNull() for t in tiles.values())
    def clamp(x):return max(0.,min(1.,x))
    def frame(i,t):
        s=seq[i]
        im=tiles[s["bg"]].copy()
        q=QPainter(im)
        q.setRenderHint(QPainter.SmoothPixmapTransform)
        q.setRenderHint(QPainter.Antialiasing)
        for fl in s["flows"]:
            age=t-fl["delay"]
            if age<0:continue
            amount=1-(1-clamp(age/.35))**3
            x1,x2,y=fl["x1"],fl["x2"],fl["y"]
            pen=QPen(QColor(INK),5)
            if fl["status"]!="documented":pen.setStyle(Qt.DashLine)
            q.setPen(pen)
            q.drawLine(QPointF(x1,y),QPointF(x1+(x2-x1)*amount,y))
            if amount>.95:
                q.drawLine(QPointF(x2-12,y-10),QPointF(x2,y));q.drawLine(QPointF(x2-12,y+10),QPointF(x2,y))
            if fl["money"] and age>.4:
                phase=((age-.4)*.55)%1
                cx=x1+(x2-x1)*phase
                q.drawImage(round(cx-21),round(y-48-7*math.sin(phase*math.pi)),tiles["flow-coin"])
        for layer in s["layers"]:
            age=t-layer["delay"]
            if age<0 or (layer.get("end") is not None and t>=layer["end"]):continue
            tile=tiles[layer["asset"]]
            w,h=tile.width(),tile.height()
            k=clamp(age/.34);ease=(1-k)**3
            xx,yy=layer["x"],layer["y"]
            scale=1.
            if layer["mode"]=="up":yy+=27*ease
            if layer["mode"]=="pop":scale=1-.18*math.exp(-9*age)*math.cos(13*age)
            if layer["mode"]=="stamp":scale=1+.12*math.exp(-10*age)
            yy+=layer.get("float",0)*math.sin(t*2.2+xx*.01)
            q.save();q.setOpacity(min(1.,.3+age*5))
            q.translate(xx+w/2,yy+h/2);q.scale(scale,scale);q.translate(-w/2,-h/2)
            q.drawImage(0,0,tile);q.restore()
        if (s.get("comic") or {}).get("exact_bar"):
            amount=clamp((t-.8)/1.9)
            q.fillRect(111,933,round(712*.64*amount),59,QColor("#ff9a7b"))
            if amount>=1:
                q.fillRect(111+round(712*.64),933,712-round(712*.64),59,QColor("#6fd7ce"))
            taken=round(64*amount)
            q.drawImage(96,1025,tiles[s["comic"]["counter_assets"][taken]])
        for cap in s["captions"]:
            if cap["start"]<=t<cap["end"]:
                q.drawImage(round(cap["x"]),round(cap["y"]),tiles[cap["asset"]])
        # Progress cue at top of stage conveys time without sudden flashes.
        q.fillRect(65,675,round(807*clamp(t/s["dur"])),5,QColor(s["accent"]))
        q.end()
        return im
    return seq,frame


def preview(args,m,films):
    from PySide6.QtGui import QImage,QPainter
    from PySide6.QtCore import Qt
    for f in films:
        out=output(args,m,f)
        seq,frame=qt_context(out,m,f)
        cols=3
        sheet=QImage(cols*270,math.ceil(len(seq)/cols)*480,QImage.Format_RGB32)
        sheet.fill(0);p=QPainter(sheet)
        for i,s in enumerate(seq):
            t=min(s["dur"]-.25,max(1.5,s["dur"]*.45))
            img=frame(i,t)
            p.drawImage((i%cols)*270,(i//cols)*480,img.scaled(270,480,Qt.IgnoreAspectRatio,Qt.SmoothTransformation))
            assert img.save(str(out/f"review-{i+1:02}.png"))
        p.end()
        assert sheet.save(str(out/"check.png"))
        cover=frame(0,min(2.1,seq[0]["dur"]-.2))
        assert cover.save(str(out/"Cover.png"))
        for stem in ["check","Cover"]:
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(out/(stem+".png")),"-frames:v","1","-q:v","2",str(out/(stem+".jpg"))],check=True)
        write_json(out/"preview-receipt.json",{"film":f["key"],"cover_sha256":digest(out/"Cover.jpg"),"contact_sha256":digest(out/"check.jpg"),"seq_sha256":digest(out/"seq.json")})
        print(json.dumps({"phase":"preview","film":f["key"]}),flush=True)


def render(args,m,films):
    for f in films:
        out=output(args,m,f)
        assert not json.loads((out/"graphics-receipt.json").read_text("utf-8")).get("layout_only"),"Layout preflight is not renderable media"
        seq,frame=qt_context(out,m,f)
        target=out/"short.mp4"
        command=["ffmpeg","-v","error","-y","-f","rawvideo","-s",f"{W}x{H}","-r",str(FPS),"-pix_fmt","bgra","-i","pipe:0","-i",str(out/"mix.wav"),
            "-vf","scale=out_color_matrix=bt709,format=yuv420p","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
            "-c:v","libx264","-preset","veryfast","-crf","20","-maxrate","2400k","-bufsize","4800k","-g","48",
            "-af","volume=-1dB","-c:a","aac","-b:a","160k","-movflags","+faststart","-map_metadata","-1","-fflags","+bitexact","-flags:v","+bitexact","-flags:a","+bitexact",str(target)]
        start=time.monotonic()
        proc=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            for i,s in enumerate(seq):
                for n in range(round(s["dur"]*FPS)):
                    im=frame(i,n/FPS)
                    proc.stdin.write(im.constBits())
            proc.stdin.close()
            stderr=proc.stderr.read()
            assert proc.wait(timeout=30)==0,stderr.decode("utf-8","replace")
        except BaseException:
            proc.kill();proc.wait();raise
        write_json(out/"encode-receipt.json",{"film":f["key"],"render_context_sha256":render_context(m,f),"film_sha256":hashlib.sha256(canonical(f)).hexdigest(),"video_sha256":digest(target),"mix_sha256":digest(out/"mix.wav"),"seq_sha256":digest(out/"seq.json"),"renderer_sha256":digest(__file__),"wall_seconds":time.monotonic()-start})
        print(json.dumps({"phase":"render","film":f["key"],"seconds":sum(s["dur"] for s in seq),"wall_seconds":round(time.monotonic()-start,2)}),flush=True)


def faststart(p):
    atoms={};total=p.stat().st_size
    with p.open("rb") as f:
        while f.tell()+8<=total:
            start=f.tell();size,kind=struct.unpack(">I4s",f.read(8))
            if size==1:size=struct.unpack(">Q",f.read(8))[0]
            elif size==0:size=total-start
            assert size>=8 and start+size<=total
            atoms.setdefault(kind,start);f.seek(start+size)
    return atoms[b"moov"]<atoms[b"mdat"]


def verify(args,m,films):
    from PIL import Image, ImageDraw
    for f in films:
        out=output(args,m,f);video=out/"short.mp4"
        rec=json.loads((out/"encode-receipt.json").read_text("utf-8"))
        assert rec["film_sha256"]==hashlib.sha256(canonical(f)).hexdigest()
        assert rec["render_context_sha256"]==render_context(m,f),"Series branding changed: re-encode"
        assert rec["video_sha256"]==digest(video)
        for name,k in [("mix.wav","mix_sha256"),("seq.json","seq_sha256")]:assert digest(out/name)==rec[k]
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)],text=True,encoding="utf-8"))
        v=next(s for s in probe["streams"] if s["codec_type"]=="video");a=next(s for s in probe["streams"] if s["codec_type"]=="audio")
        rows=json.loads((out/"timed.json").read_text("utf-8"));duration=sum(r["dur"] for r in rows)
        assert (v["width"],v["height"],v["codec_name"],v["avg_frame_rate"],v["pix_fmt"])==(W,H,"h264","24/1","yuv420p")
        assert (a["codec_name"],a["sample_rate"],a["channels"])==("aac","48000",2)
        assert abs(float(v["duration"])-duration)<.05 and abs(float(a["duration"])-duration)<.07
        assert faststart(video)
        decoded=subprocess.run(["ffmpeg","-hide_banner","-nostats","-v","info","-xerror","-i",str(video),"-map","0:v:0","-map","0:a:0","-af","astats=metadata=1:reset=0","-f","null",os.devnull],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace")
        (out/"decode-check.txt").write_text(decoded.stderr,encoding="utf-8")
        assert decoded.returncode==0
        peaks=[float(n) for n in re.findall(r"Peak level dB:\s*(-?[\d.]+)",decoded.stderr)]
        assert peaks and max(peaks)<-.01
        cues=json.loads((out/"caption-cues.json").read_text("utf-8"))
        assert " ".join(c["text"] for c in cues)==" ".join(r["speak"] for r in rows)
        assert all(0<=c["start"]<c["end"]<=duration for c in cues)
        assert all(cues[i]["end"]<=cues[i+1]["start"]+.001 for i in range(len(cues)-1))
        # Review the delivered video itself: one actual mid-scene decoded frame per scene.
        sample_frames=[round((r["start"]+min(r["dur"]-.2,max(2.3,r["dur"]*.55)))*FPS) for r in rows]
        select="+".join(f"eq(n\\,{n})" for n in sample_frames)
        tiler=f"select='{select}',scale=270:480,tile=3x{math.ceil(len(rows)/3)}:nb_frames={len(rows)}:padding=0:margin=0:color=0xfff7e7"
        # Preserve the actual decoded frames and fill only unused contact cells.
        # Some ffmpeg builds leave an uninitialized-looking final tile even with
        # tile's color option. Assemble the archival JPEG from a lossless image.
        contact_source=out/"encoded-check-source.png"
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(video),"-vf",tiler,"-frames:v","1",str(contact_source)],check=True)
        with Image.open(contact_source) as decoded_contact:
            contact=decoded_contact.convert("RGB")
        assert contact.size==(810,480*math.ceil(len(rows)/3))
        contact_draw=ImageDraw.Draw(contact)
        for cell in range(len(rows),3*math.ceil(len(rows)/3)):
            xx=(cell%3)*270;yy=(cell//3)*480
            contact_draw.rectangle((xx,yy,xx+269,yy+479),fill=(255,247,231))
        contact.save(out/"encoded-check.jpg",quality=95,subsampling=0)
        contact_source.unlink()
        assert (out/"encoded-check.jpg").stat().st_size>5000
        r={"schema":SCHEMA,"manifest_sha256":digest(args.manifest),"film":f["key"],"language":f["language"],"part":f["part"],"total":f["total"],"title":f["title"],"seconds":round(duration,6),"bytes":video.stat().st_size,"video_sha256":digest(video),"width":W,"height":H,"fps":FPS,"video_codec":"h264","audio_codec":"aac","audio_hz":48000,"channels":2,"decoded_peak_db":max(peaks),"full_decode_pass":True,"faststart":True,"scenes":len(rows),"caption_cues":len(cues),"caption_timing":"phrase estimates within verified scene narration","srt_sha256":digest(out/"captions.srt"),"vtt_sha256":digest(out/"captions.vtt"),"renderer_sha256":digest(__file__),"film_sha256":hashlib.sha256(canonical(f)).hexdigest(),"synthetic_narration":True,"voice":VOICES[f["language"]],"no_spend":True,"original_schematic_art":True,"encoded_contact_sha256":digest(out/"encoded-check.jpg"),"encoded_sample_frames":sample_frames}
        r.update(release_id=m["release_id"], course_title=m["course_title"][f["language"]],
            render_context_sha256=render_context(m,f), module=f.get("module", ""),
            lesson=f.get("lesson"), prerequisites=f.get("prerequisites", []),
            encoding_renderer_sha256=rec["renderer_sha256"],
            contact_style="Actual decoded mid-scene frames; only unused cells filled cream RGB255,247,231")
        write_json(out/"render_receipt.json",r)
        print(json.dumps({"phase":"verify",**r}),flush=True)


def layout(args,m,films):
    """Native-font visual preflight, always isolated from production audio/media."""
    args.production=args.production / "layout-only"
    for film in films:
        out=prepare(args,m,film)
        rows=[];t=0.
        for source in film["scenes"]:
            row=dict(source)
            dur=max(6.,float(row.get("min_duration",row.get("minimum_seconds",0))))
            row.update(start=t,dur=dur,narration_seconds=dur-.5)
            rows.append(row);t+=dur
        write_json(out/"timed.json",rows)
        captions(out,film,rows)
        (out/"mix.wav").write_bytes(b"LAYOUT ONLY: NO AUDIO OR VIDEO\n")
        write_json(out/"voice-receipt.json",{"film_sha256":hashlib.sha256(canonical(film)).hexdigest(),"layout_only":True})
    graphics(args,m,films)
    print(json.dumps({"phase":"layout","films":len(films),"native_font":font_path(),"no_audio_or_video":True}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--manifest-sha256")
    p.add_argument("--production",type=Path,required=True)
    p.add_argument("--phase",choices=["check","layout","voice","graphics","preview","render","verify"],required=True)
    p.add_argument("--films")
    p.add_argument("--time-budget",type=float,default=48)
    args=p.parse_args()
    args.root=args.root.resolve();args.production=args.production.resolve();args.manifest=args.manifest.resolve()
    assert 0<args.time_budget<=90
    m=load(args);films=selected(m,args.films)
    # QPainter text uses the platform font database. Keep a GUI application
    # alive for offscreen frame production, including the exact pay counter.
    qt_app = None
    if args.phase in ("preview", "render"):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtGui import QGuiApplication
        qt_app = QGuiApplication.instance() or QGuiApplication([])
    if args.phase=="check":
        print(json.dumps({"schema":SCHEMA,"frozen":m.get("frozen"),"manifest_sha256":digest(args.manifest),"films":[{"key":f["key"],"scenes":len(f["scenes"]),"words":sum(len(r["speak"].split()) for r in f["scenes"]),"output":str(output(args,m,f))} for f in films]},ensure_ascii=False))
    else:
        globals()[args.phase](args,m,films)


if __name__=="__main__":
    main()

