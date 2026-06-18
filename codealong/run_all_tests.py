from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
CHAPTERS = ROOT / "chapters"
DEFAULT_ENV_PYTHON = Path(r"C:\ProgramData\anaconda3\envs\knowforge-rag\python.exe")


def resolve_python(explicit_python: str | None) -> Path:
    """Choose the Python executable used for chapter tests."""
    if explicit_python:
        return Path(explicit_python)
    env_python = os.environ.get("KNOWFORGE_PYTHON")
    if env_python:
        return Path(env_python)
    if DEFAULT_ENV_PYTHON.exists():
        return DEFAULT_ENV_PYTHON
    return Path(sys.executable)


def chapter_no(chapter: Path) -> str:
    """Extract chapter number from directory name, e.g. ch08_xxx -> 08."""
    match = chapter.name[:4]
    return match[2:] if match.startswith("ch") else chapter.name


def select_chapters(chapter_values: list[str], from_chapter: str | None) -> list[Path]:
    """Return chapters selected by --chapter and --from."""
    chapters = [path for path in sorted(CHAPTERS.iterdir()) if path.is_dir()]
    if from_chapter:
        start = from_chapter.zfill(2)
        chapters = [chapter for chapter in chapters if chapter_no(chapter) >= start]
    if not chapter_values:
        return chapters
    wanted = {value.zfill(2) for value in chapter_values}
    selected = [chapter for chapter in chapters if chapter_no(chapter) in wanted or chapter.name in chapter_values]
    missing = sorted(wanted - {chapter_no(chapter) for chapter in selected})
    if missing:
        raise SystemExit(f"Unknown chapter(s): {', '.join(missing)}")
    return selected


def run_step(name: str, command: list[str], *, cwd: Path, timeout: int) -> tuple[int, float]:
    """Run one subprocess and return (exit_code, elapsed_seconds)."""
    print(f"\n=== {name} ===", flush=True)
    print(" ".join(command), flush=True)
    started = time.perf_counter()
    try:
        result = subprocess.run(command, cwd=cwd, timeout=timeout)
        code = result.returncode
    except subprocess.TimeoutExpired:
        code = 124
        print(f"{name} timed out after {timeout}s", flush=True)
    elapsed = time.perf_counter() - started
    print(f"--- {name}: exit={code}, elapsed={elapsed:.1f}s ---", flush=True)
    return code, elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description="Run codealong alignment and chapter tests.")
    parser.add_argument("--chapter", action="append", default=[], help="Run one chapter by number or directory name. Can be repeated.")
    parser.add_argument("--from", dest="from_chapter", default=None, help="Run chapters starting from this chapter number.")
    parser.add_argument("--python", dest="python_executable", default=None, help="Python executable used for tests. Defaults to KNOWFORGE_PYTHON or knowforge-rag env.")
    parser.add_argument("--timeout", type=int, default=180, help="Per-step timeout in seconds. Defaults to 180.")
    parser.add_argument("--skip-alignment", action="store_true", help="Skip codealong/check_alignment.py.")
    args = parser.parse_args()

    python_executable = resolve_python(args.python_executable)
    if not python_executable.exists():
        raise SystemExit(f"Python executable does not exist: {python_executable}")

    print(f"Python: {python_executable}", flush=True)
    print(f"Timeout: {args.timeout}s per step", flush=True)

    failed: list[tuple[str, int, float]] = []
    if not args.skip_alignment:
        code, elapsed = run_step(
            "alignment",
            [str(python_executable), str(ROOT / "check_alignment.py")],
            cwd=ROOT,
            timeout=args.timeout,
        )
        if code != 0:
            failed.append(("alignment", code, elapsed))

    for chapter in select_chapters(args.chapter, args.from_chapter):
        tests_dir = chapter / "tests"
        if not tests_dir.exists():
            continue
        code, elapsed = run_step(
            chapter.name,
            [str(python_executable), "-m", "unittest", "discover", "-s", str(tests_dir)],
            cwd=ROOT,
            timeout=args.timeout,
        )
        if code != 0:
            failed.append((chapter.name, code, elapsed))

    if failed:
        print("\nFailed steps:", flush=True)
        for name, code, elapsed in failed:
            print(f"- {name}: exit={code}, elapsed={elapsed:.1f}s", flush=True)
        return 1

    print("\nAll codealong chapter tests passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
