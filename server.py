"""Server wiring for AccessSphere."""

# Route handlers are registered via @app.post/@app.get and invoked by FastAPI.
# pyright: reportUnusedFunction=false

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any, Awaitable, Callable

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from getstream import AsyncStream
from vision_agents.core import Runner, User
from vision_agents.core.agents import AgentLauncher
from vision_agents.core.runner.http.api import lifespan, router
from vision_agents.core.runner.http.dependencies import (
    can_close_session,
    can_start_session,
    can_view_metrics,
    can_view_session,
    get_current_user as default_get_current_user,
)
from vision_agents.core.runner.http.options import ServeOptions

try:
    from .landing_page import render_landing_page, render_report_view_page
    from .mode import MODE_DISPLAY_NAMES, Mode, mode_from_call_id
    from .schemas import AgentSessionRequest, TokenRequest
except ImportError:
    from landing_page import render_landing_page, render_report_view_page
    from mode import MODE_DISPLAY_NAMES, Mode, mode_from_call_id
    from schemas import AgentSessionRequest, TokenRequest

try:
    from .navigation_assistant_agent import create_guide_agent, join_guide_call
except ImportError:
    from navigation_assistant_agent import create_guide_agent, join_guide_call

try:
    from .wellness_agent import (
        create_agent as create_wellness_agent,
        join_call as join_wellness_call,
    )
except ImportError:
    from wellness_agent import (
        create_agent as create_wellness_agent,
        join_call as join_wellness_call,
    )


logger = logging.getLogger(__name__)


CreateAgentFn = Callable[..., Awaitable[Any]]
JoinAgentFn = Callable[..., Awaitable[None]]


def _reports_dir() -> Path:
    path = Path.cwd() / "reports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _sanitize_session_id(session_id: str) -> str:
    if not session_id or Path(session_id).name != session_id:
        raise HTTPException(status_code=400, detail="Invalid session id")
    return session_id


def _infer_assistant_type(session_id: str, payload: dict[str, Any]) -> str:
    assistant_type = payload.get("assistant_type")
    if assistant_type:
        return str(assistant_type)
    prefix = session_id.split("-", 1)[0]
    if prefix == "guide":
        return "Navigation Assistant"
    if prefix == "calm":
        return "Wellness Coach"
    return "Unknown"


VIDEO_USERS_URL = "https://video.stream-io-api.com/api/v2/users"


async def _upsert_video_user(
    api_key: str,
    token: str,
    user_id: str,
    name: str,
) -> None:
    """Upsert user name on GetStream Video API so the demo/call shows the correct display name."""
    payload = {
        "users": {
            user_id: {
                "id": user_id,
                "name": name,
            }
        }
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(
            f"{VIDEO_USERS_URL}?api_key={api_key}",
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "stream-auth-type": "jwt",
                "Content-Type": "application/json",
            },
        )
        if r.status_code >= 400:
            raise RuntimeError(
                f"Video API upsert users: {r.status_code} body={r.text!r}"
            )


def get_current_user_override(request: Request) -> User:
    user_id = request.headers.get("X-User-Id") or "frontend-user"
    user_name = request.headers.get("X-User-Name") or "Frontend User"
    return User(id=user_id, name=user_name)


def _agent_factory_for_mode(mode: Mode) -> tuple[CreateAgentFn, JoinAgentFn]:
    if mode == "guide":
        return create_guide_agent, join_guide_call
    return create_wellness_agent, join_wellness_call


async def _start_mode_session(
    mode: Mode,
    request: AgentSessionRequest,
    http_request: Request,
) -> dict[str, Any]:
    logger.info("Starting %s session: %s", MODE_DISPLAY_NAMES[mode], request.call_id)

    user_name = http_request.headers.get("X-User-Name") or "User"
    create_agent, join_call = _agent_factory_for_mode(mode)
    agent = await create_agent(session_id=request.call_id)

    asyncio.create_task(
        join_call(agent, request.call_type, request.call_id, user_name=user_name)
    )

    payload: dict[str, Any] = {
        "status": "started",
        "agent": MODE_DISPLAY_NAMES[mode],
        "call_id": request.call_id,
        "mode": mode,
    }
    if mode == "guide":
        payload["processor_ready"] = bool(getattr(agent, "processor_ready", False))
    return payload


