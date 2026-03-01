#!/usr/bin/env python3
"""AccessSphere unified entrypoint."""

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent

# Make both local folder imports and project-root imports available.
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(CURRENT_DIR))
os.chdir(CURRENT_DIR)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

# Reduce H.264 decode spam when Wellness Coach receives video (GetStream client
# sends both; decoder can log "non-existing PPS" / "no frame" repeatedly).
for _logger_name in ("libav.h264", "aiortc.codecs.h264"):
    logging.getLogger(_logger_name).setLevel(logging.ERROR)

load_dotenv()

try:
    import certifi

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

try:
    from mode import normalize_mode
    from server import create_runner
except ImportError as exc:
    logger.error("FATAL: Failed to load server modules: %s", exc)
    sys.exit(1)


def main() -> None:
    logger.info("=" * 60)
    logger.info("AccessSphere - Unified Accessibility Platform")
    logger.info("=" * 60)

    default_mode = normalize_mode(os.getenv("DEFAULT_MODE", "guide"), default="guide")
    logger.info("Default mode: %s", default_mode)

    runner = create_runner(default_mode=default_mode)
    logger.info("Runner configured, starting on port 8000")
    runner.cli()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")
        sys.exit(0)
    except Exception as exc:
        logger.error("Fatal error: %s", exc, exc_info=True)
        sys.exit(1)
