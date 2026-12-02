"""Pytest configuration that exports test results to results/test_results.csv."""

import csv
from pathlib import Path

RESULTS_CSV = Path(__file__).resolve().parent.parent / "results" / "test_results.csv"


def pytest_configure(config):
    config._csv_results = []


def pytest_runtest_logreport(report):
    # Record the main test execution phase ('call'), or setup/teardown failures.
    if report.when == "call" or (report.when in ("setup", "teardown") and report.failed):
        config = getattr(report, "_config", None)
        # Fallback: store on module-level list if _config is unavailable.
        _COLLECTED_ROWS.append(
            {
                "test": report.nodeid,
                "phase": report.when,
                "outcome": report.outcome.upper(),
                "duration_s": round(report.duration, 6),
            }
        )


_COLLECTED_ROWS = []


def pytest_sessionstart(session):
    _COLLECTED_ROWS.clear()


def pytest_sessionfinish(session, exitstatus):
    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["test", "phase", "outcome", "duration_s"]
    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(_COLLECTED_ROWS)
