"""Единая проверка комплекта для компьютера и GitHub Actions."""

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("results")
OUT.mkdir(exist_ok=True)
LOG = OUT / "checks.txt"
LOG.write_text("", encoding="utf-8")


def log(s: str) -> None:
    with LOG.open("a", encoding="utf-8") as file:
        print(s, file=file)
    print(s, flush=True)


def run(*args: str) -> None:
    log("$ python -m " + " ".join(args))
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        check=False,
    )
    log(done.stdout.rstrip())
    done.check_returncode()


def gate(label: str, report: dict[str, int], threshold: int) -> None:
    n, total = report["covered_lines"], report["num_statements"]
    if not total or 100 * n < threshold * total:
        raise SystemExit(f"{label}: порог покрытия {threshold}% не выполнен")
    log(f"{label}: {n}/{total} = {100 * n / total:.2f}% строк, порог {threshold}%")


def check() -> None:
    log(
        f"{datetime.now(timezone.utc).isoformat()} | {platform.system()} {platform.machine()} | Python {platform.python_version()}"
    )
    code = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, check=False, text=True)
    log("HEAD: " + (code.stdout.strip() or "archive"))
    files = [
        *Path("model").glob("*.py"),
        *Path("tests").glob("*.py"),
        Path("api/openapi.json"),
        Path("requirements-dev.txt"),
        Path("pyproject.toml"),
        Path("checks.py"),
    ]
    for item in sorted(files):
        log(
            hashlib.sha256(item.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            + " "
            + item.as_posix()
        )
    run("ruff", "format", "--check", "model", "tests", "checks.py")
    run("ruff", "check", "model", "tests", "checks.py")
    run("mypy", "model", "checks.py")
    run("coverage", "run", "-m", "unittest", "discover", "-s", "tests", "-v")
    run("coverage", "report")
    run("coverage", "xml", "-o", "results/coverage.xml")
    run("coverage", "json", "-o", "results/coverage.json")
    data = json.loads((OUT / "coverage.json").read_text(encoding="utf-8"))
    gate("model", data["totals"], 70)
    gate(
        "rules",
        next(f["summary"] for name, f in data["files"].items() if Path(name).name == "rules.py"),
        80,
    )
    run("model.demo")


if __name__ == "__main__":
    check()
