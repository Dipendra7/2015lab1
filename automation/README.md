# Weekly YouTube script and Short automation

Every Monday at 05:17 UTC, the GitHub Action `.github/workflows/weekly-youtube-script.yml` runs two steps.

1. **Script:** `weekly_script.py` finds the lowest week in the 26-week schedule (`deliverables/ai-tools-channel-plan.md`) that has no `deliverables/week<N>-*.md` file yet. Claude writes that week's script, checks facts with web search and adds sources.
2. **Short:** `weekly_short.py` takes the oldest script that has no Short yet and makes and posts a Short from it:
   - Claude condenses the script into three 15-second scenes, each with narration and 2–5 bold words on screen.
   - **Gemini Omni Flash** renders each scene as a vertical clip with voice and music. This is Google's current video model, the one behind Google Flow. Flow itself has no API.
   - ffmpeg joins the three clips into one 45-second video.
   - **Composio** uploads the video to YouTube with `#Shorts` and an "AI-generated" note in the description.
   - A log is saved to `deliverables/shorts/week<N>.json`, so no week is ever posted twice.

The Shorts start from week 1, so the first runs post weeks 1, 2, 3 and so on. Each run posts at most one Short.

## One-time setup

All of these are under the repository's **Settings → Secrets and variables → Actions**.

| Kind | Name | Where to get it |
|---|---|---|
| Secret | `ANTHROPIC_API_KEY` | Claude Console (platform.claude.com) → API keys |
| Secret | `GEMINI_API_KEY` | Google AI Studio → Get API key. Billing must be on: the video model is paid-tier only. |
| Secret | `COMPOSIO_API_KEY` | Composio dashboard → Settings → API keys |
| Variable | `COMPOSIO_YOUTUBE_ACCOUNT_ID` | Composio dashboard → Connected accounts → your **dpend_life** YouTube connection. Copy its ID, which starts with `ca_`. |
| Variable | `COMPOSIO_USER_ID` | Optional. The user ID shown on that same connection, if it isn't `default`. |
| Variable | `YOUTUBE_PRIVACY` | `private` (default), `unlisted` or `public`. **Set it to `public` once a test run looks good.** |

Then merge this into `master`: GitHub only runs scheduled workflows from the default branch.

**First test:** open **Actions → Weekly YouTube script and Short → Run workflow** and keep visibility on `private`. Watch the video in YouTube Studio. The rendered file is also attached to the run as `short-video`. If it's good, set `YOUTUBE_PRIVACY` to `public`, and from then on every Monday runs on its own.

Until `COMPOSIO_YOUTUBE_ACCOUNT_ID` is set, the Short step is skipped and only scripts are written.

**Using it in your own copy (fork):** GitHub turns off scheduled workflows in forks. Enable them in your fork's **Actions** tab and add your own keys.

## Cost per week (approximate, check your own billing)

- **Video:** 45 s at 720p × about $0.07/s, so about **$3.15**
- **Claude:** one script plus one Short plan, about **$1–2**
- **Composio and GitHub Actions:** usually covered by free tiers

## Good to know

- **Fit:** the dpend_life channel is currently described as "Workout, Travel and fun". AI-tools Shorts are a different topic, so consider updating the channel description, or point `COMPOSIO_YOUTUBE_ACCOUNT_ID` at another connection.
- **YouTube's AI rules:** every description says the visuals and voice are AI-generated. The scene prompts ban real people and logos. YouTube can still limit channels that post mass-produced content, which is why each Short is cut from an original, opinionated script.
- **Failures:** if Claude, the video model or the upload fails, the job stops, posts nothing and shows the error on the run. The script from step 1 is still saved.
- **Redoing a Short:** delete `deliverables/shorts/week<N>.json` and run the workflow again.
- **Offline tests, no API calls:** `python automation/weekly_script.py --check` and `python automation/weekly_short.py --check`
- **Claude model:** Claude Opus 5.6 needs your Console organisation to allow 30-day data retention. If runs fail with a retention error, change `CLAUDE`/`MODEL` in the two scripts to `claude-opus-5-5`.
