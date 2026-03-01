"""Shared utilities for vision access agent construction."""

import logging
import os
from pathlib import Path
from typing import Optional, Tuple, TYPE_CHECKING

from vision_agents.plugins import deepgram, elevenlabs

if TYPE_CHECKING:
    from vision_agents.plugins.ultralytics import YOLOPoseProcessor


logger = logging.getLogger(__name__)


def configure_webrtc_codec_preferences() -> None:
    """Prefer non-VP8 codecs for subscriber offers to avoid VP8 decode instability."""
    disable_vp8 = os.getenv("DISABLE_VP8_CODEC", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if not disable_vp8:
        return

    try:
        from getstream.video.rtc import connection_utils as rtc_connection_utils
        from getstream.video.rtc import pc as rtc_pc

        def non_vp8_codecs():
            all_codecs = rtc_pc.RTCRtpSender.getCapabilities("video").codecs
            filtered = [c for c in all_codecs if c.name.lower() != "vp8"]
            return filtered or all_codecs

        rtc_pc.subscribe_codec_preferences = non_vp8_codecs
        rtc_connection_utils.subscribe_codec_preferences = non_vp8_codecs
        logger.info("Configured WebRTC subscriber codec preference: non-VP8")
    except Exception as exc:
        logger.warning("Failed to configure WebRTC codec preferences: %s", exc)


def create_stt_and_tts(
    deepgram_api_key: str | None,
    elevenlabs_api_key: str | None,
) -> Tuple[object | None, object | None]:
    stt = deepgram.STT(api_key=deepgram_api_key) if deepgram_api_key else None
    tts = elevenlabs.TTS() if elevenlabs_api_key else None
    return stt, tts


def resolve_pose_model_path(base_dir: Path) -> Path:
    weighted_path = base_dir / "weights" / "yolo11n-pose.pt"
    if weighted_path.exists():
        return weighted_path
    fallback_path = base_dir / "yolo11n-pose.pt"
    return fallback_path


def create_pose_processor(
    base_dir: Path,
    conf_threshold: float,
    fps: int = 30,
    enable_hand_tracking: bool = True,
    enable_wrist_highlights: bool = True,
) -> Optional["YOLOPoseProcessor"]:
    model_path = resolve_pose_model_path(base_dir)
    try:
        from vision_agents.plugins.ultralytics import YOLOPoseProcessor

        processor = YOLOPoseProcessor(
            model_path=str(model_path),
            device="cpu",
            conf_threshold=conf_threshold,
            fps=fps,
            enable_hand_tracking=enable_hand_tracking,
            enable_wrist_highlights=enable_wrist_highlights,
        )
        logger.info("YOLO Pose Processor initialized: %s", model_path)
        return processor
    except Exception as exc:
        logger.warning("YOLO processor failed to load (%s): %s", model_path, exc)
        return None
