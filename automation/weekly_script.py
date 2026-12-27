"""Write the next unwritten week's YouTube script with Claude.

The schedule comes from the 26-week table in deliverables/ai-tools-channel-plan.md.
A week counts as done when deliverables/week<N>-*.md exists, so each run writes
exactly one new script (the lowest week number still missing) and then stops.

Usage:
  python automation/weekly_script.py          # write the next script
  python automation/weekly_script.py --check  # offline self-test, no API call
"""
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "deliverables"
PLAN = OUT / "ai-tools-channel-plan.md"
EXAMPLES = ["week1-script-ai-agents.md", "week2-script-build-ai-agent.md"]
MODEL = "claude-opus-5-6"
ROW = re.compile(r"^\| (\d+) \| ([^|]+?) \| (.+?) \|\s*$", re.M)

SYSTEM = """You write scripts for a faceless YouTube channel about AI tools. \
Voice: calm, plain English, honest, a little opinionated. The channel's promise is \
telling viewers what is real and what is hype, so every script needs the creator's own \
clear verdict or opinion, never a summary of other people's videos.

Rules:
- Match the structure and markdown format of the example scripts exactly: a title line \
"# Week N script: <title>", a header block (length, format, how to read), timed sections \
with **VO:**, **TEXT:** and **VISUAL:** (or **SCREEN:** for tutorials), then Production notes.
- About 1,200 spoken words (VO only) for an 8-minute video.
- Use web search to check every factual claim about tools, prices, free tiers, launches and \
news against current sources. Never invent numbers, quotes or features. If you can't verify \
something, leave it out.
- Mark each news fact or tool step the creator should re-check before recording with ✅.
- End with a "## Sources" section listing the URLs you relied on.
- Never tell viewers to give an AI permission to spend money, send messages or delete things \
without approving each action first.
- Output only the finished script in markdown, starting with the "# Week" title line."""


def schedule(plan_text):
    """[(week, format, idea)] from the plan's schedule table (other tables are skipped)."""
    section = plan_text.split("-week upload schedule", 1)[-1].split("\n## ", 1)[0]
    return [(int(n), f.strip("* "), idea.strip()) for n, f, idea in ROW.findall(section)]


def next_week(rows, out_dir):
    done = {int(m.group(1)) for p in out_dir.glob("week*-*.md")
            if (m := re.match(r"week(\d+)-", p.name))}
    return next((r for r in rows if r[0] not in done), None)


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60].rstrip("-")


def build_prompt(week, fmt, idea):
    examples = "\n\n".join(
        f'<example file="{name}">\n{(OUT / name).read_text()}\n</example>' for name in EXAMPLES)
    if fmt.lower() == "hot topic":
        task = ("This is a hot-topic week. Search the web for the single biggest AI tool or model "
                "launch of the past 7 days, pick the one ordinary viewers would care about most, "
                "and make it the subject. Write your own strong title for it.")
    else:
        task = f'Topic: "{idea}". Format: {fmt}. You may sharpen the title if it helps.'
    return (f"Here are the two scripts already published, for format, voice and continuity:\n\n"
            f"{examples}\n\nWrite the week {week} script. {task}\n"
            f"Close by teasing next week's video if you can tell what it is from the plan:\n\n"
            f"{PLAN.read_text()}")


def generate(week, fmt, idea):
    import anthropic  # only needed for a real run, not for --check

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    messages = [{"role": "user", "content": build_prompt(week, fmt, idea)}]
    for _ in range(5):  # web search can pause a long turn; resume it
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=64000,
            system=SYSTEM,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": 10}],
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=messages,
        ) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": msg.content})
    if msg.stop_reason != "end_turn":
        sys.exit(f"Stopped early ({msg.stop_reason}); nothing written.")
    text = "".join(b.text for b in msg.content if b.type == "text")
    start = text.find("# Week")
    if start < 0:
        sys.exit("Reply had no '# Week' title line; nothing written.")
    return text[start:].strip() + "\n"


def check():
    rows = schedule(PLAN.read_text())
    assert len(rows) == 26 and rows[0][0] == 1 and rows[-1][0] == 26, rows
    assert rows[8][1] == "Hot topic", rows[8]
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        assert next_week(rows, d)[0] == 1
        (d / "week1-x.md").touch(), (d / "week2-y.md").touch(), (d / "week10-z.md").touch()
        assert next_week(rows, d)[0] == 3
    assert slug("I Tried 10 Free AI Tools for a Week. Only 3!") == "i-tried-10-free-ai-tools-for-a-week-only-3"
    print("self-check ok; next week here:", next_week(rows, OUT))


def main():
    if "--check" in sys.argv:
        return check()
    row = next_week(schedule(PLAN.read_text()), OUT)
    if row is None:
        return print("All 26 weeks are written. Nothing to do.")
    week, fmt, idea = row
    script = generate(week, fmt, idea)
    title = script.splitlines()[0].split(":", 1)[-1]
    path = OUT / f"week{week}-script-{slug(title)}.md"
    path.write_text(script)
    print(f"Wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
