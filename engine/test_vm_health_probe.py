"""Unit tests for /opt/book-b/vm_health_probe.py."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vm_health_probe as vhp  # noqa: E402

PY = sys.executable
SCRIPT = HERE / "vm_health_probe.py"

REQUIRED = [
    "timestamp_hkt",
    "uptime_hours",
    "cpu_load",
    "ram_avail_mb",
    "swap_free_mb",
    "disk_free_gb",
    "disk_used_pct",
    "venv_ok",
    "data_csvs_ok",
    "stocks_last_date",
    "benchmarks_last_date",
    "readiness_as_of_date",
    "top12_rebalance_date",
    "broker_mode",
    "paper_trading_days",
    "ops_error_count",
    "overall_status",
]


def run_probe(args):
    proc = subprocess.run(
        [PY, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(
    not ((HERE / "state").is_dir() and (HERE / "data").is_dir()),
    reason="live VM state/data not present (clean-clone offline run)",
)
def test_live_probe_json_is_healthy():
    report = run_probe(["--json"])
    for key in REQUIRED:
        assert key in report, key
    assert report["broker_mode"] == "paper_only"
    assert report["overall_status"] == "HEALTHY"
    assert report["venv_ok"] is True
    assert report["data_csvs_ok"] is True
    assert report["ops_error_count"] == 0
    assert report["timestamp_hkt"].endswith(" HKT")
    assert report["stocks_last_date"]
    assert report["benchmarks_last_date"]
    assert report["readiness_as_of_date"]
    assert report["top12_rebalance_date"]
    assert isinstance(report["paper_trading_days"], int)
    assert report["paper_trading_days"] >= 0


def test_classify_healthy():
    assert vhp.classify(31.0, 1500.0, 0, "paper_only", True, True) == "HEALTHY"


def test_classify_warn_disk():
    assert vhp.classify(75.1, 1500.0, 0, "paper_only", True, True) == "WARN"
    assert vhp.classify(75.0, 1500.0, 0, "paper_only", True, True) == "HEALTHY"


def test_classify_warn_ram():
    assert vhp.classify(31.0, 349.9, 0, "paper_only", True, True) == "WARN"
    assert vhp.classify(31.0, 350.0, 0, "paper_only", True, True) == "HEALTHY"


def test_classify_critical_disk():
    assert vhp.classify(85.1, 1500.0, 0, "paper_only", True, True) == "CRITICAL"
    assert vhp.classify(85.0, 1500.0, 0, "paper_only", True, True) == "WARN"


def test_classify_critical_ram():
    assert vhp.classify(31.0, 199.9, 0, "paper_only", True, True) == "CRITICAL"
    assert vhp.classify(31.0, 200.0, 0, "paper_only", True, True) == "WARN"


def test_classify_critical_ops_errors():
    assert vhp.classify(31.0, 1500.0, 1, "paper_only", True, True) == "CRITICAL"


def test_classify_critical_broker_mode():
    assert vhp.classify(31.0, 1500.0, 0, "live", True, True) == "CRITICAL"
    assert vhp.classify(31.0, 1500.0, 0, "unknown", True, True) == "CRITICAL"


def test_classify_critical_missing_venv_or_data():
    assert vhp.classify(31.0, 1500.0, 0, "paper_only", False, True) == "CRITICAL"
    assert vhp.classify(31.0, 1500.0, 0, "paper_only", True, False) == "CRITICAL"


def _seed_base(tmp_path: Path, broker_mode: str = "paper_only", with_data: bool = True) -> Path:
    base = tmp_path / "bookb"
    (base / "state").mkdir(parents=True)
    (base / "data").mkdir()
    (base / "logs").mkdir()
    (base / "state" / "gate2_readiness_state.json").write_text(
        json.dumps({
            "as_of_date": "2026-12-24",
            "synced_dates": ["2026-12-23", "2026-12-24"],
            "daily_nlvs": [31931.75, 31942.85, 31945.07],
            "closed_trades": [],
            "fill_slippages_bps": [],
            "ops_error_count": 0,
            "broker_mode": broker_mode,
        }),
        encoding="utf-8",
    )
    (base / "state" / "top12_state.json").write_text(
        json.dumps({"rebalance_date": "2026-12-24", "as_of_date": "2026-12-24", "leaders": []}),
        encoding="utf-8",
    )
    (base / "state" / "positions_meta.json").write_text("{}", encoding="utf-8")
    stocks = "row_id,Date,ticker,Open,High,Low,Close,Volume\n20261224_MOD,2026-12-24,MOD,1,1,1,1,1\n"
    bench = "Date,ticker,Open,High,Low,Close,Volume\n2026-12-24,QQQ,1,1,1,1,1\n"
    (base / "state" / "book_b_96_stocks_daily_10y_listed_only_cleaned.csv").write_text(stocks, encoding="utf-8")
    (base / "state" / "book_b_regime_benchmarks_daily.csv").write_text(bench, encoding="utf-8")
    if with_data:
        for name in vhp.DATA_CSVS:
            (base / "data" / name).write_text("Date,ticker\n2026-12-24,MOD\n", encoding="utf-8")
    return base


def test_base_dir_reads_state_dates_and_paper_days(tmp_path):
    base = _seed_base(tmp_path)
    report = run_probe(["--json", "--base-dir", str(base)])
    for key in REQUIRED:
        assert key in report, key
    assert report["stocks_last_date"] == "2026-12-24"
    assert report["benchmarks_last_date"] == "2026-12-24"
    assert report["readiness_as_of_date"] == "2026-12-24"
    assert report["top12_rebalance_date"] == "2026-12-24"
    assert report["broker_mode"] == "paper_only"
    assert report["paper_trading_days"] == 2
    assert report["data_csvs_ok"] is True
    assert report["ops_error_count"] == 0


def test_missing_data_csvs_are_critical(tmp_path):
    base = _seed_base(tmp_path, with_data=False)
    report = run_probe(["--json", "--base-dir", str(base)])
    assert report["data_csvs_ok"] is False
    assert report["overall_status"] == "CRITICAL"


def test_non_paper_broker_mode_is_critical(tmp_path):
    base = _seed_base(tmp_path, broker_mode="live")
    report = run_probe(["--json", "--base-dir", str(base)])
    assert report["broker_mode"] == "live"
    assert report["overall_status"] == "CRITICAL"


def test_log_error_markers_increment_ops_errors(tmp_path):
    base = _seed_base(tmp_path)
    (base / "logs" / "pipeline.log").write_text("INFO ok\nERROR disk write failed\n", encoding="utf-8")
    report = run_probe(["--json", "--base-dir", str(base)])
    assert report["ops_error_count"] >= 1
    assert report["overall_status"] == "CRITICAL"


def test_corrupt_readiness_json_counts_as_ops_error(tmp_path):
    base = _seed_base(tmp_path)
    (base / "state" / "gate2_readiness_state.json").write_text("{not-json", encoding="utf-8")
    report = run_probe(["--json", "--base-dir", str(base)])
    assert report["ops_error_count"] >= 1
    assert report["overall_status"] == "CRITICAL"
