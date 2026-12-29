"""Build a ~10-minute YouTube video around five 4-second Google Flow host clips.

The Flow clips play with their own audio as the host's lines; between them a Piper
narrator carries the researched script over OpenMontage cards, charts, stills taken
from the Flow clips, and free Mixkit stock footage.

Usage: <openmontage .venv python> flow_longform.py FLOW_UPLOAD_DIR OPENMONTAGE_DIR [VOICE_DIR]
Render: npx remotion render src/FlowStyle.tsx FlowStyle OUT --props public/opus56/props.json
Writes remotion-composer/public/opus56/{props.json,narration.wav} and prints chapters.
Facts: anthropic.com/claude-opus-5-6-and-sonnet-5-6 and the Dec 21 2026 Claude changelog.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000
CLIPS = {  # name -> upload file prefix, with the line the host says
    "hook": "32f7b311",      # "Anthropic just launched Claude Opus 5.6 right after GPT-6."
    "rollout": "2fc15128",   # "Paid users get Opus 5.6, free users move to Sonnet 5.6"
    "rules": "93551668",     # "Expect stricter guardrails, slower self-checks and four prompt adjustments."
    "method": "00bd3a5c",    # "Same prompts, one run each, raw timers included, watch both"
    "demos": "5b68898e",     # "10 day-one builds. From ... physics and ... lasers to a three..."
}
STILLS = {  # name -> (clip, second): sharp frames reused as B-roll
    "marble": ("demos", 0.3), "laser": ("demos", 2.0), "forge": ("demos", 3.7),
    "stadium": ("method", 0.3), "hologram": ("method", 2.0), "portal": ("method", 3.7),
    "cad": ("rollout", 2.0), "cad2": ("rollout", 3.7), "dash": ("hook", 2.0), "studio": ("rules", 0.1),
}
# 1-second moments of the Flow clips, slowed 4x with motion interpolation: the stock-footage replacement
BROLL = [("hook", 1.0), ("hook", 2.0), ("rollout", 2.6), ("method", 0.1), ("method", 2.3),
         ("demos", 0.1), ("demos", 1.1), ("demos", 2.1), ("demos", 3.0), ("hook", 1.5)]
TARGET_LUFS = -16.0
BLUE, GREEN, PINK, YELLOW, GREY = "#38BDF8", "#34D399", "#F472B6", "#FACC15", "#64748B"


def hero(text, sub="", bg=None, accent=BLUE, overlay=0.6):
    c = {"type": "hero_title", "text": text, "subtitle": sub, "accentColor": accent}
    if bg:
        c.update(backgroundVideo=f"@stock:{bg}", backgroundOverlay=overlay)
    return c


SHORT = {"Opus 5.6": "Opus", "Sonnet 5.6": "Sonnet", "GPT-6.3 Astra": "GPT-6.3", "Gemini 4 Neon": "Gemini 4"}


def bars(title, data, colors=None):
    # short labels: the full model names overlap under the bars
    return {"type": "bar_chart", "title": title,
            "chartData": [{"label": SHORT.get(k, k), "value": v} for k, v in data],
            "chartColors": colors or [PINK, BLUE, GREY, GREY], "showValues": True, "showGrid": True}


def still(name, anim="zoom-in"):
    return {"source": f"@still:{name}", "animation": anim}


def stock(query):
    return {"stock": query}


# Each beat: ("clip", name) or (narration, [visuals]). Visuals share the beat's time evenly.
STORY = [
    ("Intro", [
        ("clip", "hook"),
        ("And this one is a big deal. On December twenty-first, Anthropic released two new models: "
         "Claude Opus 5.6 and Claude Sonnet 5.6. Same prices as before. A lot more capability. "
         "And some of the strictest safety rules Anthropic has ever shipped.",
         [hero("CLAUDE OPUS 5.6 IS HERE", "and Sonnet 5.6", bg="futuristic technology"),
          {"type": "stat_card", "stat": "Dec 21, 2026", "subtitle": "Opus 5.6 + Sonnet 5.6 launch"}]),
        ("Here's the context. OpenAI's GPT-6 Astra arrived back in September, and the comparison Anthropic "
         "uses now is against GPT-6.3 Astra and Google's Gemini 4 Neon. So this launch is Anthropic's answer "
         "in a very close race, and the timing, just before the holidays, is no accident.",
         [hero("THE AI RACE", "GPT-6.3 Astra  •  Gemini 4 Neon  •  Claude Opus 5.6", bg="futuristic city", accent=PINK),
          stock("server room")]),
        ("In the next ten minutes, I'll cover who gets which model, what the benchmarks really say against "
         "GPT-6.3 Astra and Gemini 4 Neon, what changed under the hood, the four adjustments builders need "
         "to make, and ten things worth building on day one. Let's get into it.",
         [{"type": "text_card", "text": "Who gets it  •  Benchmarks  •  What changed  •  4 adjustments  •  10 builds"},
          stock("typing on laptop")]),
    ]),
    ("What launched", [
        ("Let's start with what actually launched. Anthropic calls Opus 5.6 a substantial improvement on "
         "Opus 5.5, at exactly the same price: four dollars per million input tokens and twenty dollars per "
         "million output tokens.",
         [hero("WHAT LAUNCHED", "Opus 5.6", bg="data center"),
          {"type": "comparison", "title": "Price per million tokens (unchanged)", "leftLabel": "Opus 5.6",
           "leftValue": "$4 in / $20 out", "rightLabel": "Sonnet 5.6", "rightValue": "$2 in / $10 out"}]),
        ("The headline change is how it works. Anthropic says Opus 5.6 is more conscientious. It reads "
         "sources more deeply and does more to check its own work before answering. That matters, and "
         "we'll come back to the trade-off in a minute.",
         [{"type": "callout", "callout_type": "quote", "title": "Anthropic",
           "text": "More conscientious than Opus 5.5, reading sources deeply and doing more to check its work."},
          stock("programmer")]),
        ("The biggest jump is in vision and spatial awareness. In plain English: it's much better at building "
         "simulations and visualizations, front-end web work, reading dense charts and documents, producing "
         "3D models, and even creating its own images and videos.",
         [still("cad"), {"type": "text_card", "text": "Where Opus 5.6 improved most:  🧪 Simulations   🖥️ Front-end   📊 Dense charts   🧊 3D models   🖼️ Images   🎬 Video"},
          still("hologram")]),
        ("Sonnet 5.6 got a big upgrade too. It's greatly improved over Sonnet 5.5, still two dollars in and "
         "ten dollars out, and built for high-volume everyday work, like fixing bugs, drafting reports and "
         "filling in forms. Early testers say its answers are clearer and easier to read.",
         [hero("SONNET 5.6", "the everyday workhorse", bg="working on laptop", accent=GREEN), stock("office")]),
        ("Both models are rolling out in Claude Duet, Anthropic's proactive agent for everyday work. And their "
         "spatial skills power something new: Claude 3D Builds, an artifact where Claude creates and refines "
         "3D models from your instructions. Opus can also now work for hours with little steering, like "
         "auditing a large codebase or tracing an outage to its root cause.",
         [still("cad2", "zoom-out"), hero("CLAUDE 3D BUILDS", "new artifact type", accent=YELLOW), stock("code on screen")]),
        ("For businesses with strict privacy needs, there's one more detail. Opus 5.6 is available with zero "
         "data retention for eligible enterprise customers, on the Claude Platform or through supported cloud "
         "partners.",
         [{"type": "callout", "callout_type": "info", "title": "Enterprise privacy",
           "text": "Opus 5.6 is available with Zero Data Retention for eligible enterprise customers."}, stock("data center")]),
    ]),
    ("Who gets what", [
        ("clip", "rollout"),
        ("That's the short version. Here's the detail. On the free plan, Sonnet 5.6 is now the default model. "
         "Opus 5.6 needs a paid plan, which covers Pro, Max, Team and Enterprise.",
         [{"type": "comparison", "title": "Who gets which model", "leftLabel": "Free plan", "leftValue": "Sonnet 5.6",
           "rightLabel": "Paid plans", "rightValue": "Opus 5.6 + Sonnet 5.6"}]),
        ("One catch for companies. On Enterprise, both models are off by default, and an owner turns them on "
         "in Organization settings, under Models. Access and defaults update on January fifth, unless an owner "
         "opts out first.",
         [{"type": "callout", "callout_type": "warning", "title": "Enterprise",
           "text": "Off by default. Owner enables in Organization settings > Models. Defaults update January 5."},
          stock("office meeting")]),
        ("And a holiday bonus. Anthropic is raising usage limits up to two times for eligible paid plans, "
         "from December twenty-first to January third. If you've been waiting to try a big project, "
         "this is the window.",
         [{"type": "progress_bar", "progress": 100, "progressLabel": "Up to 2x usage · Dec 21 – Jan 3", "progressColor": GREEN},
          stock("christmas lights")]),
        ("For developers, the model names are claude-opus-5-6 and claude-sonnet-5-6, on the Claude Platform, "
         "AWS, Google Cloud and Microsoft Foundry, at the same token prices as the 5.5 models.",
         [{"type": "terminal_scene", "terminalTitle": "Claude Platform", "steps": [
             {"kind": "cmd", "text": "model = \"claude-opus-5-6\""}, {"kind": "cmd", "text": "model = \"claude-sonnet-5-6\""},
             {"kind": "pill", "text": "Claude Platform · AWS · Google Cloud · Foundry", "color": BLUE}]}]),
    ]),
    ("Benchmarks", [
        ("Now the part everyone wants: the benchmarks. One honest note first. These numbers come from "
         "Anthropic's own announcement, mostly at each model's highest effort setting, so treat them as a "
         "starting point, not the final word.",
         [{**still("dash"), "animation": "zoom-in"}, hero("THE BENCHMARKS", "Anthropic's published numbers", bg="server room", overlay=0.75)]),
        ("Agentic coding first. On FrontierCode 2.0, Opus 5.6 scores 57.6 percent. GPT-6.3 Astra scores 44.1, "
         "and Gemini 4 Neon 46.2. Even Sonnet 5.6, the cheaper model, beats both at 52.1.",
         [bars("FrontierCode 2.0 · agentic coding (%)", [("Opus 5.6", 57.6), ("Sonnet 5.6", 52.1), ("GPT-6.3 Astra", 44.1), ("Gemini 4 Neon", 46.2)])]),
        ("On Terminal-Bench 4.1 the gap is smaller: 73 percent for Opus, 67.3 for GPT-6.3 Astra, and 65.2 "
         "for Gemini 4 Neon.",
         [bars("Terminal-Bench 4.1 (%)", [("Opus 5.6", 73.0), ("Sonnet 5.6", 67.9), ("GPT-6.3 Astra", 67.3), ("Gemini 4 Neon", 65.2)])]),
        ("Against its own predecessor, the jump is clear. Opus 5.5 scored 47.3 on FrontierCode. Opus 5.6 scores "
         "57.6. That's more than ten points in one release.",
         [bars("FrontierCode 2.0 · Opus 5.5 vs 5.6 (%)", [("Opus 5.5", 47.3), ("Opus 5.6", 57.6)], [GREY, PINK]),
          {"type": "stat_card", "stat": "+10.3 pts", "subtitle": "Opus 5.5 → Opus 5.6 on FrontierCode"}]),
        ("On general intelligence, the Artificial Analysis index puts Opus 5.6 at 65, GPT-6.3 Astra at 61 "
         "and Gemini 4 Neon at 59. On legal work, Harvey's LAB benchmark gives Opus an Elo of 2219, "
         "ahead of GPT-6.3 Astra at 1996.",
         [bars("AA Intelligence Index v5.1", [("Opus 5.6", 65), ("Sonnet 5.6", 59), ("GPT-6.3 Astra", 61), ("Gemini 4 Neon", 59)]),
          bars("Harvey LAB 2.0 · legal work (Elo)", [("Opus 5.6", 2219), ("Sonnet 5.6", 2109), ("GPT-6.3 Astra", 1996), ("Gemini 4 Neon", 1719)])]),
        ("But Opus doesn't win everything. On AutomationBench, which tests business workflows, Gemini 4 Neon "
         "leads with 71 percent, against 63 for Opus. If your work is mostly business automation, "
         "test both before you commit.",
         [bars("AutomationBench 1.5 · business workflows (%)", [("Opus 5.6", 63), ("Sonnet 5.6", 50), ("GPT-6.3 Astra", 45), ("Gemini 4 Neon", 71)],
               [PINK, BLUE, GREY, GREEN]),
          {"type": "callout", "callout_type": "tip", "title": "Takeaway", "text": "Opus 5.6 leads coding, reasoning and legal. Gemini 4 Neon leads business workflows."}]),
        ("Some races are almost tied. On Terminal-Bench Science, which tests agentic scientific research, Opus "
         "scores 79.3 percent and GPT-6.3 Astra 78.9. That's a rounding error, not a win.",
         [bars("Terminal-Bench-Science 0.1 (%)", [("Opus 5.6", 79.3), ("Sonnet 5.6", 74.9), ("GPT-6.3 Astra", 78.9), ("Gemini 4 Neon", 70.5)])]),
        ("Where the new spatial skills show up is visual and physical work. On BenchCAD, a visual reasoning test "
         "with tools, Opus scores 91.4 percent. And in Anthropic's own robotics simulation runs, it scores 82.2, "
         "against 75.5 for GPT-6.3 Astra.",
         [{"type": "stat_card", "stat": "91.4%", "subtitle": "BenchCAD 2.1 · visual reasoning with tools"},
          bars("RoboDojo Sim · robotics (Anthropic's runs)", [("Opus 5.6", 82.2), ("Sonnet 5.6", 59.6), ("GPT-6.3 Astra", 75.5), ("Gemini 4 Neon", 44.2)])]),
        ("And on healthcare, the HealthBench Professional score is close: 76.7 for Opus, 75.1 for Gemini 4 "
         "Neon, and 72 for GPT-6.3 Astra.",
         [bars("HealthBench Professional (%)", [("Opus 5.6", 76.7), ("Sonnet 5.6", 76.1), ("GPT-6.3 Astra", 72.0), ("Gemini 4 Neon", 75.1)])]),
    ]),
    ("What changed", [
        ("clip", "rules"),
        ("Let's unpack that, starting with the guardrails. Anthropic built strong safeguards for the areas it "
         "sees as highest risk: biology, cybersecurity, cryptography, and a narrow slice of AI research, "
         "specifically training large language models from scratch. Not everyday coding.",
         [hero("STRICTER GUARDRAILS", "", bg="padlock", accent=PINK),
          {"type": "text_card", "text": "Safeguarded areas:  🧬 Biology   🛡️ Cybersecurity   🔐 Cryptography   🧠 LLM pretraining"}]),
        ("In most cases, a flagged request isn't refused. It's redirected to an earlier model, and you get a "
         "notification. Anthropic even held back the general release of Opus 5.6 to strengthen these protections.",
         [{"type": "callout", "callout_type": "info", "title": "What happens when a request is flagged",
           "text": "It is usually redirected to an earlier Claude model, with a notification."}, stock("cyber security")]),
        ("Anthropic admits these safeguards are conservative right now, and may block some valuable work. Their "
         "words: they would rather start too strict and narrow the rules over time than risk misuse. "
         "So if you work in security or biotech, expect some friction early on.",
         [{"type": "callout", "callout_type": "quote", "title": "Anthropic",
           "text": "We would rather start too strict, and narrow the safeguards as we reduce false positives over time."},
          stock("hacker")]),
        ("The slower self-checks are the flip side of that conscientiousness. Opus checks more before it "
         "answers, so some replies take longer. For hard tasks, that's usually a good trade.",
         [hero("SLOWER SELF-CHECKS", "more checking, longer answers", bg="thinking", accent=YELLOW)]),
        ("On safety more broadly, Anthropic says both models matched or improved on its recent models on most "
         "measures of misaligned behaviour in its automated audit. It also published a full system card, and "
         "updated Claude's constitution, the document that describes how its models should behave.",
         [{"type": "text_card", "text": "Safety paperwork that shipped:  🔍 Behaviour audit   📄 System card   📜 Updated constitution"}, stock("reading document")]),
        ("Now the four adjustments, mainly for anyone building on the API. One: structured outputs no longer "
         "guarantee a schema match. Validate what comes back, and be ready to retry.",
         [hero("4 ADJUSTMENTS", "for builders", accent=GREEN),
          {"type": "terminal_scene", "terminalTitle": "1 · Structured outputs", "steps": [
              {"kind": "out", "text": "schema match is no longer guaranteed"}, {"kind": "cmd", "text": "validate(response)  # retry if invalid"},
              {"kind": "pill", "text": "Always validate", "color": GREEN}]}]),
        ("Two: thinking summaries no longer stream, so show users a progress indicator instead of an empty "
         "screen. Three: on Sonnet 5.6, thinking is now always on.",
         [{"type": "terminal_scene", "terminalTitle": "2 · Thinking summaries", "steps": [
              {"kind": "out", "text": "thinking summaries no longer stream"}, {"kind": "pill", "text": "Show a progress indicator", "color": BLUE}]},
          {"type": "terminal_scene", "terminalTitle": "3 · Sonnet 5.6", "steps": [
              {"kind": "out", "text": "thinking is always on"}, {"kind": "pill", "text": "Budget for thinking time", "color": YELLOW}]}]),
        ("And four: the default effort level on the new models is medium. If you want maximum quality on "
         "hard work, set the effort higher yourself, and test whether it's worth the extra cost.",
         [{"type": "terminal_scene", "terminalTitle": "4 · Effort", "steps": [
              {"kind": "out", "text": "default effort: medium"}, {"kind": "cmd", "text": "effort = \"high\"  # for hard tasks"},
              {"kind": "pill", "text": "Set effort explicitly", "color": PINK}]}]),
    ]),
    ("How to test it fairly", [
        ("clip", "method"),
        ("That's the only fair way to compare models. Benchmarks are a start, but your own prompts matter more. "
         "So here's the method. Use the exact same prompt for both models. Give each one a single run, with no "
         "retries and no cherry-picking.",
         [still("stadium"), {"type": "text_card", "text": "Same prompt  •  One run each  •  No cherry-picking"}]),
        ("Keep the timer running, because speed is part of the result, especially now that Opus spends longer "
         "checking itself. Then score both on three things: does it work on the first run, does it look good, "
         "and how long did it take.",
         [still("portal"), {"type": "text_card", "text": "Score every build on:  ✅ Works first run   🎨 Looks good   ⏱️ Time taken"}]),
        ("Do that across a handful of real tasks from your own work, and you'll know more than any leaderboard "
         "can tell you.",
         [still("hologram", "zoom-out")]),
        ("Here's an example. Prompt both models with: build a marble run with three ramps and a loop, in one "
         "HTML file. Run each once. Open the result. Does the marble actually roll and stay on the track? "
         "Does it look like something you'd share? Write down the time. Repeat for five tasks, and add up the scores.",
         [{"type": "terminal_scene", "terminalTitle": "Example test", "steps": [
             {"kind": "cmd", "text": "prompt: \"Build a marble run with 3 ramps and a loop, in one HTML file\""},
             {"kind": "out", "text": "Model A ... done in 2m 14s"}, {"kind": "out", "text": "Model B ... done in 3m 02s"},
             {"kind": "pill", "text": "Score: works? looks good? time?", "color": GREEN}]}, still("marble", "zoom-out")]),
    ]),
    ("10 day-one builds", [
        ("clip", "demos"),
        ("Here are ten ideas that play to what Opus 5.6 is best at: spatial reasoning, simulations, 3D and "
         "visuals. Number one: a marble-run physics simulation, where you describe the track and Claude "
         "builds a working model you can watch roll.",
         [hero("10 DAY-ONE BUILDS", "", accent=YELLOW), still("marble")]),
        ("Two: a holiday laser light show, with beams, timing and colours you tweak in plain English. "
         "Three: a blacksmith forge with sparks and glowing metal, a great stress test for particle effects.",
         [still("laser"), still("forge")]),
        ("Four: a 3D-printable phone stand in Claude 3D Builds, then refine it with instructions like "
         "make it ten degrees steeper. Five: a full stadium scene, which tests scale and detail.",
         [still("cad"), still("stadium", "zoom-out")]),
        ("Six: an interactive floor plan you can explore like a hologram. Seven: a fantasy scene with a "
         "glowing portal, or a night-time globe of the Earth, to test lighting and atmosphere.",
         [still("hologram"), still("portal")]),
        ("Eight: hand it your densest chart or report and ask for the numbers back, since chart reading is one "
         "of the biggest upgrades. Nine: a live front-end dashboard from a rough sketch.",
         [still("dash"), still("cad2")]),
        ("And ten: let it audit a codebase you care about for an hour, with little steering, and see what it "
         "finds. Anthropic says this kind of long, independent work is where Opus 5.6 shines.",
         [stock("code on screen"), {"type": "stat_card", "stat": "Hours", "subtitle": "of independent work with little steering"}]),
    ]),
    ("Verdict", [
        ("Quick recap. Two new models at the same prices. Opus for paid plans, Sonnet as the new free default. "
         "Big gains in coding and visual work, with Gemini still ahead on business workflows. Stricter "
         "guardrails, more careful answers, and four changes for anyone building on the API.",
         [{"type": "text_card", "text": "Recap:  💲 Same prices   🆓 Sonnet free default   📈 Coding + visual gains   🛡️ Stricter guardrails"}]),
        ("So, should you switch? If you're on the free plan, you don't have to do anything. Sonnet 5.6 is "
         "already your default, and it's a real upgrade.",
         [hero("THE VERDICT", "", bg="sunrise city", accent=GREEN)]),
        ("If you pay for Claude and build things, switch to Opus 5.6 now, and use the double usage before "
         "January third to test it on your hardest work. If you build on the API, the price is the same, "
         "but validate structured outputs and set your effort level on purpose.",
         [{"type": "comparison", "title": "Should you switch?", "leftLabel": "Free users", "leftValue": "Already on Sonnet 5.6",
           "rightLabel": "Paid builders", "rightValue": "Switch to Opus 5.6 now"}, stock("typing on laptop")]),
        ("And if your work touches biology, security or cryptography, expect some requests to be redirected "
         "for now. Opus 5.6 isn't perfect, but on coding and visual work it's a clear step forward.",
         [{"type": "callout", "callout_type": "warning", "title": "Heads up", "text": "Bio, security and crypto requests may be redirected to an earlier model."}]),
        ("Which of the ten builds would you try first? Tell me in the comments. And if this helped, subscribe, "
         "because next time I'll run these builds head to head, same prompt, one run each, timer running. "
         "See you there.",
         [hero("WHICH BUILD FIRST?", "Tell me in the comments  •  Subscribe", bg="futuristic technology", accent=PINK)]),
    ]),
]


def sentences(text):
    return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“'])", text) if p.strip()]


def speakable(s):
    s = s.replace("claude-opus-5-6", "claude opus five six").replace("claude-sonnet-5-6", "claude sonnet five six")
    s = re.sub(r"(\d+)\.(\d)", lambda m: f"{m.group(1)} point {m.group(2)}", s)  # 5.6 -> 5 point 6
    return s.replace("GPT-6", "GPT 6").replace("3D", "3 D")


def word_times(text, start, dur):
    words = text.split()
    w = [len(x) + 2 for x in words]  # shortcut: timing by word length, not real alignment
    t, out = start, []
    for word, k in zip(words, w):
        d = dur * k / sum(w)
        out.append({"word": word, "startMs": round(t * 1000), "endMs": round((t + d) * 1000)})
        t += d
    out[-1]["pageBreakAfter"] = True
    return out


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16)


def check():
    words = sum(len(b[0].split()) for _, beats in STORY for b in beats if b[0] != "clip")
    clips = [b[1] for _, beats in STORY for b in beats if b[0] == "clip"]
    assert sorted(clips) == sorted(CLIPS), clips
    assert speakable("Opus 5.6 at 57.6") == "Opus 5 point 6 at 57 point 6"
    assert sentences("A b. C d! E?") == ["A b.", "C d!", "E?"]
    for _, beats in STORY:
        for b in beats:
            if b[0] != "clip":
                assert b[1], f"no visuals for: {b[0][:40]}"
    assert 1450 < words < 1800, words
    print(f"storyboard ok: {words} narration words, {len(clips)} Flow clips")
    return words


def lufs(path):
    err = subprocess.run(["ffmpeg", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(json.loads(err[err.rindex("{"):])["input_i"])


def gain(pcm, db):
    return np.clip(pcm.astype(np.float32) * 10 ** (db / 20), -32768, 32767).astype(np.int16)


def build(upload_dir, om_dir, voice_dir=None):

    pub = Path(om_dir) / "remotion-composer/public"
    out = pub / "opus56"
    (out / "flow").mkdir(parents=True, exist_ok=True)
    clip_files = {}
    for name, prefix in CLIPS.items():
        src = next(Path(upload_dir).glob(prefix + "*.mp4"))
        dst = out / "flow" / f"{name}.mp4"
        subprocess.run(["cp", str(src), str(dst)], check=True)
        clip_files[name] = dst
    for name, (clip, sec) in STILLS.items():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(sec), "-i", str(clip_files[clip]), "-frames:v", "1",
                        "-vf", "scale=1920:-1:flags=lanczos", str(out / "flow" / f"{name}.png")], check=True)

    broll = []
    for i, (clip, sec) in enumerate(BROLL):  # 1 s of source -> 4 s of smooth slow motion
        dst = out / "flow" / f"broll{i}.mp4"
        if not dst.exists():
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(sec), "-t", "1", "-i", str(clip_files[clip]), "-an",
                            "-vf", "setpts=4*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,scale=1920:1080:flags=lanczos",
                            "-c:v", "libx264", "-crf", "16", str(dst)], check=True)
        broll.append(str(dst.relative_to(pub)))
    missing = []

    if voice_dir:  # host voice cloned on Colab (colab_voice.ipynb): one wav per sentence id
        vd = Path(voice_dir)
        ids = [l["id"] for l in export_lines(vd / "lines.json")]
        missing_lines = [i for i in ids if not (vd / f"{i}.wav").exists()]
        assert not missing_lines, f"missing voice lines: {missing_lines[:5]}"
        listing = vd / "all.txt"
        listing.write_text("".join(f"file '{(vd / (i + '.wav')).resolve()}'\n" for i in ids))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing), str(vd / "all.wav")], check=True)
        voice_db = TARGET_LUFS - lufs(vd / "all.wav")  # one gain for every line keeps the delivery's dynamics

        def speak(ch_i, b_i, s_i, s):
            pcm = gain(decode(vd / f"{ch_i}-{b_i}-{s_i}.wav"), voice_db)
            loud = np.flatnonzero(np.abs(pcm) > 600)  # trim the model's lead-in/tail silence; our pauses set the rhythm
            return pcm[max(0, loud[0] - 1200): loud[-1] + 2400] if len(loud) else pcm
    else:
        from piper import PiperVoice, SynthesisConfig
        voice = PiperVoice.load(str(Path.home() / ".piper/models/en_US-ryan-high.onnx"))
        cfg = SynthesisConfig(length_scale=0.92)

        def speak(ch_i, b_i, s_i, s):
            pcm = np.concatenate([np.frombuffer(c.audio_int16_bytes, dtype=np.int16)
                                  for c in voice.synthesize(speakable(s), cfg)])
            return np.interp(np.arange(0, len(pcm), voice.config.sample_rate / RATE), np.arange(len(pcm)), pcm).astype(np.int16)
    audio, t = [], 0.0
    cuts, captions, overlays, chapters = [], [], [], []
    uses = {}

    def add(samples):
        nonlocal t
        audio.append(samples)
        t += len(samples) / RATE

    def silence(sec):
        add(np.zeros(int(RATE * sec), dtype=np.int16))

    def next_broll():
        uses["b"] = uses.get("b", -1) + 1
        return broll[uses["b"] % len(broll)]

    for ch_i, (chapter, beats) in enumerate(STORY):
        chapters.append((chapter, t))
        overlays.append({"type": "section_title", "text": chapter, "in_seconds": round(t, 2),
                         "out_seconds": round(t + 3.5, 2), "position": "top-left"})
        for b_i, beat in enumerate(beats):
            start = t
            if beat[0] == "clip":
                f = clip_files[beat[1]]
                add(gain(decode(f), TARGET_LUFS - lufs(f)))  # every host clip at the narration's loudness
                cuts.append({"id": f"c{ch_i}-{b_i}", "source": str(f.relative_to(pub)),
                             "in_seconds": round(start, 2), "out_seconds": round(t, 2)})
                silence(0.35)
                cuts[-1]["out_seconds"] = round(t, 2)  # hold the last frame through the breath
                continue
            text, visuals = beat
            for s_i, s in enumerate(sentences(text)):
                pcm = speak(ch_i, b_i, s_i, s)
                captions.extend(word_times(s, t, len(pcm) / RATE))
                add(pcm)
                silence(0.16)
            silence(0.3)
            step = (t - start) / len(visuals)
            for v_i, v in enumerate(visuals):
                a, z = start + v_i * step, start + (v_i + 1) * step
                vid = f"b{ch_i}-{b_i}-{v_i}"
                if "stock" in v:
                    cuts.append({"id": vid, "source": next_broll(), "broll": True, "rate": 1, "clipSeconds": 4,
                                 "in_seconds": round(a, 2), "out_seconds": round(z, 2)})
                    continue
                cut = {k: val for k, val in v.items()}
                if cut.get("source", "").startswith("@still:"):
                    cut["source"] = f"opus56/flow/{cut['source'][7:]}.png"
                if cut.get("backgroundVideo", "").startswith("@stock:"):
                    cut["backgroundVideo"] = next_broll()
                cut.setdefault("source", "")
                cut.update(id=vid, in_seconds=round(a, 2), out_seconds=round(z, 2))
                cuts.append(cut)
        silence(0.6)
    cuts[-1]["out_seconds"] = round(t + 2, 2)
    silence(2)
    pcm = np.concatenate(audio)
    import wave
    with wave.open(str(out / "narration.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE), w.writeframes(pcm.tobytes())
    # final pass: true-peak limit the whole track so nothing clips
    raw = out / "narration_raw.wav"
    (out / "narration.wav").rename(raw)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", "alimiter=limit=0.84:level=false",
                    "-ar", str(RATE), str(out / "narration.wav")], check=True)
    raw.unlink()
    subprocess.run(["cp", str(Path(__file__).parent / "remotion/FlowStyle.tsx"), str(Path(om_dir) / "remotion-composer/src/")], check=True)
    props = {"theme": "flat-motion-graphics", "cuts": cuts, "overlays": overlays, "captions": captions,
             "captionStyle": {"wordsPerPage": 6}, "audio": {"narration": {"src": "opus56/narration.wav", "volume": 1}}}
    (out / "props.json").write_text(json.dumps(props, indent=1))
    return t, chapters, missing


def export_lines(path):
    """Every narrated sentence in order, for voice cloning (automation/colab_voice.ipynb)."""
    lines = [{"id": f"{c}-{b}-{s}", "text": speakable(x)} for c, (_, beats) in enumerate(STORY)
             for b, beat in enumerate(beats) if beat[0] != "clip" for s, x in enumerate(sentences(beat[0]))]
    Path(path).write_text(json.dumps(lines, indent=1))
    return lines


if __name__ == "__main__":
    check()
    if len(sys.argv) > 2:
        total, chapters, missing = build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
        print(f"duration {total:.1f}s; stock queries with no clips: {missing}")
        for name, s in chapters:
            print(f"{int(s // 60)}:{int(s % 60):02d} {name}")

