"""Lightweight report persistence for AccessSphere sessions."""

import json
from pathlib import Path
from typing import Any, Dict


BASE_DIR = Path(__file__).parent
REPORTS_DIR = BASE_DIR / "reports"


def _ensure_reports_dir() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return REPORTS_DIR


def save_report_dict(session_id: str, report: Dict[str, Any]) -> Dict[str, str]:
    directory = _ensure_reports_dir()
    json_path = directory / f"{session_id}.json"
    md_path = directory / f"{session_id}.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        f"# AccessSphere Session Report ({session_id})",
        "",
        f"- Assistant: **{report.get('assistant_type', report.get('bot_type', 'Unknown'))}**",
        f"- Purpose: {report.get('purpose', 'N/A')}",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")

    return {"json_path": str(json_path), "markdown_path": str(md_path)}
