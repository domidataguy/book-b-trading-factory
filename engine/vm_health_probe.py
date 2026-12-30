#!/opt/book-b/.venv/bin/python
"""Book B Engine VM and pipeline health probe (read-only, paper_only)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

HKT = ZoneInfo("Asia/Hong_Kong")
DEFAULT_BASE = Path(__file__).resolve().parent
DATA_CSVS = (
    "book_b_96_stocks_daily_10y_listed_only_cleaned.csv",
    "book_b_cash_sweep_etfs_daily.csv",
    "book_b_regime_benchmarks_daily.csv",
)
STOCKS_CSV = "book_b_96_stocks_daily_10y_listed_only_cleaned.csv"
BENCH_CSV = "book_b_regime_benchmarks_daily.csv"
VENV_MODULES = ("numpy", "pandas", "matplotlib", "PIL", "requests", "networkx")
ERROR_MARKERS = ("ERROR", "CRITICAL", "Traceback", "Exception")


def _read_text_tail(path: Path, nbytes: int = 8192) -> str:
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        fh.seek(max(0, size - nbytes), os.SEEK_SET)
        data = fh.read()
    return data.decode("utf-8", errors="replace")


def last_csv_date(path: Path, date_col: str) -> Optional[str]:
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            header = fh.readline().strip().split(",")
        if date_col not in header:
            return None
        idx = header.index(date_col)
        tail = _read_text_tail(path)
        lines = [ln for ln in tail.splitlines() if ln.strip()]
        for ln in reversed(lines):
            parts = ln.split(",")
            if len(parts) <= idx:
                continue
            val = parts[idx].strip()
            if len(val) >= 10 and val[4] == "-" and val[7] == "-":
                return val[:10]
        return None
    except OSError:
        return None


def load_json(path: Path) -> Tuple[Optional[Any], bool]:
    """Return (data, corrupt). Missing file is (None, False)."""
    if not path.is_file():
        return None, False
    try:
        return json.loads(path.read_text(encoding="utf-8")), False
    except (OSError, json.JSONDecodeError, UnicodeError):
        return None, True


def meminfo_mb() -> Tuple[float, float]:
    avail = 0.0
    swap = 0.0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                avail = float(line.split()[1]) / 1024.0
            elif line.startswith("SwapFree:"):
                swap = float(line.split()[1]) / 1024.0
    except OSError:
        pass
    return round(avail, 1), round(swap, 1)


def uptime_hours() -> float:
    try:
        secs = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
    except (OSError, ValueError, IndexError):
        secs = 0.0
    return round(secs / 3600.0, 2)


def disk_stats(path: str = "/") -> Tuple[float, float]:
    usage = shutil.disk_usage(path)
    free_gb = round(usage.free / (1024 ** 3), 2)
    used_pct = round((usage.used / usage.total) * 100.0, 1) if usage.total else 0.0
    return free_gb, used_pct


def venv_ok(base: Path) -> bool:
    py = base / ".venv" / "bin" / "python"
    if not py.exists():
        # Unit-test bases may not carry a venv; fall back to the production venv
        # only when checking the default install. For a custom base, require its own venv
        # unless the caller is the live default.
        return False
    code = "import " + ", ".join(VENV_MODULES)
    try:
        proc = subprocess.run(
            [str(py), "-c", code],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def data_csvs_ok(base: Path) -> bool:
    data = base / "data"
    for name in DATA_CSVS:
        p = data / name
        try:
            if not p.is_file() or p.stat().st_size <= 0:
                return False
        except OSError:
            return False
    return True


def count_log_errors(logs: Path) -> int:
    if not logs.is_dir():
        return 0
    count = 0
    try:
        files = sorted(logs.glob("*.log"))
    except OSError:
        return 0
    for p in files:
        try:
            text = _read_text_tail(p, 65536)
        except OSError:
            count += 1
            continue
        for line in text.splitlines():
            if any(marker in line for marker in ERROR_MARKERS):
                count += 1
    return count


def broker_mode_of(readiness: Optional[Dict[str, Any]], positions: Optional[Dict[str, Any]], homework: Optional[Dict[str, Any]]) -> str:
    for src in (readiness, positions, homework):
        if isinstance(src, dict):
            mode = src.get("broker_mode")
            if isinstance(mode, str) and mode.strip():
                return mode.strip()
    return "unknown"


def paper_trading_days_of(readiness: Optional[Dict[str, Any]]) -> int:
    if not isinstance(readiness, dict):
        return 0
    if readiness.get("paper_trading_days") is not None:
        try:
            return int(readiness["paper_trading_days"])
        except (TypeError, ValueError):
            pass
    metrics = readiness.get("metrics")
    if isinstance(metrics, dict) and metrics.get("paper_trading_days") is not None:
        try:
            return int(metrics["paper_trading_days"])
        except (TypeError, ValueError):
            pass
    synced = readiness.get("synced_dates")
    if isinstance(synced, list) and synced:
        return len(synced)
    nlvs = readiness.get("daily_nlvs")
    if isinstance(nlvs, list):
        return max(0, len(nlvs) - 1)
    return 0


def classify(disk_used_pct: float, ram_avail_mb: float, ops_error_count: int, broker_mode: str, venv_is_ok: bool, data_ok: bool) -> str:
    if (
        disk_used_pct > 85
        or ram_avail_mb < 200
        or ops_error_count > 0
        or broker_mode != "paper_only"
        or not venv_is_ok
        or not data_ok
    ):
        return "CRITICAL"
    if disk_used_pct > 75 or ram_avail_mb < 350:
        return "WARN"
    return "HEALTHY"


def probe(base: Path) -> Dict[str, Any]:
    now = datetime.now(HKT)
    ram_avail, swap_free = meminfo_mb()
    free_gb, used_pct = disk_stats("/")
    load1, load5, load15 = os.getloadavg()

    state = base / "state"
    readiness, readiness_bad = load_json(state / "gate2_readiness_state.json")
    top12, top12_bad = load_json(state / "top12_state.json")
    positions, positions_bad = load_json(state / "positions_meta.json")
    homework, homework_bad = load_json(state / "jan8_homework_snapshot.json")

    readiness_d = readiness if isinstance(readiness, dict) else None
    top12_d = top12 if isinstance(top12, dict) else None
    positions_d = positions if isinstance(positions, dict) else None
    homework_d = homework if isinstance(homework, dict) else None

    ops = 0
    if readiness_d is not None:
        try:
            ops += int(readiness_d.get("ops_error_count") or 0)
        except (TypeError, ValueError):
            ops += 1
    elif not (state / "gate2_readiness_state.json").is_file():
        ops += 1
    if readiness_bad or top12_bad or positions_bad or homework_bad:
        ops += int(readiness_bad) + int(top12_bad) + int(positions_bad) + int(homework_bad)
    if not (state / "top12_state.json").is_file():
        ops += 1
    ops += count_log_errors(base / "logs")

    stocks_last = last_csv_date(state / STOCKS_CSV, "Date")
    bench_last = last_csv_date(state / BENCH_CSV, "Date")
    if stocks_last is None:
        ops += 1
    if bench_last is None:
        ops += 1

    readiness_as_of = None
    if readiness_d is not None:
        readiness_as_of = readiness_d.get("as_of_date") or readiness_d.get("readiness_as_of_date")
    top12_rebalance = None
    if top12_d is not None:
        top12_rebalance = (
            top12_d.get("rebalance_date")
            or top12_d.get("last_rebalance_date")
            or top12_d.get("as_of_date")
        )

    mode = broker_mode_of(readiness_d, positions_d, homework_d)
    v_ok = venv_ok(base)
    d_ok = data_csvs_ok(base)
    status = classify(used_pct, ram_avail, ops, mode, v_ok, d_ok)

    return {
        "timestamp_hkt": now.strftime("%Y-%m-%d %H:%M:%S HKT"),
        "uptime_hours": uptime_hours(),
        "cpu_load": round(float(load1), 2),
        "cpu_load_1m_5m_15m": f"{load1:.2f} / {load5:.2f} / {load15:.2f}",
        "ram_avail_mb": ram_avail,
        "swap_free_mb": swap_free,
        "disk_free_gb": free_gb,
        "disk_used_pct": used_pct,
        "venv_ok": bool(v_ok),
        "data_csvs_ok": bool(d_ok),
        "stocks_last_date": stocks_last,
        "benchmarks_last_date": bench_last,
        "readiness_as_of_date": readiness_as_of,
        "top12_rebalance_date": top12_rebalance,
        "broker_mode": mode,
        "paper_trading_days": paper_trading_days_of(readiness_d),
        "ops_error_count": int(ops),
        "overall_status": status,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Book B Engine VM health probe (read-only, paper_only).")
    parser.add_argument("--json", action="store_true", help="Print the health report as JSON.")
    parser.add_argument("--base-dir", default=str(DEFAULT_BASE), help="Book B base directory (default /opt/book-b).")
    args = parser.parse_args(argv)
    report = probe(Path(args.base_dir))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        for key, value in report.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
