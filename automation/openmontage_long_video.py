"""Turn the week 1 script into OpenMontage Explainer props + a Piper narration track.

Usage: <openmontage .venv python> build_week1.py SCRIPT.md OPENMONTAGE_DIR
Writes public/week1/narration.wav and public/week1/props.json inside remotion-composer.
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


if __name__ == "__main__":
    check()
    print("duration %.1fs, %d cuts, %d caption words" % build(Path(sys.argv[1]).read_text(), sys.argv[2]))
