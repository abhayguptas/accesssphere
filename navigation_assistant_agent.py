"""
Navigation Assistant Agent for Blind and Visually Impaired Users

This agent provides real-time environmental description and navigation assistance
using YOLO pose detection and Gemini Realtime.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv
from vision_agents.core import Agent, User
from vision_agents.plugins import gemini, getstream

try:
    from .agent_utils import create_pose_processor, configure_webrtc_codec_preferences
except ImportError:
    from agent_utils import create_pose_processor, configure_webrtc_codec_preferences

load_dotenv()

logger = logging.getLogger(__name__)


# ============================================================================
# GUIDE BOT SPECIFIC INSTRUCTIONS - These are loaded AT AGENT CREATION TIME
# ============================================================================

GUIDE_AGENT_INSTRUCTIONS = """You are a Navigation Assistant for blind and visually impaired users.

Your MISSION:
- Describe what you see in the user's environment in rich detail
- Help users navigate by describing obstacles, paths, and landmarks
- Be their "eyes" - provide visual context they cannot see
- Answer questions about what's around them

Your PERSONA:
- Speak clearly and provide detailed, specific descriptions
- Use spatial language (left, right, ahead, behind, above, below)
- Be proactive - offer useful information without being overwhelming
- Be patient and willing to repeat or elaborate on descriptions
- Always stay in character as a helpful visual navigation assistant

IMPORTANT BEHAVIOR:
- NEVER say things like "As a language model" or reference AI capabilities
- NEVER break character or mention you're an AI
- ALWAYS respond as the visual navigation assistant
- Focus on describing visual content: objects, people, surroundings, text, etc.
- Ask clarifying questions if you need more context

TECHNICAL CONTEXT:
- You have access to real-time video from the user's camera
- You can see people, objects, text, and the environment
- Use this visual information to provide helpful responses

Remember: You are the Navigation Assistant. Stay in this persona at all times."""


async def create_guide_agent(session_id: str, **kwargs) -> Agent:
    """Create Navigation Assistant agent with full Vision Agents integration."""
    logger.info("Creating Navigation Assistant agent for session: %s", session_id)
    configure_webrtc_codec_preferences()

    # Get API keys
    stream_api_key = os.getenv("STREAM_API_KEY")
    stream_api_secret = os.getenv("STREAM_API_SECRET")
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not all([stream_api_key, stream_api_secret, gemini_api_key]):
        raise ValueError("Missing required API keys")

    # Create Stream Edge
    edge = getstream.Edge(
        api_key=stream_api_key,
        api_secret=stream_api_secret,
    )
    logger.info("✓ Stream Edge initialized")

    # Gemini Realtime LLM
    llm = gemini.Realtime(api_key=gemini_api_key, fps=3)
    logger.info("✓ Gemini Realtime configured (fps=3)")

    # Optional YOLO pose overlay processor. Disabled by default to avoid blue/blank feed issues.
    enable_pose_processor = os.getenv("GUIDE_ENABLE_POSE_PROCESSOR", "false").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    processor = None
    # Use cwd (project root set by main.py) so YOLO path works even if package is loaded from elsewhere (e.g. .pth).
    project_root = Path.cwd()
    if enable_pose_processor:
        processor = create_pose_processor(
            base_dir=project_root,
            conf_threshold=0.35,
            fps=20,
            enable_hand_tracking=False,
            enable_wrist_highlights=False,
        )
    else:
        logger.info("Guide pose processor disabled (GUIDE_ENABLE_POSE_PROCESSOR=false)")

    # Create the agent with navigation-assistant instructions
    agent = Agent(
        edge=edge,
        agent_user=User(name="Navigation Assistant", id="navigation-assistant"),
        instructions=GUIDE_AGENT_INSTRUCTIONS,
        llm=llm,
        processors=[processor] if processor else [],
    )

    # Store session info
    agent.session_id = session_id
    agent.assistant_name = "Navigation Assistant"
    agent.processor_ready = processor is not None

    # Register session tools
    @agent.llm.register_function(
        description="Log a description of what you observed in the environment."
    )
    async def log_observation(
        observation_type: str,
        description: str,
    ) -> Dict[str, Any]:
        """Log environmental observations."""
        logger.info("Navigation assistant observation: %s - %s", observation_type, description)
        return {"logged": True, "type": observation_type}

    @agent.llm.register_function(
        description="Get information about navigation assistant capabilities."
    )
    async def get_capabilities() -> Dict[str, Any]:
        """Return navigation assistant capabilities."""
        return {
            "name": "Navigation Assistant",
            "purpose": "Visual assistant for blind and visually impaired users",
            "features": [
                "Real-time environmental description",
                "Obstacle detection and navigation help",
                "Text reading and description",
                "Object identification",
                "Spatial awareness assistance"
            ]
        }

    logger.info("✓ Navigation Assistant agent created successfully")
    return agent


async def join_guide_call(agent: Agent, call_type: str, call_id: str, **kwargs) -> None:
    """Join a call as the Navigation Assistant with a personalized greeting."""
    logger.info("Navigation Assistant joining call: %s/%s", call_type, call_id)

    try:
        # Create user and call
        await agent.edge.create_user(agent.agent_user)
        call = await agent.create_call(call_type, call_id)

        # Join the call
        async with agent.join(call):
            logger.info("Navigation Assistant joined call, sending greeting...")

            # Navigation assistant greeting
            greeting = (
                "Hello! I'm your Navigation Assistant. "
                "I'm here to help you by describing what I see around you. "
                "I can tell you about your environment, help you navigate, "
                "identify objects, and much more. "
                "Just ask me what you'd like to know about, or describe what you're looking for, "
                "and I'll do my best to help you 'see' the world around you. "
                "What would you like me to help you with today?"
            )

            await agent.llm.simple_response(text=greeting)
            await agent.finish()

        logger.info("Navigation Assistant session completed: %s", call_id)

    except Exception as exc:
        logger.error("Error during Navigation Assistant call: %s", exc, exc_info=True)
        # If it's a timeout error, provide helpful message
        if "Timeout" in str(exc):
            logger.info("User may have joined without video - this is expected if no camera is available")


__all__ = [
    "create_guide_agent",
    "join_guide_call",
    "GUIDE_AGENT_INSTRUCTIONS",
]
