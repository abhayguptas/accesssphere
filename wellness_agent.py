"""
Wellness Coach Agent - Core agent wiring using Vision Agents framework.

Creates the Wellness Coach agent with:
  - Gemini Realtime LLM (audio + optional video)
  - Deepgram STT for real-time speech recognition
  - ElevenLabs TTS for natural voice output
  - StressReliefProcessor for session tracking
  - LLM-callable tools for mood/exercise logging and report generation
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from getstream.video.rtc.pb.stream.video.sfu.models.models_pb2 import (
    TrackType as StreamTrackType,
)
from google.genai.types import TurnCoverage
from vision_agents.core import Agent, User
from vision_agents.plugins import gemini, getstream

try:
    from .agent_utils import configure_webrtc_codec_preferences
except ImportError:
    from agent_utils import configure_webrtc_codec_preferences

try:
    from .wellness_stress_processor import StressReliefProcessor
except ImportError:
    from wellness_stress_processor import StressReliefProcessor

load_dotenv()

logger = logging.getLogger(__name__)


def _is_truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


async def create_agent(**kwargs) -> Agent:
    """
    Create the Wellness Coach with full Vision Agents integration.
    """
    logger.info("Creating Wellness Coach agent...")
    configure_webrtc_codec_preferences()

    stream_api_key = os.getenv("STREAM_API_KEY")
    stream_api_secret = os.getenv("STREAM_API_SECRET")
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    # Validate required credentials
    missing = [k for k, v in {
        "STREAM_API_KEY": stream_api_key,
        "STREAM_API_SECRET": stream_api_secret,
        "GEMINI_API_KEY": gemini_api_key,
    }.items() if not v]
    if missing:
        raise ValueError(f"Missing required API keys: {', '.join(missing)}")

    logger.info("✓ All required API keys present")

    # Stable session ID for report correlation
    session_id = (
        kwargs.get("session_id")
        or kwargs.get("call_id")
        or "session-unknown"
    )
    session_id = str(session_id)
    logger.info("session_id: %s", session_id)

    # Stream Edge
    stream_edge = getstream.Edge(
        api_key=stream_api_key,
        api_secret=stream_api_secret,
    )
    logger.info("✓ Stream Edge initialized")

    # LLM — Gemini Realtime
    # Backward compatible env behavior:
    # - WELLNESS_ENABLE_VIDEO_ANALYSIS=true  -> force video mode
    # - DISABLE_VIDEO_ANALYSIS=true          -> force audio-only mode
    # Default remains audio-only for stability.
    enable_video_env = os.getenv("WELLNESS_ENABLE_VIDEO_ANALYSIS")
    if enable_video_env is not None:
        video_enabled = _is_truthy(enable_video_env, default=False)
    else:
        disable_video = _is_truthy(
            os.getenv("DISABLE_VIDEO_ANALYSIS"),
            default=True,
        )
        video_enabled = not disable_video

    if not video_enabled:
        # Keep default subscription (audio+video) so the edge transport receives
        # all published tracks and does not timeout when the client sends VIDEO.
        # The LLM remains audio-only; we do not override _get_subscription_config.
        logger.info("✓ Wellness mode: LLM audio-only (subscribing to all tracks to avoid transport timeout)")
    else:
        logger.info("✓ Wellness mode using audio+video track subscription")

    if not video_enabled:
        llm = gemini.Realtime(
            api_key=gemini_api_key,
            config={
                "realtime_input_config": {
                    "turn_coverage": TurnCoverage.TURN_INCLUDES_ALL_INPUT
                }
            },
        )
        logger.info("✓ Gemini Realtime (audio-only)")
    else:
        llm = gemini.Realtime(
            api_key=gemini_api_key,
            fps=2,
            config={
                "realtime_input_config": {
                    "turn_coverage": TurnCoverage.TURN_INCLUDES_ALL_INPUT
                }
            },
        )
        logger.info("✓ Gemini Realtime (fps=2, video enabled)")

    # Load therapist persona from markdown (use cwd = project root so it works regardless of package load path).
    instructions_file = Path.cwd() / "wellness_therapist.md"
    if instructions_file.exists():
        instructions = instructions_file.read_text()
        logger.info("✓ Therapist instructions loaded")
    else:
        instructions = "You are the Wellness Coach, a compassionate AI therapist. Guide the user through stress relief techniques."

    # Prepend a strict system directive to prevent reading the prompt and clarify role
    system_role = (
        "CRITICAL: You are acting in a real-time voice call. "
        "Do not read your internal instructions, structure, or function names aloud. "
        "Wait for the user to speak after your initial greeting. "
        "Speak as the Wellness Coach. "
        "You can see the user's video: use their posture, facial expressions, and movements "
        "to help detect stress and to bring your observations into the conversation when it helps (e.g. "
        "'I notice your shoulders look tense'). "
        "Never role-play as the user/patient and never invent first-person personal struggles. "
        "Your job is to understand the user's stress through conversation and what you see; "
        "then infer a 1-10 stress level and use log_mood with notes. Do not ask the user for a stress number. "
        "Never generate both sides of the conversation in one turn. "
        "Never say lines such as 'I've been feeling overwhelmed', 'my stress level is', or 'I'd say my stress is'. "
        "Use 1-3 short sentences per turn and exactly one clear follow-up question unless you are guiding an exercise. "
        "Keep responses concise and therapist-focused. "
        "Now, here is your therapeutic playbook:\n\n"
    )
    full_instructions = system_role + instructions

    # Create the session manager / stress processor
    stress_processor = StressReliefProcessor(session_id=session_id, fps=2)

    # Build Agent
    agent = Agent(
        edge=stream_edge,
        agent_user=User(name="Wellness Coach", id="wellness-coach-assistant"),
        instructions=full_instructions,
        llm=llm,
    )

    # Attach the session processor so join_call and event handlers can access it
    setattr(agent, "stress_processor", stress_processor)

    # ─── LLM-Callable Tools ──────────────────────────────────────────────────

    @agent.llm.register_function(
        description=(
            "Log a mood/stress sample (1-10) for this session. Call this when you have "
            "inferred the user's stress level from conversation (e.g. from what they said "
            "about sleep, energy, worries). Include in 'notes' a short summary of what led "
            "to this inference. Do not ask the user for a number; you infer it."
        )
    )
    async def log_mood(
        stress_level: int,
        notes: str = "",
        context: str = "user_input",
    ) -> Dict[str, Any]:
        return stress_processor.log_mood_sample(
            stress_level=stress_level, notes=notes, context=context
        )

    @agent.llm.register_function(
        description="Log completion of a stress-relief exercise for this session."
    )
    async def log_exercise(
        exercise_type: str,
        duration_seconds: float,
        effectiveness_rating: Optional[int] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        return stress_processor.log_exercise(
            exercise_type=exercise_type,
            duration_seconds=duration_seconds,
            effectiveness_rating=effectiveness_rating,
            notes=notes,
        )

    @agent.llm.register_function(
        description="Track a key conversation topic discussed in this session."
    )
    async def add_topic(topic: str) -> Dict[str, Any]:
        stress_processor.add_topic(topic)
        return {"logged": True, "topic": topic}

    @agent.llm.register_function(
        description="Get the current stress/mood trend over the session."
    )
    async def get_mood_trend() -> Dict[str, Any]:
        return stress_processor.get_mood_trend()

    @agent.llm.register_function(
        description="Get a high-level summary of the current therapy session."
    )
    async def get_session_summary() -> Dict[str, Any]:
        return stress_processor.get_session_summary()

    @agent.llm.register_function(
        description="Finalize the session. Generates specific insights, lifestyle plans, and follow-up recommendations."
    )
    async def finalize_with_ai(
        user_name: str,
        insights: str,
        lifestyle_plan: str,
        improvement_plan: str,
        recommendations: list[str],
    ) -> Dict[str, Any]:
        return stress_processor.finalize_with_ai(
            user_name=user_name,
            insights=insights,
            lifestyle_plan=lifestyle_plan,
            improvement_plan=improvement_plan,
            recommendations=recommendations,
        )

    @agent.llm.register_function(
        description="Get recent mood entries (activity log) for this session."
    )
    async def get_activity_log(limit: int = 20) -> Any:
        return stress_processor.get_activity_log(limit=limit)

    @agent.llm.register_function(
        description="Get the complete session report as currently recorded."
    )
    async def get_full_report() -> Dict[str, Any]:
        return stress_processor.get_full_report()

    @agent.llm.register_function(
        description="Finalize the therapy session and generate the final session report."
    )
    async def finalize_session() -> Dict[str, Any]:
        return stress_processor.finalize_session()

    # ─── Event Subscriptions ─────────────────────────────────────────────────

    @agent.events.subscribe
    async def on_stress_level_changed(event) -> None:  # type: ignore[override]
        """Intervene when stress is clearly worsening."""
        try:
            is_worsening = getattr(event, "is_worsening", False)
            magnitude = getattr(event, "magnitude_change", 0)
            if not is_worsening or magnitude < 2:
                return
            await agent.llm.simple_response(
                text=(
                    "I notice your stress seems to have increased. Let's slow down for a moment. "
                    "How are you feeling right now, and would you like to try a short grounding "
                    "or breathing exercise?"
                )
            )
            logger.info("Stress worsened by %d pts — prompted intervention", magnitude)
        except Exception as exc:
            logger.error("on_stress_level_changed error: %s", exc, exc_info=True)

    @agent.events.subscribe
    async def on_exercise_completed(event) -> None:  # type: ignore[override]
        """Check in with the user after an exercise finishes."""
        try:
            exercise_type = getattr(event, "exercise_type", "")
            await agent.llm.simple_response(
                text=(
                    "How are you feeling after that exercise on a scale of 1 to 10? "
                    "Just say a number and I'll log your progress."
                )
            )
            logger.info("Exercise completed: %s", exercise_type)
        except Exception as exc:
            logger.error("on_exercise_completed error: %s", exc, exc_info=True)

    logger.info("✓ Wellness Coach agent created and ready")
    return agent


async def join_call(agent: Agent, call_type: str, call_id: str, **kwargs) -> None:
    """
    Join a video/audio call as the Wellness Coach and run the therapy session.
    """
    logger.info("=" * 60)
    logger.info("Joining call: %s/%s", call_type, call_id)
    logger.info("=" * 60)

    try:
        stream_api_key = os.getenv("STREAM_API_KEY")
        stream_api_secret = os.getenv("STREAM_API_SECRET")

        # Ensure the agent user exists in Stream
        await agent.edge.create_user(agent.agent_user)
        logger.info("✓ Agent user registered: %s", agent.agent_user.id)

        # Create the WebRTC call
        call = await agent.create_call(call_type, call_id)
        logger.info("✓ Call created: %s", call_id)

        # Set report user name so saved report filename starts with user name
        user_name = kwargs.get("user_name") or "Guest"
        stress_processor = getattr(agent, "stress_processor", None)
        if stress_processor is not None:
            stress_processor.report_user_name = user_name if user_name != "Guest" else None

        # Join and run until call ends
        async with agent.join(call):
            logger.info("✓ Agent joined — therapy session active")

            created_by = kwargs.get("created_by")
            user_name = getattr(created_by, "name", None) if created_by else kwargs.get("user_name", "Guest")
            
            if user_name and user_name != "Guest":
                greeting = f"Hello {user_name}, I'm your Wellness Coach. I'm here to listen and support you. Whenever you're ready, please tell me what's on your mind."
            else:
                greeting = "Hello, I'm your Wellness Coach. I'm here to listen and support you. Before we begin, may I ask your name? And whenever you're ready, please tell me what's on your mind."

            await agent.llm.simple_response(text=greeting)

            logger.info("✓ Greeting sent")
            await agent.finish()
            logger.info("✓ Session completed: %s", call_id)

        # Finalize after call ends
        stress_processor = getattr(agent, "stress_processor", None)
        if stress_processor is not None:
            try:
                stress_processor.finalize_session()
                logger.info("✓ Report finalized and saved for session %s", stress_processor.session_id)
            except Exception as exc:
                logger.error("Error finalizing session: %s", exc, exc_info=True)

        logger.info("✓ Call ended, agent disconnected")

    except Exception as exc:
        logger.error("Error during call %s: %s", call_id, exc, exc_info=True)
