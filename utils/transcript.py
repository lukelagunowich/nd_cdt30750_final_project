"""Saves run results to JSON transcript files in a configurable output directory."""

import json
from datetime import datetime
from pathlib import Path


def save(
    run_result: dict,
    transcripts_dir: Path = Path("transcripts"),
) -> Path:
    """
    Persist a run result to a timestamped JSON file under a case-study subfolder.

    run_result must contain:
      mode, model, case_study, case_study_name, elapsed, transcript, final_output

    Returns the path of the written file.
    """
    case_dir = transcripts_dir / run_result["case_study_name"]
    case_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now()
    run_id = now.strftime("%Y%m%d_%H%M%S")
    filename = f"{run_id}_{run_result['mode']}.json"
    path = case_dir / filename

    payload = {
        "run_id": run_id,
        "timestamp": now.isoformat(),
        "mode": run_result["mode"],
        "mode_label": run_result["label"],
        "model": run_result["model"],
        "elapsed_seconds": round(run_result["elapsed"], 2),
        "word_count": run_result["word_count"],
        "personas": run_result.get("agents", ""),
        "case_study_name": run_result["case_study_name"],
        "case_study": run_result["case_study"],
        "transcript": run_result["transcript"],
        "final_output": run_result["final_output"],
    }

    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return path


def load(path: Path) -> dict:
    """Load a previously saved transcript JSON."""
    return json.loads(path.read_text())


def list_transcripts(transcripts_dir: Path = Path("transcripts")) -> list[Path]:
    """Return all transcript files (across case-study subdirs) sorted newest-first."""
    if not transcripts_dir.exists():
        return []
    return sorted(transcripts_dir.rglob("*.json"), reverse=True)
