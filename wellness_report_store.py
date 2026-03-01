import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


# Reports in project root (cwd) so they stay in the folder you run from.
REPORTS_DIR = Path.cwd() / "reports"


def _sanitize_user_name_for_filename(name: str, max_length: int = 40) -> str:
    """Produce a safe filename segment from a user-entered name."""
    if not name or not str(name).strip():
        return ""
    s = re.sub(r"[^\w\s\-]", "", str(name).strip())
    s = re.sub(r"\s+", "_", s)
    return s[:max_length] if s else ""


def _ensure_reports_dir() -> Path:
    """Ensure the reports directory exists and return it."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return REPORTS_DIR


def save_report_dict(
    session_id: str,
    report: Dict[str, Any],
    user_name: Optional[str] = None,
) -> Dict[str, str]:
    """Persist a single session report as JSON and Markdown on disk.

    If user_name is provided, the file basename is {user_name}_{session_id}
    so reports are listed with the user's name first.
    """
    directory = _ensure_reports_dir()

    if user_name:
        safe_name = _sanitize_user_name_for_filename(user_name)
        basename = f"{safe_name}_{session_id}" if safe_name else session_id
        report = dict(report)
        report["session_id"] = basename
        report["call_id"] = session_id
    else:
        basename = session_id

    json_path = directory / f"{basename}.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Lightweight markdown summary for quick viewing in a browser.
    md_path = directory / f"{basename}.md"
    title = f"# Wellness Coach Session Report ({basename})\n\n"

    initial = report.get("initial_stress")
    final = report.get("final_stress")
    reduction = report.get("stress_reduction")
    duration = report.get("duration_seconds")
    topics: List[str] = report.get("key_topics", []) or []
    exercises = report.get("exercises", []) or []

    lines: List[str] = [title]
    lines.append("## Overview\n")
    if initial is not None and final is not None:
        lines.append(f"- Initial stress: **{initial}**")
        lines.append(f"- Final stress: **{final}**")
    if reduction is not None:
        if reduction > 0:
            change_str = f"−{reduction}"
        elif reduction < 0:
            change_str = f"+{abs(reduction)}"
        else:
            change_str = "0"
        lines.append(f"- Stress change: **{change_str}** (negative = stress decreased)")
    if duration is not None:
        minutes = int(duration // 60)
        lines.append(f"- Session duration: **{minutes} min**")

    if topics:
        lines.append("\n## Key Topics\n")
        for topic in topics:
            lines.append(f"- {topic}")

    if exercises:
        lines.append("\n## Exercises Completed\n")
        for ex in exercises:
            ex_type = ex.get("exercise_type", "").replace("_", " ").title()
            eff = ex.get("effectiveness_rating")
            if eff is not None:
                lines.append(f"- {ex_type} (effectiveness: {eff}/5)")
            else:
                lines.append(f"- {ex_type}")

    insights = report.get("insights")
    if insights:
        lines.append("\n## Insights\n")
        lines.append(insights.strip() + "\n")

    recommendations = report.get("recommendations") or []
    if recommendations:
        lines.append("## Recommendations\n")
        for rec in recommendations:
            lines.append(f"- {rec}")

    md_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "json_path": str(json_path),
        "markdown_path": str(md_path),
    }


def list_reports_metadata() -> List[Dict[str, Any]]:
    """Return lightweight metadata for all stored reports."""
    directory = _ensure_reports_dir()
    results: List[Dict[str, Any]] = []

    for json_path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except Exception:
            continue

        session_id = data.get("session_id") or json_path.stem
        results.append(
            {
                "session_id": session_id,
                "start_time": data.get("start_time"),
                "end_time": data.get("end_time"),
                "duration_seconds": data.get("duration_seconds"),
                "initial_stress": data.get("initial_stress"),
                "final_stress": data.get("final_stress"),
                "stress_reduction": data.get("stress_reduction"),
            }
        )

    return results


def load_report(session_id: str) -> Dict[str, Any]:
    """Load a full JSON report by session id."""
    directory = _ensure_reports_dir()
    json_path = directory / f"{session_id}.json"
    if not json_path.exists():
        raise FileNotFoundError(f"Report not found for session_id={session_id}")
    return json.loads(json_path.read_text(encoding="utf-8"))


def load_report_markdown(session_id: str) -> str:
    """Load a markdown summary for a session, or derive a minimal fallback."""
    directory = _ensure_reports_dir()
    md_path = directory / f"{session_id}.md"
    if md_path.exists():
        return md_path.read_text(encoding="utf-8")

    # Fallback: generate a minimal markdown representation from JSON.
    data = load_report(session_id)
    title = f"# Wellness Coach Session Report ({session_id})\n\n"
    return title + json.dumps(data, indent=2)
