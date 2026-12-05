import os
import subprocess
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parents[1] / "main.py"


def run_game(
    tmp_path: Path, level: str, user_input: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GAME)],
        input=user_input,
        encoding="utf-8",
        capture_output=True,
        cwd=tmp_path,
        env={**os.environ, "LOG_LEVEL": level, "PYTHONIOENCODING": "utf-8"},
        timeout=5,
        check=False,
    )


def test_game_logs_all_levels(tmp_path: Path) -> None:
    result = run_game(tmp_path, "debug", "\nword\n0\n")
    assert result.returncode == 1
    output = (tmp_path / "fitness-game.log").read_text(encoding="utf-8")
    for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        assert level in output
        assert level in result.stderr


def test_game_filters_low_levels_and_finishes(tmp_path: Path) -> None:
    result = run_game(tmp_path, "WARNING", "\n0\n12\n\n12\n\n12\n")
    assert result.returncode == 0
    assert "Итог:" in result.stdout
    assert "WARNING" in result.stderr
    assert "INFO" not in result.stderr
    assert "DEBUG" not in result.stderr
