"""Make and post the next weekly Short on a Colab GPU with free/open models.

- Plan: Gemini 3.8 Flash (Gemini API free tier) condenses the script into 3 scenes.
- Voice: Kokoro-82M (open, Apache-2.0), one narration track per scene.
- Video: Wan2.2-TI2V-5B (open, Apache-2.0), 5 s vertical 720p shots, as many as each
  narration needs.
- Bold caption, joining and audio: ffmpeg.
- Posting: Composio -> YouTube, reusing weekly_short.upload().

Run it from automation/colab_short.ipynb (needs a 40 GB+ GPU: A100 or better).
Offline self-test: python automation/colab_short.py --check
"""
import json
import math
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import weekly_short as ws  # noqa: E402  (shared week picking, plan schema, upload)

PLAN_MODEL = "gemini-3.8-flash"
VIDEO_MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
W, H, FPS, FRAMES = 704, 1280, 24, 121  # ~5 s per shot, vertical
SHOT_SECONDS = FRAMES / FPS
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NEGATIVE = ("blurry, low quality, distorted, deformed hands, extra fingers, text, subtitles, "
            "watermark, logo, static frame, jpeg artifacts")


def shots_needed(audio_seconds):
    return max(1, math.ceil(audio_seconds / SHOT_SECONDS))


def make_plan(script_text, api_key):
    from google import genai

    resp = genai.Client(api_key=api_key).models.generate_content(
        model=PLAN_MODEL,
        contents=ws.PLAN_PROMPT.replace("{script}", script_text),
        config={"response_mime_type": "application/json",
                "response_json_schema": ws.PLAN_SCHEMA},
    )
    plan = json.loads(resp.text)
    ws.check_plan(plan)
    return plan


def narrate(scenes, workdir):
    import soundfile as sf
    import numpy as np
    from kokoro import KPipeline

    tts = KPipeline(lang_code="a")  # American English
    out = []
    for i, s in enumerate(scenes, 1):
        audio = np.concatenate([a for _, _, a in tts(s["narration"], voice="am_michael")])
        path = workdir / f"voice{i}.wav"
        sf.write(path, audio, 24000)
        out.append((path, len(audio) / 24000))
    return out


def load_video_pipe():
    import torch
    from diffusers import AutoencoderKLWan, WanPipeline

    vae = AutoencoderKLWan.from_pretrained(VIDEO_MODEL, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanPipeline.from_pretrained(VIDEO_MODEL, vae=vae, torch_dtype=torch.bfloat16)
    return pipe.to("cuda")


def render_shots(pipe, scene, n, workdir, idx):
    from diffusers.utils import export_to_video

    paths = []
    for k in range(n):
        frames = pipe(
            prompt=f"{scene['visual']} Vertical cinematic shot {k + 1} of {n}, varied camera angle.",
            negative_prompt=NEGATIVE, height=H, width=W, num_frames=FRAMES,
            guidance_scale=5.0, num_inference_steps=50,
        ).frames[0]
        p = workdir / f"scene{idx}_shot{k + 1}.mp4"
        export_to_video(frames, str(p), fps=FPS)
        paths.append(p)
        print(f"scene {idx}: shot {k + 1}/{n} done")
    return paths


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def caption_lines(text):
    """Upper-case caption, split onto two balanced lines when long."""
    words = text.upper().split()
    if len(" ".join(words)) <= 12 or len(words) < 2:
        return [" ".join(words)]
    cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def font_size(lines):
    # bold caps are ~0.68 em wide; keep the longest line within 88% of the frame width
    return min(84, int(0.88 * W / (0.68 * max(len(l) for l in lines))))


def caption_filter(textfile, size):
    # textfile= avoids escaping quotes/colons in the caption itself
    return (f"drawtext=fontfile={FONT}:textfile={textfile}:fontsize={size}:fontcolor=white:"
            f"borderw=6:bordercolor=black:line_spacing=12:x=(w-text_w)/2:y=h*0.12")


def build_scene(shots, voice, seconds, caption, workdir, idx):
    listfile = workdir / f"scene{idx}.txt"
    listfile.write_text("".join(f"file '{p.resolve()}'\n" for p in shots))
    textfile = workdir / f"caption{idx}.txt"
    lines = caption_lines(caption)
    textfile.write_text("\n".join(lines))
    out = workdir / f"scene{idx}.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", listfile, "-i", voice,
           "-vf", caption_filter(textfile, font_size(lines)), "-map", "0:v", "-map", "1:a",
           "-t", f"{seconds + 0.4:.2f}", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
           "-r", FPS, "-c:a", "aac", "-ar", "48000", out)
    return out


def join(scenes, out):
    inputs = sum((["-i", s] for s in scenes), [])
    streams = "".join(f"[{i}:v][{i}:a]" for i in range(len(scenes)))
    ffmpeg(*inputs, "-filter_complex", f"{streams}concat=n={len(scenes)}:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-movflags", "+faststart", out)
    return out


def run(gemini_key, workdir):
    nxt = ws.next_script(ws.OUT, ws.done_weeks())
    if nxt is None:
        print("Every written script already has a Short. Nothing to do.")
        return None
    week, path = nxt
    workdir.mkdir(parents=True, exist_ok=True)
    plan = make_plan(path.read_text(), gemini_key)
    print(json.dumps(plan, indent=2))
    voices = narrate(plan["scenes"], workdir)
    pipe = load_video_pipe()
    built = []
    for i, (scene, (voice, secs)) in enumerate(zip(plan["scenes"], voices), 1):
        shots = render_shots(pipe, scene, shots_needed(secs), workdir, i)
        built.append(build_scene(shots, voice, secs, scene["on_screen_text"], workdir, i))
    video = join(built, workdir / f"week{week}-short.mp4")
    data, privacy = ws.upload(plan, video)
    ws.LOG.mkdir(exist_ok=True)
    (ws.LOG / f"week{week}.json").write_text(json.dumps(
        {"week": week, "script": path.name, "privacy": privacy, "made_on": "colab",
         "plan": plan, "youtube": data}, indent=2, default=str) + "\n")
    print(f"Posted week {week} Short ({privacy}).")
    return video


def check():
    assert shots_needed(0) == 1 and shots_needed(5.0) == 1 and shots_needed(5.1) == 2
    assert shots_needed(14.9) == 3
    assert caption_lines("Three rules") == ["THREE RULES"]
    assert caption_lines("It's real: 3 rules") == ["IT'S REAL:", "3 RULES"]
    assert font_size(["X" * 30]) < font_size(["X" * 10]) <= 84
    f = caption_filter(pathlib.Path("/tmp/c.txt"), 60)
    assert "textfile=/tmp/c.txt" in f and "fontfile=" in f
    print("colab self-check ok")


if __name__ == "__main__":
    check()
