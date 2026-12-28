"""Turn the week 1 script into OpenMontage Explainer props + a Piper narration track.

Usage: <openmontage .venv python> openmontage_long_video.py SCRIPT.md OPENMONTAGE_DIR [--footage]
Writes public/week1/narration.wav and public/week1/props.json inside remotion-composer.
--footage keeps the narration and swaps the plain cards for free Mixkit stock clips
(no key, no attribution needed) with each title shown over the footage for 4 s.
"""
import json
import re
import sys
import wave
from pathlib import Path

RATE_GAP = {"sentence": 0.25, "paragraph": 0.6, "section": 1.0}
COLORS = [("#FACC15", "#0B1020"), ("#38BDF8", "#111827"), ("#34D399", "#0B1020"), ("#F472B6", "#111827")]


def clean(text):
    text = text.replace("✅", "").replace("*", "").replace("€", " euros ").strip()
    return re.sub(r"\s+", " ", text)


def parse(md):
    """-> [(section_title, [card, ...], [paragraph, ...]), ...]"""
    body = md.split("\n## 0:00", 1)[1].split("\n## Production notes", 1)[0]
    segments = []
    for sec in ("## 0:00" + body).split("\n## ")[0:]:
        lines = sec.strip().splitlines()
        title = lines[0].split("·", 1)[-1].strip().lstrip("#").strip()
        cards, paras, mode = [], [], None
        for line in lines[1:]:
            s = line.strip()
            if s.startswith("**TEXT:**"):
                if paras or (cards and mode == "vo"):
                    segments.append((title, cards, paras))
                    cards, paras = [], []
                cards = [c.strip().strip('"“”').strip("'") for c in re.split(r"→|\|", s[9:]) if c.strip()]
                mode = "text"
            elif s.startswith("**VO:**"):
                mode = "vo"
            elif s.startswith("**") or s == "---" or not s:
                continue
            elif mode == "vo":
                paras.append(clean(s))
        if cards or paras:
            segments.append((title, cards, paras))
    return segments


def sentences(paragraph):
    return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“'])", paragraph) if p.strip()]


def word_times(sentence, start, dur):
    words = sentence.split()
    weights = [len(w) + 2 for w in words]  # shortcut: timing by word length, not real alignment
    total, t, out = sum(weights), start, []
    for w, k in zip(words, weights):
        d = dur * k / total
        out.append({"word": w, "startMs": round(t * 1000), "endMs": round((t + d) * 1000)})
        t += d
    out[-1]["pageBreakAfter"] = True
    return out


