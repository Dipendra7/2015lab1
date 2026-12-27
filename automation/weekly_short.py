"""Turn the next weekly script into a 45-second YouTube Short and post it.

Steps: Claude condenses deliverables/week<N>-*.md into 3 scenes -> Gemini Omni Flash
(the video model behind Google Flow) renders each as a 15 s vertical clip with
narration and bold on-screen text -> ffmpeg joins them -> Composio uploads the
result to YouTube. A log is written to deliverables/shorts/week<N>.json, so each
week is posted once and each run posts at most one Short.

Env: ANTHROPIC_API_KEY, GEMINI_API_KEY, COMPOSIO_API_KEY,
     COMPOSIO_YOUTUBE_ACCOUNT_ID (ca_...), COMPOSIO_USER_ID (optional),
     YOUTUBE_PRIVACY (public | unlisted | private; default private).

Usage:
  python automation/weekly_short.py          # make and post the next Short
  python automation/weekly_short.py --check  # offline self-test, no API calls
"""
import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "deliverables"
LOG = OUT / "shorts"
CLAUDE = "claude-opus-5-6"
VIDEO_MODEL = "gemini-omni-1.2-flash"
SCENES, SECONDS = 3, 15  # ~$0.07/s at 720p -> about $3.15 per Short

PLAN_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "description", "tags", "scenes"],
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["visual", "narration", "on_screen_text"],
                "properties": {
                    "visual": {"type": "string"},
                    "narration": {"type": "string"},
                    "on_screen_text": {"type": "string"},
                },
            },
        },
    },
}

PLAN_PROMPT = f"""Turn this long-form YouTube script into a {SCENES * SECONDS}-second vertical \
YouTube Short with exactly {SCENES} scenes of {SECONDS} seconds each.
- Scene 1 is the hook, scene 2 the single most useful idea or verdict, scene 3 a clear \
takeaway plus "full video on the channel".
- narration: what the narrator says, at most 35 words per scene, in the script's own voice. \
Keep only claims the script itself makes; add no new facts.
- on_screen_text: 2-5 bold words.
- visual: a concrete cinematic description for a video model (setting, subject, motion, \
lighting). No real people, no brand logos, no real product screenshots.
- title: under 70 characters, no clickbait the video can't back up.
- description: 2-3 sentences, then the line "Visuals and voice are AI-generated."
- tags: 5-8 lowercase keywords.

<script>
{{script}}
</script>"""


def done_weeks():
    return {int(p.stem[4:]) for p in LOG.glob("week*.json")}


def next_script(out_dir, done):
    scripts = sorted(
        (int(m.group(1)), p) for p in out_dir.glob("week*-*.md")
        if (m := re.match(r"week(\d+)-", p.name)))
    return next(((n, p) for n, p in scripts if n not in done), None)


def check_plan(plan):
    assert len(plan["scenes"]) == SCENES, f"expected {SCENES} scenes"
    for s in plan["scenes"]:
        assert all(s[k].strip() for k in ("visual", "narration", "on_screen_text")), s
        assert len(s["narration"].split()) <= 45, "narration too long for 15 s"
    assert 0 < len(plan["title"]) <= 100, "YouTube titles max 100 chars"