def create_fastapi_app(launcher: AgentLauncher, options: ServeOptions) -> FastAPI:
    app = FastAPI(lifespan=lifespan, title="AccessSphere")
    app.state.launcher = launcher
    app.state.options = options

    app.dependency_overrides[can_start_session] = options.can_start_session
    app.dependency_overrides[can_close_session] = options.can_close_session
    app.dependency_overrides[can_view_session] = options.can_view_session
    app.dependency_overrides[can_view_metrics] = options.can_view_metrics
    app.dependency_overrides[default_get_current_user] = options.get_current_user

    app.include_router(router)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(options.cors_allow_origins),
        allow_credentials=options.cors_allow_credentials,
        allow_methods=list(options.cors_allow_methods),
        allow_headers=list(options.cors_allow_headers),
    )

    stream_api_key = os.getenv("STREAM_API_KEY")
    stream_api_secret = os.getenv("STREAM_API_SECRET")
    stream_client = AsyncStream(api_key=stream_api_key, api_secret=stream_api_secret)

    @app.post("/token")
    async def create_token(request: TokenRequest) -> dict[str, str]:
        if not stream_api_key or not stream_api_secret:
            raise HTTPException(status_code=500, detail="Stream API keys not set")
        display_name = (request.name or "User").strip() or "User"
        token = stream_client.create_token(request.user_id)
        try:
            await _upsert_video_user(
                api_key=stream_api_key,
                token=token,
                user_id=request.user_id,
                name=display_name,
            )
        except Exception as e:
            logger.warning(
                "Could not upsert Video user name (call may show default): %s", e
            )
            if os.getenv("STREAM_DEBUG_VIDEO_UPSERT", "").strip().lower() in (
                "1",
                "true",
                "yes",
            ):
                logger.exception("Video upsert full traceback")
        return {
            "api_key": stream_api_key,
            "token": token,
            "user_id": request.user_id,
            "name": display_name,
        }

    @app.post("/navigation_assistant")
    async def start_navigation_assistant(request: AgentSessionRequest, http_request: Request):
        try:
            return await _start_mode_session("guide", request, http_request)
        except Exception as exc:
            logger.error("Error starting Navigation Assistant: %s", exc, exc_info=True)
            raise HTTPException(status_code=500, detail=str(exc))

    @app.post("/wellness_coach")
    async def start_wellness_coach(request: AgentSessionRequest, http_request: Request):
        try:
            return await _start_mode_session("calm", request, http_request)
        except Exception as exc:
            logger.error("Error starting Wellness Coach: %s", exc, exc_info=True)
            raise HTTPException(status_code=500, detail=str(exc))

    @app.get("/", response_class=HTMLResponse)
    async def landing_page():
        api_key = os.getenv("STREAM_API_KEY", "")
        return render_landing_page(api_key=api_key, app_title="AccessSphere")

    @app.get("/report-view", response_class=HTMLResponse)
    async def report_view_page(session_id: str = "") -> HTMLResponse:
        if not session_id or not session_id.strip():
            raise HTTPException(status_code=400, detail="Missing session_id")
        safe_id = _sanitize_session_id(session_id.strip())
        report_path = _reports_dir() / f"{safe_id}.json"
        if not report_path.exists():
            raise HTTPException(status_code=404, detail="Report not found")
        return HTMLResponse(
            content=render_report_view_page(session_id=safe_id, app_title="AccessSphere")
        )

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> Response:
        return Response(status_code=204)

    @app.get("/reports")
    async def list_reports() -> JSONResponse:
        reports: list[dict[str, Any]] = []
        for json_path in sorted(
            _reports_dir().glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        ):
            try:
                payload = json.loads(json_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            session_id = str(payload.get("session_id") or json_path.stem)
            reports.append(
                {
                    "session_id": session_id,
                    "assistant_type": _infer_assistant_type(session_id, payload),
                    "purpose": payload.get("purpose"),
                    "updated_at": json_path.stat().st_mtime,
                    "has_markdown": (_reports_dir() / f"{session_id}.md").exists(),
                }
            )
        return JSONResponse(content={"reports": reports})

    @app.get("/reports/{session_id}.json")
    async def get_report_json(session_id: str) -> JSONResponse:
        safe_session_id = _sanitize_session_id(session_id)
        report_path = _reports_dir() / f"{safe_session_id}.json"
        if not report_path.exists():
            raise HTTPException(status_code=404, detail="Report not found")
        try:
            payload = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to read report: {exc}")
        return JSONResponse(content=payload)

    @app.get("/reports/{session_id}.md")
    async def get_report_markdown(session_id: str) -> PlainTextResponse:
        safe_session_id = _sanitize_session_id(session_id)
        report_path = _reports_dir() / f"{safe_session_id}.md"
        if report_path.exists():
            return PlainTextResponse(report_path.read_text(encoding="utf-8"))

        json_path = _reports_dir() / f"{safe_session_id}.json"
        if not json_path.exists():
            raise HTTPException(status_code=404, detail="Report not found")
        return PlainTextResponse(json_path.read_text(encoding="utf-8"))

    return app


def create_launcher(default_mode: Mode = "guide") -> AgentLauncher:
    async def create_agent(**kwargs):
        call_id = kwargs.get("call_id", "") or kwargs.get("session_id", "") or ""
        if not kwargs.get("session_id"):
            kwargs["session_id"] = "warmup-session"

        mode = mode_from_call_id(call_id, default=default_mode)
        logger.info(
            "Creating agent in mode: %s (call_id: %s, session_id: %s)",
            mode,
            call_id,
            kwargs.get("session_id", "none"),
        )

        create_agent_fn, _ = _agent_factory_for_mode(mode)
        return await create_agent_fn(**kwargs)

    async def join_call(agent, call_type, call_id, **kwargs):
        logger.info(
            "Launcher join_call invoked for %s/%s (custom endpoints handle joins)",
            call_type,
            call_id,
        )

    return AgentLauncher(
        create_agent=create_agent,
        join_call=join_call,
        agent_idle_timeout=0,
    )


def create_runner(default_mode: Mode = "guide") -> Runner:
    launcher = create_launcher(default_mode=default_mode)
    options = ServeOptions(get_current_user=get_current_user_override)
    app = create_fastapi_app(launcher, options)
    options.fast_api = app
    return Runner(launcher, serve_options=options)
