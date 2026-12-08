"""Adım 3: ElevenLabs karakter zamanlamalarından kelime kelime vurgulu (Reels tarzı) altyazı basar. Ücretsiz, lokal (ffmpeg + libass).

Kullanım: python -I scripts/step3_captions.py <video.mp4> <ses_zamanlamalar.json> <çıktı.mp4> [ffmpeg_yolu]
"""
import json, re, subprocess, sys
from pathlib import Path

VIDEO, TIMES, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]).resolve()
FFMPEG = sys.argv[4] if len(sys.argv) > 4 else "ffmpeg"
FONTS_DIR = "/System/Library/Fonts/Supplemental"  # macOS, Arial Bold
MAX_WORDS = 3                  # ekranda aynı anda en fazla kelime
HIGHLIGHT = "&H0000D7FF&"      # sarı-turuncu (ASS renk sırası: &HBBGGRR&)


def tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


def words_from_timestamps(ts):
    chars, starts, ends = [], [], []
    for chunk in ts:
        chars += chunk["characters"]
        starts += chunk["character_start_times_seconds"]
        ends += chunk["character_end_times_seconds"]
    words, cur = [], None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur: words.append(cur); cur = None
            continue
        if cur is None: cur = {"text": "", "start": s, "end": e}
        cur["text"] += c; cur["end"] = e
    if cur: words.append(cur)
    for w in words:
        w["brk"] = bool(re.search(r"[.,!?;:…][\"“”')]*$", w["text"]))  # cümle sonu: kutu burada biter
        w["text"] = tr_upper(re.sub(r"[.,!?;:\"“”…]", "", w["text"]))
    return [w for w in words if w["text"]]


def ts(t):
    h, rem = divmod(max(t, 0), 3600); m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def build_ass(words, w, h):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial,{int(h*0.045)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{int(h*0.0045)},{int(h*0.002)},2,60,60,{int(h*0.30)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    groups, g = [], []
    for w in words:  # en fazla MAX_WORDS kelime; noktalamada kutu biter
        g.append(w)
        if len(g) == MAX_WORDS or w.get("brk"):
            groups.append(g); g = []
    if g:
        groups.append(g)
    for gi, g in enumerate(groups):
        for wi, word in enumerate(g):
            start = word["start"]
            if wi + 1 < len(g):
                end = g[wi + 1]["start"]
            elif gi + 1 < len(groups):
                end = groups[gi + 1][0]["start"]
            else:
                end = word["end"] + 0.4
            text = " ".join(
                (f"{{\\c{HIGHLIGHT}}}{x['text']}{{\\c&H00FFFFFF&}}" if x is word else x["text"]) for x in g
            )
            lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{text}")
    return head + "\n".join(lines) + "\n"


def probe_size(video):
    out = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video)], capture_output=True, text=True).stderr
    m = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", out)
    return int(m.group(1)), int(m.group(2))


words = words_from_timestamps(json.loads(TIMES.read_text())["timestamps"])
w, h = probe_size(VIDEO)
ass_path = OUT.with_suffix(".ass")
ass_path.write_text(build_ass(words, w, h), encoding="utf-8")
subprocess.run([
    FFMPEG, "-y", "-loglevel", "error", "-i", str(VIDEO.resolve()),
    "-vf", f"ass={ass_path.name}:fontsdir={FONTS_DIR}",
    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", OUT.name,
], check=True, cwd=OUT.parent)
ass_path.unlink()
print("ok", OUT, [x["text"] for x in words])
