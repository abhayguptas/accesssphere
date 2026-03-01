# Sample Wellness Coach Session — User Script

Use this script to run a **single Wellness Coach session** that produces a realistic report. The scenario: **you lost a significant amount of money in crypto** and are stressed. The coach will infer stress from your words and (if video is on) from your posture and expressions; you do **not** need to rate your stress on a number.

---

## Scenario

- **Context:** You invested in cryptocurrency and lost around $10,000. You’re anxious, can’t sleep well, and keep replaying the decision. You’re not in crisis; you want to vent and get one practical next step.
- **Goal:** Have a short conversation so the coach logs mood, topics, and recommendations and the generated report looks like a real session (key topics like “financial loss” or “crypto”, stress levels inferred, and actionable recommendations).

---

## Suggested user script (what to say)

Say these in your own words; timing and exact phrasing can vary. Keep turns short (1–3 sentences) so the coach can respond and log.

1. **Opening (when coach asks how you’ve been or what’s on your mind)**  
   *“I’ve been really stressed. I lost a lot of money in crypto—like ten thousand dollars—and I can’t stop thinking about it.”*

2. **When the coach reflects or asks a follow-up (e.g. sleep, sleep, energy)**  
   *“My sleep’s been bad. I lie there going over what I should have done. And I feel stupid—like I should have known better.”*

3. **When the coach asks what feels hardest right now**  
   *“The guilt and the ‘what if.’ And I’m worried it’s going to happen again if I make another big decision.”*

4. **If the coach offers a technique (e.g. box breathing or grounding)**  
   Do the exercise briefly (e.g. 30–60 seconds of breathing), then say something like:  
   *“That helped a bit. I feel a little calmer.”*

5. **Closing (when the coach summarizes or asks for one next step)**  
   *“I’ll try to limit how much I check prices and set a time at night to stop. And maybe I’ll do this again when it gets overwhelming.”*

Then end the call so the coach can run `finalize_with_ai` and generate the report.

---

## Optional: behavior on camera

If your camera is on, the coach can infer stress from:

- **Posture:** Sit with shoulders slightly raised or hunched at the start; relax them a bit after the breathing exercise.
- **Face:** Look a bit tense or tired at first; soften after the technique.
- **Movement:** A little fidgeting early on; more still toward the end.

You don’t need to exaggerate; small cues are enough for the model to log notes like “tense shoulders” or “restless” in mood samples.

---

## What the report will look like

After the session, the report (JSON + Markdown) will typically include:

- **Overview:** Duration, initial/final stress (e.g. 7–8 down to 5–6), stress change, peak/lowest.
- **Mood samples:** Timestamps, stress level (1–10), notes (e.g. “Inferred from: said lost $10k in crypto, raised shoulders”), and optional context (e.g. “financial loss”, “guilt”).
- **Key topics:** e.g. `financial loss`, `crypto`, `sleep`, `guilt` (from `add_topic`).
- **Exercises completed:** e.g. “Box breathing (effectiveness: 4/5)” if you did one and the coach logged it.
- **Insights:** Short summary of how the session went and what the coach noticed.
- **Recommendations:** 1–3 actionable items (e.g. limit price checking, set a wind-down time, return for another session when overwhelmed).

Use this script to get a **realistic-looking report** for demos or screenshots without improvising. For a full demo flow, see **video_script.md**.
