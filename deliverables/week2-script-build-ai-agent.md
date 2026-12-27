# Week 2 script: Build Your First AI Agent in 10 Minutes (Free, No Code)

**Length:** about 9 minutes. That is about 1,030 spoken words (about 7 minutes of talking) plus about 2 minutes of silent screen time while you click through each step.
**Format:** voiceover + **screen recording** of the build + bold on-screen text. This is a tutorial, so screen recordings replace most of the stock clips.
**What viewers build:** a "Morning Brief" agent. Every morning it reads yesterday's emails, picks the 3 that need a reply, and sends a short summary **to you only**. It never replies to anyone. That keeps rule 2 from week 1.
**Tools used:** n8n (free, open-source automation tool with a built-in AI Agent block) + Gmail + a free-tier AI model key (Google Gemini).
**How to read this:** **VO** is what you say. **TEXT** is the bold on-screen words. **SCREEN** is what to record.

**Before you record:** build the agent yourself first, following the steps below, and record while you do it. Tool menus change often. Every step marked ✅ is something to check in the current version of n8n and Google AI Studio, and adjust the wording to match what you actually see.

---

## 0:00–0:30 · Hook

**SCREEN:** your phone showing a neat morning summary message: "3 emails need you today", with short bullet points
**TEXT:** "THIS AGENT READ MY INBOX" → "BUILT IN 10 MINUTES" → "FREE. NO CODE."

**VO:**
Every morning at seven, this lands on my phone. Three emails that actually need me, what each one wants, and how urgent it is. I didn't write it. An AI agent did, while I was asleep.

Last week I said the safest way to start with agents is to let them read, not act. So today we're building exactly that. Free, no code, about ten minutes.

And by the end, you'll understand how every AI agent works, not just this one.

---

## 0:30–1:30 · How an agent actually works

**SCREEN:** a simple animated diagram with four boxes: TRIGGER → BRAIN → TOOLS → OUTPUT
**TEXT:** "TRIGGER · BRAIN · TOOLS · OUTPUT"

**VO:**
Before we click anything, here's the whole idea in four boxes. Every agent you'll ever see, from a free one like ours to the ones big companies sell, is built from these.

**TEXT:** "1. TRIGGER: WHEN DOES IT START?"

**VO:**
One: the trigger. What makes it start? For us, it's a clock. Every morning at seven.

**TEXT:** "2. BRAIN: THE AI MODEL"

**VO:**
Two: the brain. That's the AI model. It reads, thinks and decides. We'll use a free one.

**TEXT:** "3. TOOLS: WHAT IT CAN TOUCH"

**VO:**
Three: tools. These are its hands, the things it's allowed to touch. Ours gets exactly one tool: reading your email. Nothing else.

**TEXT:** "4. OUTPUT: WHERE THE RESULT GOES"

**VO:**
Four: the output. Where does the result go? We'll send it to you, and only you.

That's it. Once you see these four boxes, AI agents stop being magic. They're just these four pieces, wired together.

---

## 1:30–2:30 · Setup: get the two free accounts

**SCREEN:** n8n sign-up page, then Google AI Studio's "Get API key" page ✅
**TEXT:** "YOU NEED: N8N + A FREE AI KEY"

**VO:**
We need two things, and both have free options.

First, n8n. It's an automation tool where you build things by dragging blocks around, and it has an AI Agent block built in. You can use the cloud version's free trial, or install it on your own computer for free. I'll put both links in the description. ✅

Second, a key for the brain. Go to Google AI Studio, sign in with your Google account, and click "Get API key." ✅ Their free tier is more than enough for one summary a day.

**TEXT:** "TREAT YOUR KEY LIKE A PASSWORD"

**VO:**
One warning. That key is like a password. Don't paste it into a video, a screenshot, or a chat with anyone. If you ever leak it by accident, delete it and make a new one. It takes ten seconds.

---

## 2:30–3:30 · Step 1: the trigger

**SCREEN:** in n8n, create a new workflow, click the plus button, search "Schedule", add the Schedule Trigger ✅, set it to every day at 7:00
**TEXT:** "STEP 1: EVERY DAY AT 7AM"

**VO:**
In n8n, create a new workflow. You'll see an empty canvas with a plus button. Click it, search for "Schedule," and pick the schedule trigger.

Set it to run every day, at seven in the morning. Pick whatever time you actually wake up. The point is that it's ready before you are.

That's box one done. Our agent now knows when to start.

**TEXT:** "✔ TRIGGER"

---

## 3:30–5:00 · Step 2: the brain and its instructions

**SCREEN:** add the "AI Agent" block after the trigger ✅; attach a chat model, choose Google Gemini, paste the key into a new credential ✅; then open the agent's prompt / system message field and type the instructions below
**TEXT:** "STEP 2: GIVE IT A BRAIN"

**VO:**
Now click the plus after the trigger and add the AI Agent block. This is the heart of the whole thing.

The agent needs a brain, so attach a chat model. Choose Google Gemini, create a new credential, and paste in the key you just made.

Now the most important part of the whole video: the instructions. This is where you tell the agent who it is and, just as importantly, what it must not do.

**SCREEN:** type this into the system message field (show it on screen long enough to pause and copy)

