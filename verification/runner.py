from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from runtime.state import write_state
from verification.git_checks import run_git_diff_check
from verification.candidate import capture_manifest, manifest_digest, assert_report_current, CandidateIntegrityError
from verification.model import VerificationReport, VerificationStep
from verification.node import discover_node_steps
from verification.python_project import discover_python_steps, discover_python_test_steps
from verification.security import redact_sensitive_text, scan_secret_patterns

SCHEMA_VERSION = 1
REPORT_KIND = "verification-report"
DEFAULT_REPORT_RELATIVE_PATH = Path(".codex-kit") / "verification" / "latest.json"
PYTHON_MARKERS = (
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "pytest.ini",
    "conftest.py",
)


def _has_python_markers(project_path: Path) -> bool:
    if any((project_path / marker).is_file() for marker in PYTHON_MARKERS):
        return True
    tests_dir = project_path / "tests"
    return (
        (
            tests_dir.is_dir()
            and any(
                path.is_file()
                for pattern in ("test*.py", "*_test.py")
                for path in tests_dir.rglob(pattern)
            )
        )
        or any(project_path.glob("test_*.py"))
        or any(project_path.glob("*_test.py"))
    )


def _bounded_evidence(text: str, max_bytes: int = 8192) -> str:
    text = redact_sensitive_text(text)
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    return encoded[:max_bytes].decode("utf-8", errors="ignore")


def _step_payload(step: VerificationStep) -> dict:
    return {
        "name": step.name,
        "command": list(step.command) if step.command is not None else None,
        "status": step.status,
        "exitCode": step.exit_code,
        "durationMs": step.duration_ms,
        "evidence": _bounded_evidence(step.evidence),
    }


def report_record(report: VerificationReport) -> dict:
    if report.status == "passed":
        assert_report_current(Path(report.project_path), report)
    return {
        "schemaVersion": report.schema_version,
        "kind": REPORT_KIND,
        "projectType": report.project_type,
        "projectPath": report.project_path,
        "packageManager": report.package_manager,
        "steps": [_step_payload(step) for step in report.steps],
        "testFamilies": [
            {"family": family, "status": status}
            for family, status in report.test_families
        ],
        "status": report.status,
        "candidateDigest": report.candidate_digest,
        "candidateManifest": list(report.candidate_manifest),
        "additionalInputs": list(report.additional_inputs),
    }


def write_report(path: Path, report: VerificationReport) -> None:
    record = report_record(report)
    payload = {key: value for key, value in record.items() if key not in {"schemaVersion", "kind"}}
    write_state(Path(path), REPORT_KIND, payload)


def _report_status(
    project_type: str,
    project_steps: tuple[VerificationStep, ...],
    steps: tuple[VerificationStep, ...],
    test_families: tuple[tuple[str, str], ...],
) -> str:
    if any(step.status == "failed" for step in steps):
        return "failed"
    if any(step.status == "unavailable" for step in steps):
        return "partial"
    if project_type == "generic":
        return "partial"
    if (
        not test_families
        or not any(status == "passed" for _, status in test_families)
        or any(status in {"skipped", "unavailable", "not-run"} for _, status in test_families)
    ):
        return "partial"
    if not any(step.status == "passed" for step in project_steps):
        return "partial"
    if any(step.status == "passed" for step in steps):
        return "passed"
    return "partial"


def verify_project(
    project_path: Path | str,
    explicit_package_manager: str | None = None,
    *,
    additional_inputs: Sequence[str] = (),
) -> VerificationReport:
    project_path = Path(project_path).expanduser().resolve()
    if not project_path.is_dir():
        raise FileNotFoundError(f"Project path not found: {project_path}")

    input_paths = tuple(sorted({Path(path).as_posix() for path in additional_inputs}))
    before = capture_manifest(project_path, input_paths)
    package_manager: str | None = None
    test_families: tuple[tuple[str, str], ...] = ()
    if (project_path / "package.json").is_file():
        project_type = "node"
        preset = discover_node_steps(
            project_path,
            explicit_manager=explicit_package_manager,
        )
        package_manager = preset.package_manager
        project_steps = preset.steps
        node_test = next((step for step in project_steps if step.name == "tests"), None)
        test_families = (("node", node_test.status if node_test else "skipped"),)
        if _has_python_markers(project_path):
            python_tests = discover_python_test_steps(project_path)
            project_steps += tuple(
                replace(step, name=f"{step.name}-python") for step in python_tests.steps
            )
            test_families += python_tests.test_families
    elif _has_python_markers(project_path):
        project_type = "python"
        preset = discover_python_steps(project_path)
        project_steps = preset.steps
        test_families = preset.test_families
    else:
        project_type = "generic"
        project_steps = ()

    steps = tuple(project_steps) + (
        scan_secret_patterns(project_path),
        run_git_diff_check(project_path),
    )
    try:
        stable = capture_manifest(project_path, input_paths) == before
    except (CandidateIntegrityError, OSError):
        stable = False
    steps += (VerificationStep("candidate-integrity", None, "passed" if stable else "failed",
                               0 if stable else 1, 0,
                               "Candidate unchanged" if stable else "Candidate changed during verification; rerun tests"),)
    report = VerificationReport(
        schema_version=SCHEMA_VERSION,
        candidate_digest=manifest_digest(before),
        candidate_manifest=before,
        project_type=project_type,
        project_path=str(project_path),
        package_manager=package_manager,
        steps=steps,
        status=_report_status(project_type, tuple(project_steps), steps, test_families),
        test_families=test_families,
        additional_inputs=input_paths,
    )
    write_report(project_path / DEFAULT_REPORT_RELATIVE_PATH, report)
    return report