def build(md, om_dir):
    from piper import PiperVoice, SynthesisConfig

    voice = PiperVoice.load(str(Path.home() / ".piper/models/en_US-ryan-high.onnx"))
    rate = voice.config.sample_rate
    out_dir = Path(om_dir) / "remotion-composer/public/week1"
    out_dir.mkdir(parents=True, exist_ok=True)
    pcm, t = bytearray(), 0.0
    cuts, captions, overlays = [], [], []

    def silence(sec):
        nonlocal t
        pcm.extend(b"\x00\x00" * int(rate * sec))
        t += sec

    last_title = None
    for i, (title, cards, paras) in enumerate(parse(md)):
        if title != last_title:
            if last_title is not None:
                silence(RATE_GAP["section"])
            last_title = title
        seg_start = t
        for para in paras:
            for s in sentences(para):
                audio = b"".join(c.audio_int16_bytes for c in voice.synthesize(s, SynthesisConfig(length_scale=1.1)))
                dur = len(audio) / 2 / rate
                captions.extend(word_times(s, t, dur))
                pcm.extend(audio)
                t += dur
                silence(RATE_GAP["sentence"])
            silence(RATE_GAP["paragraph"] - RATE_GAP["sentence"])
        cards = cards or [title.upper()]
        step = (t - seg_start) / len(cards)
        for k, card in enumerate(cards):
            accent, bg = COLORS[(i + k) % len(COLORS)]
            cuts.append({"id": f"s{i}-{k}", "source": "", "type": "hero_title",
                         "in_seconds": round(seg_start + k * step, 2),
                         "out_seconds": round(seg_start + (k + 1) * step, 2),
                         "text": card, "subtitle": title, "accentColor": accent,
                         "color": "#F8FAFC", "backgroundColor": bg})
    cuts[-1]["out_seconds"] = round(t + 1.5, 2)
    silence(1.5)
    with wave.open(str(out_dir / "narration.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate), w.writeframes(bytes(pcm))
    props = {"theme": "flat-motion-graphics", "cuts": cuts, "overlays": overlays, "captions": captions,
             "captionStyle": {"wordsPerPage": 6}, "audio": {"narration": {"src": "week1/narration.wav", "volume": 1}}}
    (out_dir / "props.json").write_text(json.dumps(props, indent=1))
    return t, len(cuts), len(captions)


def check():
    md = Path(sys.argv[1]).read_text()
    segs = parse(md)
    assert segs[0][1][:2] == ["AI BOUGHT A ROBOT", "CYBER WAR?"], segs[0][1]
    assert segs[1][1] == ["CHATBOT = ANSWERS", "AGENT = ACTIONS"], segs[1][1]
    assert all(p for _, _, p in segs), "every card group needs narration"
    assert sentences("Hi there. It's done! Ok?") == ["Hi there.", "It's done!", "Ok?"]
    words = sum(len(p.split()) for _, _, ps in segs for p in ps)
    assert 1100 < words < 1400, words
    print(f"parse ok: {len(segs)} segments, {words} words")


# Stock search terms per title card, from the script's VISUAL notes.
FOOTAGE = {
    "AI BOUGHT A ROBOT": ["robot arm", "robot"], "CYBER WAR?": ["hacker", "cyber security"],
    "LIGHTS OFF": ["smart home", "light bulb"], "REAL OR HYPE?": ["futuristic technology"],
    "CHATBOT = ANSWERS": ["chatting on phone", "typing on laptop"],
    "AGENT = ACTIONS": ["online shopping laptop", "computer mouse click"],
    "STORY #1": ["robot", "online shopping"], "WHO DECIDED?": ["person thinking computer", "programmer"],
    "5 STEPS. NO HUMAN CLICKS.": ["delivery package"], "VERDICT: HALF TRUE": ["cardboard box"],
    "STORY #2": ["cyber security"], "REAL: FASTER, CHEAPER ATTACKS": ["code on screen", "email inbox", "padlock"],
    "VERDICT: MOSTLY REAL (BAD NAME)": ["server room"], "STORY #3": ["smart home"],
    "DIM THE LIVING ROOM AT 10PM": ["living room lamp night", "dimming lights"],
    "NO MENUS. JUST ASK.": ["smart speaker", "smartphone app"], "VERDICT: REAL (AND USEFUL)": ["thermostat"],
    "THE REAL RISK": ["working on laptop", "office"], "1. GIVE THE LEAST ACCESS": ["key lock"],
    "2. APPROVE MONEY & MESSAGES": ["credit card payment"], "3. KEEP A LOG": ["writing notebook"],
    "SAFE FIRST TASK": ["messy desk", "organizing files"], "SHOW ME THE PLAN FIRST": ["planning board", "computer screen"],
    "WOULD YOU LET AI SPEND €20 FOR YOU?": ["credit card online", "robot"],
}
CLIP_MAX = 6.0  # seconds a clip stays on screen before the next cut


def probe(path):
    import subprocess
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def fill(start, end, pool):
    """Back-to-back (clip, in, out) covering [start, end), cycling through pool [(path, dur)]."""
    out, t, k = [], start, 0
    while end - t > 0.05:
        path, dur = pool[k % len(pool)]
        d = min(CLIP_MAX, dur - 0.3, end - t)
        if end - t - d < 1.5:  # don't leave a sliver; stretch this shot if the clip is long enough
            d = min(end - t, dur - 0.3)
        out.append((path, round(t, 2), round(t + d, 2)))
        t, k = t + d, k + 1
    return out


def add_footage(om_dir):
    sys.path.insert(0, str(om_dir))
    from tools.video.direct_clip_search import DirectClipSearch

    pub = Path(om_dir) / "remotion-composer/public"
    props_path = pub / "week1/props.json"
    props = json.loads(props_path.read_text())
    cards = [c for c in props["cuts"] if c["type"] == "hero_title"] or props["cards"]
    queries = sorted({q for c in cards for q in FOOTAGE.get(c["text"], ["technology"])})
    res = DirectClipSearch().execute({"output_dir": str(pub / "week1/stock"), "sources": ["mixkit"],
                                      "queries": [{"query": q, "slot_id": q} for q in queries],
                                      "clips_per_query": 3, "filters": {"min_width": 1280}, "timeout_seconds": 1500})
    if not res.success:
        raise SystemExit(f"stock search failed: {res.error}")
    by_query = {}
    for c in res.data["clips"]:
        dur = probe(c["path"])
        if dur >= 2.5:
            by_query.setdefault(c.get("slot_id") or c.get("query"), []).append(
                (str(Path(c["path"]).relative_to(pub)), dur))
    fallback = [x for v in by_query.values() for x in v]
    if not fallback:
        raise SystemExit(f"no usable clips: {res.data.get('errors')}")
    cuts, overlays, used = [], [], 0
    for i, card in enumerate(cards):
        end = cards[i + 1]["in_seconds"] if i + 1 < len(cards) else card["out_seconds"]  # also covers section pauses
        pool = [x for q in FOOTAGE.get(card["text"], []) for x in by_query.get(q, [])]
        pool = pool or fallback[used % len(fallback):] + fallback[:used % len(fallback)]
        used += 1
        for n, (src, a, b) in enumerate(fill(card["in_seconds"], end, pool)):
            cuts.append({"id": f"{card['id']}-v{n}", "source": src, "in_seconds": a, "out_seconds": b})
        overlays.append({"type": "hero_title", "text": card["text"], "subtitle": card["subtitle"],
                         "accentColor": card["accentColor"], "in_seconds": card["in_seconds"],
                         "out_seconds": round(min(card["in_seconds"] + 4, end), 2)})
    props.update(cards=cards, cuts=cuts, overlays=overlays)
    props_path.write_text(json.dumps(props, indent=1))
    missing = [q for q in queries if q not in by_query]
    return len(cuts), len(fallback), missing


def check_fill():
    pool = [("a", 10.0), ("b", 3.0)]
    shots = fill(0, 20, pool)
    assert shots[0][1] == 0 and shots[-1][2] == 20, shots
    assert all(b - a <= CLIP_MAX + 1.5 and b - a > 0 for _, a, b in shots), shots
    assert all(s[2] == n[1] for s, n in zip(shots, shots[1:])), "shots must be back to back"
    assert all(b - a <= dict(pool)[p] - 0.3 + 1e-9 for p, a, b in shots), "never past a clip's end"


if __name__ == "__main__":
    check()
    check_fill()
    if "--footage" in sys.argv:
        print("%d shots from %d clips; no clips for: %s" % add_footage(sys.argv[2]))
        sys.exit()
    print("duration %.1fs, %d cuts, %d caption words" % build(Path(sys.argv[1]).read_text(), sys.argv[2]))
