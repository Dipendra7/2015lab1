# Weekly YouTube script automation

Every Monday at 05:17 UTC, a GitHub Action (`.github/workflows/weekly-youtube-script.yml`) does this:

1. It reads the 26-week schedule in `deliverables/ai-tools-channel-plan.md`.
2. It finds the lowest week with no `deliverables/week<N>-*.md` file yet.
3. It asks Claude to write that week's script. Claude uses web search to check facts, matches the format of the week 1 and 2 scripts, and adds a Sources section.
4. It commits the new script to `deliverables/`.

Each run writes exactly one script, so the 26 weeks fill in one per week. Once all 26 exist, the job does nothing.

## One-time setup (about 5 minutes)

1. **Get a Claude API key:** go to the Claude Console at <https://platform.claude.com>, open **API keys**, and create a key. API usage is billed separately from a claude.ai subscription.
2. **Add the key to GitHub:** in this repository, open **Settings → Secrets and variables → Actions → New repository secret**. Name it `ANTHROPIC_API_KEY` and paste the key.
3. **Make sure the workflow is on the default branch (`master`).** GitHub only runs scheduled workflows from the default branch.
4. **Optional test run:** open **Actions → Weekly YouTube script → Run workflow**.

**Using it in your own copy (fork):** GitHub turns off scheduled workflows in forks. In your fork, open the **Actions** tab, enable workflows, then do steps 1, 2 and 4 with your own key.

## Good to know

- **Cost:** each run is one long Claude Opus 5.6 request with up to 10 web searches. Expect well under $2 per script. Check your actual usage in the Console.
- **Data retention:** Claude Opus 5.6 needs your Console organisation to allow 30-day data retention. If the run fails with a retention error, change `MODEL` in `weekly_script.py` to `claude-opus-5-5`.
- **Refusals:** if Claude declines a request, the server falls back to another model automatically (`fallbacks="default"`). If no script comes back, the job fails and writes nothing.
- **Changing topics:** edit the schedule table in `deliverables/ai-tools-channel-plan.md`. The job always reads the current table.
- **Redoing a week:** delete that week's file and run the workflow again.
- **Offline test, no API call:** `python automation/weekly_script.py --check`
- **Always review before recording:** the script marks the facts and tool steps to re-check with ✅. Publishing scripts without reading them risks mistakes and YouTube's reused-content rules.
