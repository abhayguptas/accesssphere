# AccessSphere

AccessSphere is a unified realtime accessibility and wellness app with two assistants:
- **Navigation Assistant:** visual scene guidance for blind and low-vision users
- **Wellness Coach:** stress-relief conversational guidance
- **Full-Demo Link:** https://youtu.be/YtR5lKScvzU
- **Wellness Coach Detailed Demo Link:** https://youtu.be/ewE--DlRmY8?si=N2njkrvN0-1BoTYf

## The problem we're solving

- **Independence and safety:** Blind and low-vision users often depend on a cane, a human guide, or pre-mapped routes. Real-world environments change constantly—obstacles, construction, crowds. We provide an AI that sees the same feed the user has (phone, glasses, or body-worn camera) and describes the scene, paths, and hazards in real time so users can navigate more confidently.
- **Stress in context:** Stress relief usually means either self-report (“rate your stress 1–10”) or a separate therapist visit. Many people need a short, private moment to vent and get one concrete technique—breathing, grounding—without booking a session. Our Wellness Coach runs in the same app: you talk, and when video is on it also reads posture and expressions to infer stress and tailor responses, then produces a session report you can revisit.

## Agents

- **Navigation Assistant**  
  Uses real-time video (YOLO + Gemini) to describe the environment in spatial terms—left, right, ahead, obstacles, landmarks—and answers questions about what’s around the user. It stays in character as a visual guide and never breaks the fourth wall. It can be scaled to support body-worn cameras (e.g. pendant or back-of-phone) so the agent effectively “sees everything” the user encounters and can guide them through unfamiliar spaces with low latency.

- **Wellness Coach**  
  A therapist-style assistant that infers stress from conversation and, when video is available, from posture, facial tension, and movement. It does not ask for a numeric stress level; it listens, reflects back, and offers one short technique (e.g. box breathing, grounding) per turn. Session data is logged as mood samples, key topics, and recommendations and persisted as JSON/Markdown reports for later review.

Both agents share the same Vision Agents + GetStream pipeline, so one backend and one call can serve either mode. Adding new agents (e.g. a reading assistant, a fall-detection companion) follows the same pattern: define the agent, plug into the launcher, and optionally add report types.

## Vision agents and low latency

The stack is built for **low-latency, real-time vision**: video and audio are processed in the same process, with Gemini reasoning over the stream. That makes it possible to:

- Run on a **phone’s back camera** or a **pendant camera** worn around the neck, so the agent sees the user’s path and surroundings continuously. For blind users, this “see everything” setup can provide turn-by-turn guidance, obstacle warnings, and scene descriptions without a human guide.
- Keep **wellness and navigation in one app**: same call, same infrastructure. Users can switch mode from the landing page without reconnecting.
- Scale **horizontally** by running more server instances behind a load balancer; each session is one process. Future work can add report aggregation, multi-session dashboards, and optional cloud storage for reports.

## Project Structure

```
accesssphere/
├── main.py
├── server.py
├── landing_page.py
├── mode.py
├── schemas.py
├── agent_utils.py
├── navigation_assistant_agent.py
├── wellness_agent.py
├── access_report_store.py
├── wellness_report_store.py
├── wellness_stress_processor.py
├── wellness_session_manager.py
├── wellness_stress_detection.py
├── wellness_therapist.md
├── sample.md                # Sample Wellness Coach session script (e.g. crypto loss)
├── yolo11n-pose.pt
├── pyproject.toml
├── .env.example
└── run.sh
```

## Single Command Run

From the repository root:

```bash
bash run.sh
```

This command installs/syncs dependencies and starts the unified app.

Then open:
- http://127.0.0.1:8000 (this machine)
- `http://<this-machine-ip>:8000` (other devices on the same LAN; server binds to 0.0.0.0)

## Demo and scripts

- **sample.md** — Example user script for a Wellness Coach session (e.g. “lost $10k in crypto”) so you can run a session and get a realistic report without improvising.

## Notes

- Use `accesssphere/.env.example` to create your environment variables.
- Both assistants are launched from one landing page and one backend process.
- Guide mode can disable YOLO pose overlay to avoid camera feed artifacts with `GUIDE_ENABLE_POSE_PROCESSOR=false`.
- If you see repeated `Vp8Decoder` warnings or unstable video frames, keep `DISABLE_VP8_CODEC=true` to prefer non-VP8 codecs.
- Reports are available directly on the landing page and via API endpoints: `/reports`, `/reports/{session_id}.json`, `/reports/{session_id}.md`.
