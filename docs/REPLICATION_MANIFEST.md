# Book B — Portable AI Agent Replication Manifest (English Runtime v1.4)

Use `book_b_manifest.yaml` and this prompt with **Grok Bot**, **Google Antigravity**, **OpenCode**, or **Cursor** to replicate or audit Book B.

## Mandatory Runtime Rules
1. **English-Only Visual & Telegram Contract:** All PNG visuals (`1280×920`), HTML captions (`parse_mode="HTML"`, `appendAttribution=false`, `<= 1,024` chars), inline buttons, `/status` cards, `Ollama Cloud` JSON fields (`pullback_reason_en`, `catalyst_check_en`), and `jan8_homework_summary.md` outputs must be in plain English with no raw `snake_case` or enum codes.
2. **Immutable Data & `paper_only` Lock:** Keep `/opt/book-b/data/*.csv` read-only, write mutable state to `/opt/book-b/state/`, route orders strictly to `[https://paper-api.alpaca.markets](https://paper-api.alpaca.markets)`, and exclude `SGOV` cash-sweep holdings from equity slot counts.
3. **Verification Gate:** All `pytest` suites in `engine/` must pass (`0` failures) and `grep` secret/IP checks must return `CLEAN` before committing.