> You are my morning email assistant. Read my emails from the last 24 hours. Pick the 3 that most need a reply from me today. For each one, write: who it's from, what they want in one sentence, and how urgent it is (high, medium or low). Ignore newsletters, receipts and promotions. Never reply to, send, delete or change any email. If nothing needs me, say so in one line.

**TEXT:** "'NEVER REPLY, SEND OR DELETE'"

**VO:**
Notice that last part: never reply, send, delete or change anything. Write the limits into the instructions every single time. It's the same rule as last week. Least access, and you stay in charge.

And be specific about the format. "Three emails, one sentence each, with urgency" gets you a summary you can read in ten seconds. "Summarize my inbox" gets you an essay.

**TEXT:** "✔ BRAIN"

---

## 5:00–6:15 · Step 3: give it one tool

**SCREEN:** in the AI Agent block, add a tool, choose Gmail ✅, connect your Google account, set the operation to "get many messages" ✅, filter to the last day
**TEXT:** "STEP 3: ONE TOOL ONLY"

**VO:**
Right now our agent has a brain but no hands. It can't see your email. So in the agent block, add a tool and choose Gmail.

Connect your Google account. Set the action to getting messages, and limit it to the last day. Keep the limit small. Fewer emails means faster, cheaper and more accurate.

**TEXT:** "ONLY 'GET' — NO 'SEND'"

**VO:**
Here's the safety check. The only Gmail action we've given it is reading. There's no send action and no delete action attached. So even if the AI misunderstood something, it physically can't reply to your boss. That's the difference between telling an agent not to do something and making sure it can't.

One honest note: when you connect Gmail, Google may ask for wider permissions than reading. ✅ What actually limits the agent is which actions you attach here. So only ever attach the ones you need.

**TEXT:** "✔ TOOLS"

---

## 6:15–7:15 · Step 4: send the result to you

**SCREEN:** after the agent, add a Gmail "send a message" step ✅ with the **To** field set to your own address, subject "Morning Brief", body = the agent's output
**TEXT:** "STEP 4: SEND IT TO ME (ONLY ME)"

**VO:**
Last box: the output. After the agent, add one more step that sends the summary to you.

The easiest way is an email to yourself. Put your own address in the "To" field, type it in by hand, and set the subject to "Morning Brief." For the message, pick the agent's output from the list.

**TEXT:** "THE AGENT DOESN'T CHOOSE WHO GETS IT"

**VO:**
Notice what we did here. The agent doesn't decide where its summary goes. We fixed the address ourselves. The AI writes the summary. A plain, boring step delivers it. That split is how you build agents you can trust.

If you prefer your phone, you can swap this step for a message to yourself on Telegram or Slack instead. Same idea.

**TEXT:** "✔ OUTPUT"

---

## 7:15–8:15 · Test it, then fix it

**SCREEN:** click "Test workflow" ✅, show the summary arriving; then show one imperfect result (e.g. it picked a newsletter) and tighten the instructions
**TEXT:** "TEST BEFORE YOU TRUST"

**VO:**
Don't wait until tomorrow morning. Click test, and watch it run right now.

The first result probably won't be perfect. Mine picked a newsletter as "high urgency" the first time. That's normal. You don't fix it with code. You fix it with words.

I added one line: "Anything with an unsubscribe link is not urgent." Ran it again, and it was right.

**TEXT:** "FIX IT WITH WORDS, NOT CODE"

**VO:**
That's the real skill with agents. You build it once, then you coach it, like that new employee from last week. Test it three or four times this week, adjust the instructions, and only then switch it on for real.

When you're happy, flip the workflow to active. ✅ From tomorrow, it runs on its own.

---

## 8:15–9:00 · Recap and next video

**SCREEN:** the finished four-block workflow, zoomed out; then end screen
**TEXT:** "TRIGGER · BRAIN · TOOLS · OUTPUT"

**VO:**
So, that's your first AI agent. A trigger that wakes it up, a brain with clear instructions and clear limits, one tool that can only read, and an output that only goes to you.

Swap any one of those boxes, and you've got a completely different agent. A different trigger, a different tool, a different place to send it. Same four pieces.

**TEXT:** "WHAT WOULD YOUR AGENT DO?"

**VO:**
So tell me in the comments: what's the first boring job you'd hand to an agent? I'll read them, and the best idea might become a future video.

Next week, I tested ten free AI tools for a whole week, and only three were worth keeping. See you there.

---

## Production notes

- **Record your own build.** The screen recording is the video. Use a test Gmail account or blur the inbox: never show real email contents, addresses or your API key on screen.
- **Zoom in** on every click (most editors have auto-zoom). Viewers on phones can't read a full desktop screen.
- **Pin the instructions text** in the description and pinned comment so people can copy it.
- **Description links:** n8n (cloud and self-host), Google AI Studio. Say clearly whether any link is an affiliate link.
- **Chapters:** 0:00 What it does · 0:30 How agents work · 1:30 Free setup · 2:30 Trigger · 3:30 Brain & instructions · 5:00 Tools · 6:15 Output · 7:15 Test & fix · 8:15 Recap
- **Thumbnail idea:** your phone showing "3 emails need you today", text "AI READS MY INBOX", with a small "FREE" badge.
- **Pinned comment:** "What's the first boring job you'd give an agent?"
- **Free-tier caveat:** free limits and trial lengths change. Check them on the day you record, and say "at the time of recording" in the video.