def make_plan(script_text):
    import anthropic

    msg = anthropic.Anthropic().beta.messages.create(
        model=CLAUDE,
        max_tokens=16000,
        output_config={"effort": "medium",
                       "format": {"type": "json_schema", "schema": PLAN_SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": PLAN_PROMPT.replace("{script}", script_text)}],
    )
    if msg.stop_reason != "end_turn":
        sys.exit(f"Claude stopped early ({msg.stop_reason}); nothing posted.")
    plan = json.loads(next(b.text for b in msg.content if b.type == "text"))
    check_plan(plan)
    return plan


def clip_prompt(scene):
    return (f"{scene['visual']} Vertical framing. Large bold white caption with a dark outline "
            f"near the top of the frame reads exactly: \"{scene['on_screen_text']}\". "
            f"A calm, clear, friendly adult narrator voiceover says exactly: "
            f"\"{scene['narration']}\" Soft background music. No other dialogue, no other text.")


def render(plan, workdir):
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    clips = []
    for i, scene in enumerate(plan["scenes"], 1):
        res = client.interactions.create(
            model=VIDEO_MODEL,
            input=clip_prompt(scene),
            response_format={"type": "video", "aspect_ratio": "9:16",
                             "duration": f"{SECONDS}s", "resolution": "720p"},
        )
        if not (res.output_video and res.output_video.data):
            sys.exit(f"No video came back for scene {i} (status: {res.status}); nothing posted.")
        clip = workdir / f"scene{i}.mp4"
        clip.write_bytes(base64.b64decode(res.output_video.data))
        clips.append(clip)
        print(f"rendered scene {i}")
    final = workdir / "short.mp4"
    inputs = sum((["-i", str(c)] for c in clips), [])
    streams = "".join(f"[{i}:v][{i}:a]" for i in range(len(clips)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
                    f"{streams}concat=n={len(clips)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-movflags", "+faststart", str(final)], check=True)
    return final


def upload(plan, video):
    from composio import Composio

    privacy = os.environ.get("YOUTUBE_PRIVACY") or "private"
    assert privacy in {"public", "unlisted", "private"}, privacy
    res = Composio().tools.execute(
        "YOUTUBE_MULTIPART_UPLOAD_VIDEO",
        arguments={
            "title": plan["title"][:90] + " #Shorts",
            "description": plan["description"],
            "tags": plan["tags"],
            "categoryId": "28",  # Science & Technology
            "privacyStatus": privacy,
            "videoFile": str(video),  # the SDK stages the local file for upload
        },
        connected_account_id=os.environ["COMPOSIO_YOUTUBE_ACCOUNT_ID"],
        user_id=os.environ.get("COMPOSIO_USER_ID") or None,
        # shortcut: runs the latest tool version; pin `version=` if an update ever breaks uploads.
        dangerously_skip_version_check=True,
    )
    if not res["successful"]:
        sys.exit(f"YouTube upload failed: {res['error']}")
    return res["data"], privacy


def check():
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        for name in ["week1-a.md", "week2-b.md", "week10-c.md", "notes.md"]:
            (d / name).touch()
        assert next_script(d, set())[0] == 1
        assert next_script(d, {1, 2})[0] == 10
        assert next_script(d, {1, 2, 10}) is None
    good = {"title": "t", "description": "d", "tags": [],
            "scenes": [{"visual": "v", "narration": "n", "on_screen_text": "x"}] * SCENES}
    check_plan(good)
    try:
        check_plan({**good, "scenes": good["scenes"][:2]})
        raise SystemExit("check_plan accepted 2 scenes")
    except AssertionError:
        pass
    assert '"Hi."' in clip_prompt({"visual": "v.", "narration": "Hi.", "on_screen_text": "X"})
    print("self-check ok; next Short here:", next_script(OUT, done_weeks()))


def main():
    if "--check" in sys.argv:
        return check()
    nxt = next_script(OUT, done_weeks())
    if nxt is None:
        return print("Every written script already has a Short. Nothing to do.")
    week, path = nxt
    plan = make_plan(path.read_text())
    work = pathlib.Path(os.environ.get("SHORT_WORKDIR") or tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    video = render(plan, work)
    data, privacy = upload(plan, video)
    LOG.mkdir(exist_ok=True)
    (LOG / f"week{week}.json").write_text(json.dumps(
        {"week": week, "script": path.name, "privacy": privacy, "plan": plan, "youtube": data},
        indent=2, default=str) + "\n")
    print(f"Posted week {week} Short ({privacy}).")


if __name__ == "__main__":
    main()
