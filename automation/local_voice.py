"""CPU fallback for colab_voice.ipynb: same model and settings, one wav per line, resumable.
Usage: /home/user/cbx/bin/python local_voice.py voice/lines.json voice/host_ref.wav OUT_DIR"""
import json, sys, time
from pathlib import Path
import torch, torchaudio
from chatterbox.tts import ChatterboxTTS

lines, ref, out = json.load(open(sys.argv[1])), sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
model = ChatterboxTTS.from_pretrained(device="cpu")
t0 = time.time()
for i, ln in enumerate(lines):
    dst = out / f"{ln['id']}.wav"
    if dst.exists():
        continue
    target = len(ln["text"].split()) / 2.6  # ~156 wpm
    best = None
    for k in range(2):  # retake only when the first take is far off natural pace (cut-off words, long pauses)
        torch.manual_seed(1000 * i + k)
        wav = model.generate(ln["text"], audio_prompt_path=ref, exaggeration=0.5, cfg_weight=0.5, temperature=0.7)
        err = abs(wav.shape[1] / model.sr - target) / target
        if best is None or err < best[0]:
            best = (err, wav)
        if err < 0.35:
            break
    torchaudio.save(str(dst.with_suffix(".tmp.wav")), best[1], model.sr)
    dst.with_suffix(".tmp.wav").rename(dst)
    print(f"{i + 1}/{len(lines)} {time.time() - t0:.0f}s err={best[0]:.2f} {ln['text'][:50]}", flush=True)
print("DONE")
