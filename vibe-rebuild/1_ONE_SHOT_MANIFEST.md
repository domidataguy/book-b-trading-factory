# GraphGuard-96 — One-Shot Full-Repo Regeneration Spec (v1.4.0)

> **How to use this manifest (Dominic Yu & Classmates):** Paste this entire file into **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode** as the build spec to recreate **GraphGuard-96** (internal sleeve ID `book-b`) from an empty folder, starting with `.env.example` only. All broker calls stay strictly `paper_only` (`https://paper-api.alpaca.markets`). Offline verification uses `.env.example` placeholders only: no real API keys, tokens, account numbers, chat IDs, sheet IDs, webhook URLs, ngrok hosts, or server IPs.

This is a **v1.4.0 regeneration spec** for all **29 tracked files** in the 5 folders `assets/`, `docs/`, `engine/`, `vibe-rebuild/`, and `workflows/`, plus the 4 root files beside them. It records the exact tree, the contract each file must satisfy, and a lossless inventory of `engine/economic_graph.json`. Section 9 states plainly which files a prose spec cannot reproduce byte-for-byte.

---

## 1. Goal

Build **GraphGuard-96 — One Manifest, Three Gates**, a deterministic 96-stock US equity swing-trading desk that separates **deterministic runtime math** from **bounded read-only AI risk triage**:

* **Gate 1 (Walk-Forward Backtest & Supply-Chain Graph Guard):** 10-year `T-close signal -> T+1-open execution` A/B ablation across 96 US equities comparing `V1_Baseline_4Slot`, `V1_1_Naive_6Slot_NoGraph`, and `V1_2_Graph_Orthogonal_6Slot` on a point-in-time `NetworkX` economic graph (`116` nodes, `213` dated edges).
  * **Rule A (Same-Chain Concentration Cap):** At most `2` concurrent holdings sharing any 1-hop `MACRO_DRIVER` / `ANCHOR_BELLWETHER` hub or direct 1-hop peer edge.
  * **Rule B (Orthogonal Slot 5–6 Unlock):** Slots `1–4` require Rule A only; Slots `5–6` additionally require shortest-path distance `> 2` hops to **every** open holding and projected gross exposure `<= 90%` (`10%` cash reserve vs `2%` in base slots).
  * **Zero-Rewrite Adapter:** The same `EconomicGraphGuard`, `BacktestConfig`, and `load_and_prepare_market_data` power Gate-1 backtesting and Gate-2 daily scanning (`--cli-check`).
* **Gate 2 (Forward Alpaca Paper Ops + HKT Human-in-the-Loop):** After the US close (`16:20 ET`, or `13:20 ET` on early closes), score weekly `W-FRI` Top-12 relative-strength leaders, evaluate `EMA20` pullback triggers, fetch bounded read-only 72-hour news and 5-day earnings summaries (`Tavily` + `Ollama Cloud`), stage whole-share `DAY` `LIMIT` orders (`0.75%` equity risk cap, `15%` max single-position weight, `[2%, 8%]` stop clamp, `SGOV` excluded from equity slots), send `1280×920` English Telegram cards in the `12:30–14:00 HKT` lunch window, and run the deterministic `14:00 HKT` EV auto-fallback.
* **Gate 3 (6-Gate Real-Money Promotion Scorecard):** `>= 63` paper trading days, `>= 20` closed equity trades, `>= 6` orthogonal Slot 5–6 trades, net positive return and profit factor `>= 1.20x`, mean fill slippage `<= 15.0 bps`, max paper drawdown `<= 8.0%` with `0` operational errors.

### Hard Safety Invariants
1. **Paper-Only Broker Lock:** All three broker readers enforce the paper host unconditionally. In `gate2_daily_scan.py`, `fetch_broker_state` parses `ALPACA_PAPER_URL` before any request and refuses unless the scheme is `https` and the hostname is exactly `paper-api.alpaca.markets`. `render_telegram_cards.py` and `export_homework_snapshot.py` refuse or skip the broker read unless `ALPACA_PAPER_URL` contains `paper-api.alpaca.markets`. The account-number guard is optional when `ALPACA_EXPECTED_ACCOUNT` is empty or a placeholder; the paper-host lock is not.
2. **Account Guard From `.env`:** The expected paper account number is **not** hard-coded. Each of the three broker readers computes:

   `expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()`

   and enforces `account_number == expected_acct` **only** when `expected_acct` is non-empty and does not start with `("YOUR_", "REPLACE_")`. With the `.env.example` placeholder the account-number check is skipped. The paper-host assertion stays unconditional in all three readers, including the scanner. Each module's `.env` loader stores every `KEY=VALUE` pair, so the new key is not filtered out. `export_homework_snapshot.py` imports `load_dotenv` from `gate2_daily_scan.py`.
3. **Zero AI Pricing/Sizing Authority:** LLMs may only emit read-only English risk summaries and optional tail-risk flags.
4. **Anti-Time-Travel Graph Integrity:** An edge is active on `as_of_date` only when `valid_from <= as_of_date` and (`valid_to` is null or `as_of_date <= valid_to`).
5. **Zero-Identifier Hygiene:** Never commit `.env`, credentials, account numbers, chat IDs, sheet IDs, ngrok hosts, server IPs, or runtime `state/` / `data/` files.

---

## 2. Exact 29-File Tree

```text
.
├── .env.example
├── .gitignore
├── README.md
├── book_b_manifest.yaml
├── requirements.txt
├── assets/
│   └── 01_gate1_ab_backtest_chart.png
├── docs/
│   ├── REPLICATION_MANIFEST.md
│   └── SYSTEM_DESIGN_MANIFEST.md
├── engine/
│   ├── economic_graph.json
│   ├── export_homework_snapshot.py
│   ├── gate1_ab_backtest.py
│   ├── gate2_auto_decider.py
│   ├── gate2_daily_scan.py
│   ├── gate3_readiness_service.py
│   ├── render_telegram_cards.py
│   ├── test_gate1_graph.py
│   ├── test_gate2_auto_decider.py
│   ├── test_gate3_readiness.py
│   ├── test_render_telegram_cards.py
│   ├── test_vm_health_probe.py
│   └── vm_health_probe.py
├── vibe-rebuild/
│   ├── 1_ONE_SHOT_MANIFEST.md
│   ├── 2_STEP_BY_STEP_VIBE_PROMPTS.md
│   └── HOW_WE_VIBE_CODED_THIS.md
└── workflows/
    ├── 01_book_b_post_close_scan_and_risk_cards.json
    ├── 02_book_b_telegram_approval_and_drift_audit.json
    ├── 03_book_b_hkt_lunchtime_and_homework_snapshot.json
    ├── 04_book_b_4x_daily_sheet_health_telemetry.json
    └── book_b_n8n_workflows_sanitized.json
```

Count: 5 root files + 1 asset + 2 docs + 13 engine files + 3 vibe-rebuild files + 5 workflow files = **29**.

Executable (`755`): `engine/export_homework_snapshot.py`, `engine/gate2_auto_decider.py`, `engine/gate2_daily_scan.py`, `engine/gate3_readiness_service.py`, `engine/render_telegram_cards.py`, `engine/vm_health_probe.py`. Every other tracked file is `644`.

### Verification hashes (SHA-256)

| File | Mode | SHA-256 | Bytes |
| :--- | :--- | :--- | ---: |
| .env.example | 644 | 265c470f1ff711c612e0332c93d0cfa185b1d7c1ae875f55b931ad8539796e5e | 1225 |
| .gitignore | 644 | 4bf856a4aa7c36fb29f70ec9051e3df39d7273a612aeb96ea1f76d0a699b7fb2 | 83 |
| README.md | 644 | faa4000848d97f75f442cd08980ee02da3502615cc642580a9307b07e7129eac | 8713 |
| assets/01_gate1_ab_backtest_chart.png | 644 | 55babfb839942deb9c1af803b17053e26db18555a25e581f9401e52d3c44284b | 452997 |
| book_b_manifest.yaml | 644 | 69cfdf27f7e8ae9d83cece210443d94e50c1f709c85f3df03cea72ae36409d21 | 2456 |
| docs/REPLICATION_MANIFEST.md | 644 | 72efb68c3efd95f60ae2f18e05a3ee355aa6750724f17f502e6e41098d641e6d | 1059 |
| docs/SYSTEM_DESIGN_MANIFEST.md | 644 | 374a9f1baceac7b1fb79066205952f49c93fe43652ed8d112610f525a7747e95 | 1901 |
| engine/economic_graph.json | 644 | 75ab20cbdcb032017464915131d2f68d588fbc2bf80db447c6d4ebf949d5c163 | 68270 |
| engine/export_homework_snapshot.py | 755 | 4db520c5277019923fca2ae6a63e7dbd15f2153ed565f1831a5c548e2aa538cb | 51233 |
| engine/gate1_ab_backtest.py | 644 | 3f04a28c50dc94683c73eebea4d53fa432147aa766f16f32eb45f9931c025db3 | 42053 |
| engine/gate2_auto_decider.py | 755 | 32e6290c402bf5ce724383bdd3e0626e9835e04b77b30e01f5d859eeeda2b6f7 | 17779 |
| engine/gate2_daily_scan.py | 755 | 8c9f6ff38906421acbb8cf0e5b921c9a3aabdc85ae9592776af1e8126cd4b27d | 40897 |
| engine/gate3_readiness_service.py | 755 | cfb84008192720419442b85b6232830517ab8fb1e2329dc96279f701bb63587a | 11366 |
| engine/render_telegram_cards.py | 755 | 8fe3fb5563a60e8beadf961c20253aff09461fb3ee97b208b2f580a95652a97c | 76061 |
| engine/test_gate1_graph.py | 644 | 5859698e911a86ae4afdf12b2a1ed466f3461e354f2240da6bc1c37be7646bc9 | 4190 |
| engine/test_gate2_auto_decider.py | 644 | 4db98ba6289a8617dce3f58f5aa124c2043915bcccdb22bd8fa0d7967eb9ee9d | 13273 |
| engine/test_gate3_readiness.py | 644 | 159d98cfda0f4e0a8333bf4245cb0793b1c6e75b14a250866c561efbb5c53d25 | 3131 |
| engine/test_render_telegram_cards.py | 644 | eba2bb49b294579e0d55db6e35d53ba9c123cefb83992f2de4041b28f1f50fea | 26005 |
| engine/test_vm_health_probe.py | 644 | 1d70b60d8634367868c1d63396dca0ba66bff1da26621f64fc121e245bc77684 | 6519 |
| engine/vm_health_probe.py | 755 | 0a43768f3889680540b59c7c9d422f7f59c0b50cc8fba0bd390b89f27aa60fce | 9847 |
| requirements.txt | 644 | 4ec5ca64f22d82e47ed3b3747943d50ad516d71c59ce3383316494e6da403272 | 108 |
| vibe-rebuild/1_ONE_SHOT_MANIFEST.md | 644 | (this file; cannot contain its own hash) | — |
| vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md | 644 | 7157fb114f5a37fc52f6cbd2e9d401326967c5a6acb565fc958a84bc1312a377 | 14924 |
| vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md | 644 | 87f5bdddfc194da074878013099e264161cda0deed8bf188a698a9379a3dc4de | 8502 |
| workflows/01_book_b_post_close_scan_and_risk_cards.json | 644 | 97e3205dcaf3012459f72bd2bdebd9f58fd8c2cec2c42235447dcc1944263f52 | 65764 |
| workflows/02_book_b_telegram_approval_and_drift_audit.json | 644 | 48acf84fd0b399426f6c4d057d8bc023e04047697ff4a89baccdae648711cab8 | 75855 |
| workflows/03_book_b_hkt_lunchtime_and_homework_snapshot.json | 644 | 1f0fadd5984b8edd42edf83feb572d92ca15d19a13641473224291c83f8f0146 | 74936 |
| workflows/04_book_b_4x_daily_sheet_health_telemetry.json | 644 | 1a799d55202b64f35cb053503fffc84f41f77a54f427c90e3b6a457e61b9b3b4 | 18867 |
| workflows/book_b_n8n_workflows_sanitized.json | 644 | 393cc64e59e9ebaaba5e44f3d4140b90d75996cf2b52de12d5ee0c3a6e9e9079 | 246065 |

The manifest cannot contain its own hash, because writing the hash would change the file. After regeneration, compare every other file against this table.

---

## 3. Root Files

* `.env.example` — placeholder-only template. Under the Alpaca Paper Trading & Market Data section:
  * `APCA_API_KEY_ID=YOUR_ALPACA_PAPER_KEY_ID`
  * `APCA_API_SECRET_KEY=YOUR_ALPACA_PAPER_SECRET_KEY`
  * `ALPACA_PAPER_URL=https://paper-api.alpaca.markets`
  * `ALPACA_DATA_URL=https://data.alpaca.markets`
  * `ALPACA_EXPECTED_ACCOUNT=YOUR_ALPACA_PAPER_ACCOUNT_ID`
  * Then Tavily / Ollama placeholders, `OLLAMA_MODEL=deepseek-v4.1-flash`, `OLLAMA_API_URL=https://ollama.com/api/chat`, `TELEGRAM_BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID=YOUR_TELEGRAM_CHAT_ID`, `GOOGLE_SHEET_ID=REPLACE_WITH_GOOGLE_SHEET_ID`.
* `.gitignore` — ignores `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `*.env`, `.DS_Store`, `engine/state/`, `engine/gate1_results/`.
* `requirements.txt` — `Pillow>=10.0.0`, `matplotlib>=3.8.0`, `networkx>=3.2.1`, `numpy>=1.26.0`, `pandas>=2.2.0`, `pytest>=8.0.0`, `requests>=2.31.0`.
* `README.md` — project overview, 5-minute offline quickstart, architecture boundary, repository structure, known boundaries, and the existing capstone walkthrough links. Preserve those links.
* `book_b_manifest.yaml` — machine-readable v1.4.0 contract: language contract, safety invariants, Gate-1 baseline figures, engine module list including `engine/vm_health_probe.py`, the 4 n8n workflows, Gate-3 thresholds, and homework checkpoints.

---

## 4. `engine/economic_graph.json` — Lossless Inventory

Generated programmatically from the canonical file. Reconstructing from this inventory and applying the serialization contract reproduces the file **byte-for-byte**. A round-trip script confirmed the rebuilt bytes equal the canonical file.

<!-- GRAPH_INVENTORY_BEGIN -->
### Graph metadata (top-level keys, in file order)

```json
{
  "schema_version": "1.2.0",
  "universe_name": "Book_B_96_Stock_Deterministic_Trading_Factory",
  "as_of_schema_date": "2026-12-22",
  "description": "Point-in-time economic supply-chain, competitive peer, and macro capex driver graph covering the exact 96 US equities in book_b_96_stocks_daily_10y_listed_only_cleaned.csv plus non-traded macro driver and mega-cap bellwether anchor nodes.",
  "graph_v12_parameters": {
    "base_untrimmed_slots": 4,
    "max_expanded_untrimmed_slots": 6,
    "max_positions_per_chain_or_driver": 2,
    "strictly_greater_than_hops": 2,
    "min_orthogonal_hops_for_slot_5_6": 3,
    "max_expanded_gross_exposure_pct": 0.9,
    "base_min_cash_reserve_pct": 0.02,
    "expanded_min_cash_reserve_pct": 0.1
  }
}
```

Serialization contract (needed for byte-identical output): UTF-8, 2-space indent, one trailing newline. Top-level scalar values use standard JSON. graph_v12_parameters is written on ONE line as a compact object with comma-space and colon-space separators. Each node and each edge is written on ONE line as a compact object with comma-space and colon-space separators. Arrays nodes and edges put one element per line. Object key order is the order shown in this inventory.

### Nodes (116 total = 96 TRADABLE_EQUITY + 14 MACRO_DRIVER + 6 ANCHOR_BELLWETHER)

Node order in the file: all TRADABLE_EQUITY nodes grouped by sector bucket in the order below, then the MACRO_DRIVER hubs, then the ANCHOR_BELLWETHER hubs.
TRADABLE_EQUITY key order: id, node_type, tradable (true), company_name, sector_bucket, primary_macro_driver. Each line: TICKER | company_name | primary_macro_driver.

**AI Networking** (6)

```text
ANET | Arista Networks | MACRO:HYPERSCALER_AI_CAPEX
CRDO | Credo Technology Group | MACRO:HYPERSCALER_AI_CAPEX
CIEN | Ciena Corporation | MACRO:HYPERSCALER_AI_CAPEX
COHR | Coherent Corp. | MACRO:HYPERSCALER_AI_CAPEX
LITE | Lumentum Holdings | MACRO:HYPERSCALER_AI_CAPEX
CLS | Celestica Inc. | MACRO:HYPERSCALER_AI_CAPEX
```

**Custom AI Silicon & Networking** (7)

```text
AVGO | Broadcom Inc. | MACRO:HYPERSCALER_AI_CAPEX
NVDA | NVIDIA Corporation | MACRO:HYPERSCALER_AI_CAPEX
AMD | Advanced Micro Devices | MACRO:HYPERSCALER_AI_CAPEX
MRVL | Marvell Technology | MACRO:HYPERSCALER_AI_CAPEX
ARM | Arm Holdings | MACRO:HYPERSCALER_AI_CAPEX
QCOM | Qualcomm Incorporated | MACRO:SEMI_WAFER_FAB_CAPEX
MU | Micron Technology | MACRO:HYPERSCALER_AI_CAPEX
```

**Foundry & Semi Equipment** (7)

```text
TSM | Taiwan Semiconductor Manufacturing | MACRO:SEMI_WAFER_FAB_CAPEX
KLAC | KLA Corporation | MACRO:SEMI_WAFER_FAB_CAPEX
ASML | ASML Holding | MACRO:SEMI_WAFER_FAB_CAPEX
LRCX | Lam Research | MACRO:SEMI_WAFER_FAB_CAPEX
AMAT | Applied Materials | MACRO:SEMI_WAFER_FAB_CAPEX
TER | Teradyne, Inc. | MACRO:SEMI_WAFER_FAB_CAPEX
MPWR | Monolithic Power Systems | MACRO:HYPERSCALER_AI_CAPEX
```

**Cybersecurity** (6)

```text
PANW | Palo Alto Networks | MACRO:CYBERSECURITY_ZERO_TRUST
CRWD | CrowdStrike Holdings | MACRO:CYBERSECURITY_ZERO_TRUST
FTNT | Fortinet, Inc. | MACRO:CYBERSECURITY_ZERO_TRUST
ZS | Zscaler, Inc. | MACRO:CYBERSECURITY_ZERO_TRUST
NET | Cloudflare, Inc. | MACRO:CYBERSECURITY_ZERO_TRUST
OKTA | Okta, Inc. | MACRO:CYBERSECURITY_ZERO_TRUST
```

**Enterprise AI & Cloud Software** (7)

```text
NOW | ServiceNow, Inc. | MACRO:ENTERPRISE_CLOUD_SAAS
PLTR | Palantir Technologies | MACRO:ENTERPRISE_CLOUD_SAAS
DDOG | Datadog, Inc. | MACRO:ENTERPRISE_CLOUD_SAAS
SNOW | Snowflake Inc. | MACRO:ENTERPRISE_CLOUD_SAAS
MDB | MongoDB, Inc. | MACRO:ENTERPRISE_CLOUD_SAAS
APP | AppLovin Corporation | MACRO:DIGITAL_ADS_MEDIA_GAMING
IOT | Samsara Inc. | MACRO:ENTERPRISE_CLOUD_SAAS
```

**Power & Grid Infrastructure** (13)

```text
VRT | Vertiv Holdings | MACRO:HVAC_THERMAL_CONSTRUCTION
MOD | Modine Manufacturing | MACRO:HVAC_THERMAL_CONSTRUCTION
CARR | Carrier Global | MACRO:HVAC_THERMAL_CONSTRUCTION
TT | Trane Technologies | MACRO:HVAC_THERMAL_CONSTRUCTION
FIX | Comfort Systems USA | MACRO:HVAC_THERMAL_CONSTRUCTION
EME | EMCOR Group | MACRO:HVAC_THERMAL_CONSTRUCTION
ETN | Eaton Corporation | MACRO:GRID_POWER_ELECTRIFICATION
HUBB | Hubbell Incorporated | MACRO:GRID_POWER_ELECTRIFICATION
PWR | Quanta Services | MACRO:GRID_POWER_ELECTRIFICATION
GEV | GE Vernova | MACRO:GRID_POWER_ELECTRIFICATION
CEG | Constellation Energy | MACRO:GRID_POWER_ELECTRIFICATION
VST | Vistra Corp. | MACRO:GRID_POWER_ELECTRIFICATION
FSLR | First Solar, Inc. | MACRO:GRID_POWER_ELECTRIFICATION
```

**Consumer Internet & E-Commerce** (12)

```text
AMZN | Amazon.com, Inc. | MACRO:ECOMMERCE_MOBILITY_DELIVERY
META | Meta Platforms, Inc. | MACRO:DIGITAL_ADS_MEDIA_GAMING
NFLX | Netflix, Inc. | MACRO:DIGITAL_ADS_MEDIA_GAMING
SPOT | Spotify Technology | MACRO:DIGITAL_ADS_MEDIA_GAMING
RBLX | Roblox Corporation | MACRO:DIGITAL_ADS_MEDIA_GAMING
TTD | The Trade Desk | MACRO:DIGITAL_ADS_MEDIA_GAMING
DUOL | Duolingo, Inc. | MACRO:DIGITAL_ADS_MEDIA_GAMING
SHOP | Shopify Inc. | MACRO:ECOMMERCE_MOBILITY_DELIVERY
MELI | MercadoLibre, Inc. | MACRO:ECOMMERCE_MOBILITY_DELIVERY
BKNG | Booking Holdings | MACRO:ECOMMERCE_MOBILITY_DELIVERY
UBER | Uber Technologies | MACRO:ECOMMERCE_MOBILITY_DELIVERY
DASH | DoorDash, Inc. | MACRO:ECOMMERCE_MOBILITY_DELIVERY
```

**Aerospace, Defense & Autonomous** (11)

```text
GE | GE Aerospace | MACRO:COMMERCIAL_AEROSPACE_MRO
TDG | TransDigm Group | MACRO:COMMERCIAL_AEROSPACE_MRO
HEI | HEICO Corporation | MACRO:COMMERCIAL_AEROSPACE_MRO
HWM | Howmet Aerospace | MACRO:COMMERCIAL_AEROSPACE_MRO
FTAI | FTAI Aviation | MACRO:COMMERCIAL_AEROSPACE_MRO
RKLB | Rocket Lab USA | MACRO:DEFENSE_SPACE_AUTONOMOUS
AVAV | AeroVironment, Inc. | MACRO:DEFENSE_SPACE_AUTONOMOUS
KTOS | Kratos Defense & Security Solutions | MACRO:DEFENSE_SPACE_AUTONOMOUS
AXON | Axon Enterprise | MACRO:DEFENSE_SPACE_AUTONOMOUS
LDOS | Leidos Holdings | MACRO:DEFENSE_SPACE_AUTONOMOUS
TSLA | Tesla, Inc. | MACRO:DEFENSE_SPACE_AUTONOMOUS
```

**Fintech, Payments & Digital Brokerage** (10)

```text
MA | Mastercard Incorporated | MACRO:FINTECH_PAYMENTS_CREDIT
XYZ | Block, Inc. | MACRO:FINTECH_PAYMENTS_CREDIT
FOUR | Shift4 Payments | MACRO:FINTECH_PAYMENTS_CREDIT
TOST | Toast, Inc. | MACRO:FINTECH_PAYMENTS_CREDIT
AFRM | Affirm Holdings | MACRO:FINTECH_PAYMENTS_CREDIT
SOFI | SoFi Technologies | MACRO:FINTECH_PAYMENTS_CREDIT
NU | Nu Holdings | MACRO:FINTECH_PAYMENTS_CREDIT
HOOD | Robinhood Markets | MACRO:CAPITAL_MARKETS_CRYPTO_BROKER
IBKR | Interactive Brokers Group | MACRO:CAPITAL_MARKETS_CRYPTO_BROKER
COIN | Coinbase Global | MACRO:CAPITAL_MARKETS_CRYPTO_BROKER
```

**Biopharma, MedTech & Diagnostics** (10)

```text
LLY | Eli Lilly and Company | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
VRTX | Vertex Pharmaceuticals | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
ALNY | Alnylam Pharmaceuticals | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
ISRG | Intuitive Surgical | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
BSX | Boston Scientific | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
DXCM | DexCom, Inc. | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
PODD | Insulet Corporation | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
NTRA | Natera, Inc. | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
TEM | Tempus AI, Inc. | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
DOCS | Doximity, Inc. | MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS
```

**Consumer Brands & Dining** (7)

```text
CAVA | CAVA Group, Inc. | MACRO:CONSUMER_BRANDS_DINING
WING | Wingstop Inc. | MACRO:CONSUMER_BRANDS_DINING
SHAK | Shake Shack Inc. | MACRO:CONSUMER_BRANDS_DINING
CELH | Celsius Holdings | MACRO:CONSUMER_BRANDS_DINING
DECK | Deckers Outdoor | MACRO:CONSUMER_BRANDS_DINING
ONON | On Holding AG | MACRO:CONSUMER_BRANDS_DINING
FLUT | Flutter Entertainment | MACRO:CONSUMER_BRANDS_DINING
```

**MACRO_DRIVER hubs** (14) — key order id, node_type, tradable (false), label. Each line: id | label.

```text
MACRO:HYPERSCALER_AI_CAPEX | Hyperscaler AI Compute & Optical Data-Center Capex
MACRO:SEMI_WAFER_FAB_CAPEX | Semiconductor Wafer Fab Equipment & Foundry Cycle
MACRO:GRID_POWER_ELECTRIFICATION | Electric Grid Modernization, Generation & Data-Center Power
MACRO:HVAC_THERMAL_CONSTRUCTION | Commercial HVAC, Liquid Thermal & MEP Facility Buildout
MACRO:CYBERSECURITY_ZERO_TRUST | Enterprise Zero-Trust, Cloud & Network Cybersecurity Budgets
MACRO:ENTERPRISE_CLOUD_SAAS | Enterprise Cloud Data, Observability & Workflow SaaS Spend
MACRO:DIGITAL_ADS_MEDIA_GAMING | Digital Advertising, Streaming Media & Interactive Consumer Platforms
MACRO:ECOMMERCE_MOBILITY_DELIVERY | Global E-Commerce, Ride-Hailing, Online Travel & Local Delivery
MACRO:FINTECH_PAYMENTS_CREDIT | Consumer Payments, Merchant Acquiring & Digital Lending
MACRO:CAPITAL_MARKETS_CRYPTO_BROKER | Retail/Institutional Trading Activity & Crypto Asset Liquidity
MACRO:COMMERCIAL_AEROSPACE_MRO | Commercial Aviation OEM Production & Engine Aftermarket MRO
MACRO:DEFENSE_SPACE_AUTONOMOUS | Defense Procurement, Tactical Autonomous Systems & Space Launch
MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS | Biopharma Therapeutics, Surgical Robotics & Precision MedTech
MACRO:CONSUMER_BRANDS_DINING | Fast-Casual Dining, Athletic Footwear & Discretionary Consumer Spend
```

**ANCHOR_BELLWETHER hubs** (6) — key order id, node_type, tradable (false), label. Each line: id | label.

```text
ANCHOR:MSFT | Microsoft / Azure Hyperscaler
ANCHOR:GOOGL | Alphabet / Google Cloud & Ads
ANCHOR:AAPL | Apple Mobile & Silicon Ecosystem
ANCHOR:BA | Boeing Commercial Airframe OEM
ANCHOR:US_DOD | U.S. Department of Defense Procurement
ANCHOR:VISA | Visa Global Card Network
```

### Edges (213 total, in file order)

Compact form: SRC->TGT:R[@valid_from], where R is D = EXPOSED_TO_DRIVER, S = SUPPLIES_TO, C = COMPETES_WITH. [@valid_from] is omitted when valid_from is 2015-01-01. Every edge has valid_to null. Default weights: D = 1.0, S = 0.8, C = 0.7. Edge key order: source, target, relation, weight, valid_from, valid_to, note.

The compact list alone does not carry weight exceptions or note, so the table after it completes the record. Line i of the weight/note table belongs to edge i of the compact list.

```text
ANET->MACRO:HYPERSCALER_AI_CAPEX:D
CRDO->MACRO:HYPERSCALER_AI_CAPEX:D
CIEN->MACRO:HYPERSCALER_AI_CAPEX:D
COHR->MACRO:HYPERSCALER_AI_CAPEX:D
LITE->MACRO:HYPERSCALER_AI_CAPEX:D
CLS->MACRO:HYPERSCALER_AI_CAPEX:D
AVGO->MACRO:HYPERSCALER_AI_CAPEX:D
NVDA->MACRO:HYPERSCALER_AI_CAPEX:D
AMD->MACRO:HYPERSCALER_AI_CAPEX:D
MRVL->MACRO:HYPERSCALER_AI_CAPEX:D
ARM->MACRO:HYPERSCALER_AI_CAPEX:D
QCOM->MACRO:SEMI_WAFER_FAB_CAPEX:D
MU->MACRO:HYPERSCALER_AI_CAPEX:D
TSM->MACRO:SEMI_WAFER_FAB_CAPEX:D
KLAC->MACRO:SEMI_WAFER_FAB_CAPEX:D
ASML->MACRO:SEMI_WAFER_FAB_CAPEX:D
LRCX->MACRO:SEMI_WAFER_FAB_CAPEX:D
AMAT->MACRO:SEMI_WAFER_FAB_CAPEX:D
TER->MACRO:SEMI_WAFER_FAB_CAPEX:D
MPWR->MACRO:HYPERSCALER_AI_CAPEX:D
PANW->MACRO:CYBERSECURITY_ZERO_TRUST:D
CRWD->MACRO:CYBERSECURITY_ZERO_TRUST:D
FTNT->MACRO:CYBERSECURITY_ZERO_TRUST:D
ZS->MACRO:CYBERSECURITY_ZERO_TRUST:D
NET->MACRO:CYBERSECURITY_ZERO_TRUST:D
OKTA->MACRO:CYBERSECURITY_ZERO_TRUST:D
NOW->MACRO:ENTERPRISE_CLOUD_SAAS:D
PLTR->MACRO:ENTERPRISE_CLOUD_SAAS:D
DDOG->MACRO:ENTERPRISE_CLOUD_SAAS:D
SNOW->MACRO:ENTERPRISE_CLOUD_SAAS:D
MDB->MACRO:ENTERPRISE_CLOUD_SAAS:D
APP->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
IOT->MACRO:ENTERPRISE_CLOUD_SAAS:D
VRT->MACRO:HVAC_THERMAL_CONSTRUCTION:D
MOD->MACRO:HVAC_THERMAL_CONSTRUCTION:D
CARR->MACRO:HVAC_THERMAL_CONSTRUCTION:D
TT->MACRO:HVAC_THERMAL_CONSTRUCTION:D
FIX->MACRO:HVAC_THERMAL_CONSTRUCTION:D
EME->MACRO:HVAC_THERMAL_CONSTRUCTION:D
ETN->MACRO:GRID_POWER_ELECTRIFICATION:D
HUBB->MACRO:GRID_POWER_ELECTRIFICATION:D
PWR->MACRO:GRID_POWER_ELECTRIFICATION:D
GEV->MACRO:GRID_POWER_ELECTRIFICATION:D
CEG->MACRO:GRID_POWER_ELECTRIFICATION:D
VST->MACRO:GRID_POWER_ELECTRIFICATION:D
FSLR->MACRO:GRID_POWER_ELECTRIFICATION:D
AMZN->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
META->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
NFLX->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
SPOT->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
RBLX->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
TTD->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
DUOL->MACRO:DIGITAL_ADS_MEDIA_GAMING:D
SHOP->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
MELI->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
BKNG->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
UBER->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
DASH->MACRO:ECOMMERCE_MOBILITY_DELIVERY:D
GE->MACRO:COMMERCIAL_AEROSPACE_MRO:D
TDG->MACRO:COMMERCIAL_AEROSPACE_MRO:D
HEI->MACRO:COMMERCIAL_AEROSPACE_MRO:D
HWM->MACRO:COMMERCIAL_AEROSPACE_MRO:D
FTAI->MACRO:COMMERCIAL_AEROSPACE_MRO:D
RKLB->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
AVAV->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
KTOS->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
AXON->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
LDOS->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
TSLA->MACRO:DEFENSE_SPACE_AUTONOMOUS:D
MA->MACRO:FINTECH_PAYMENTS_CREDIT:D
XYZ->MACRO:FINTECH_PAYMENTS_CREDIT:D
FOUR->MACRO:FINTECH_PAYMENTS_CREDIT:D
TOST->MACRO:FINTECH_PAYMENTS_CREDIT:D
AFRM->MACRO:FINTECH_PAYMENTS_CREDIT:D
SOFI->MACRO:FINTECH_PAYMENTS_CREDIT:D
NU->MACRO:FINTECH_PAYMENTS_CREDIT:D
HOOD->MACRO:CAPITAL_MARKETS_CRYPTO_BROKER:D
IBKR->MACRO:CAPITAL_MARKETS_CRYPTO_BROKER:D
COIN->MACRO:CAPITAL_MARKETS_CRYPTO_BROKER:D
LLY->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
VRTX->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
ALNY->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
ISRG->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
BSX->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
DXCM->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
PODD->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
NTRA->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
TEM->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
DOCS->MACRO:BIOPHARMA_MEDTECH_DIAGNOSTICS:D
CAVA->MACRO:CONSUMER_BRANDS_DINING:D
WING->MACRO:CONSUMER_BRANDS_DINING:D
SHAK->MACRO:CONSUMER_BRANDS_DINING:D
CELH->MACRO:CONSUMER_BRANDS_DINING:D
DECK->MACRO:CONSUMER_BRANDS_DINING:D
ONON->MACRO:CONSUMER_BRANDS_DINING:D
FLUT->MACRO:CONSUMER_BRANDS_DINING:D
VRT->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
MOD->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
FIX->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
EME->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
ETN->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
VST->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
CEG->MACRO:HYPERSCALER_AI_CAPEX:D@2023-05-01
GEV->MACRO:HYPERSCALER_AI_CAPEX:D@2024-04-01
AMZN->MACRO:HYPERSCALER_AI_CAPEX:D@2018-01-01
META->MACRO:HYPERSCALER_AI_CAPEX:D@2023-02-01
ANCHOR:MSFT->MACRO:HYPERSCALER_AI_CAPEX:D@2019-01-01
ANCHOR:GOOGL->MACRO:HYPERSCALER_AI_CAPEX:D@2018-01-01
ASML->TSM:S
AMAT->TSM:S
LRCX->TSM:S
KLAC->TSM:S
TER->TSM:S
ASML->MU:S
LRCX->MU:S
AMAT->MU:S
KLAC->MU:S
ARM->NVDA:S@2020-01-01
ARM->AVGO:S
ARM->AMD:S
ARM->MRVL:S
ARM->QCOM:S
ARM->ANCHOR:AAPL:S
TSM->NVDA:S
TSM->AMD:S@2018-01-01
TSM->AVGO:S
TSM->MRVL:S
TSM->QCOM:S
TSM->CRDO:S@2022-01-01
TSM->ANCHOR:AAPL:S
MU->NVDA:S@2023-01-01
MU->AMD:S@2023-01-01
MPWR->NVDA:S@2020-01-01
MPWR->AMD:S@2020-01-01
COHR->NVDA:S@2023-01-01
COHR->ANET:S
LITE->ANET:S
LITE->CIEN:S
LITE->ANCHOR:GOOGL:S@2022-01-01
CLS->AVGO:S@2020-01-01
CLS->ANCHOR:GOOGL:S@2020-01-01
CRDO->AMZN:S@2022-01-01
CRDO->ANCHOR:MSFT:S@2022-01-01
ANET->META:S@2018-01-01
ANET->ANCHOR:MSFT:S@2018-01-01
NVDA->ANCHOR:MSFT:S@2018-01-01
NVDA->META:S@2018-01-01
NVDA->AMZN:S@2018-01-01
NVDA->ANCHOR:GOOGL:S@2018-01-01
AVGO->ANCHOR:GOOGL:S@2017-01-01
AVGO->META:S@2020-01-01
AVGO->ANCHOR:AAPL:S
QCOM->ANCHOR:AAPL:S
MRVL->AMZN:S@2021-01-01
PWR->CEG:S
PWR->GEV:S@2024-04-01
FSLR->PWR:S@2018-01-01
GE->ANCHOR:BA:S
HWM->GE:S@2016-11-01
HWM->ANCHOR:BA:S@2016-11-01
TDG->ANCHOR:BA:S
HEI->ANCHOR:BA:S
GE->FTAI:S@2018-01-01
PLTR->ANCHOR:US_DOD:S@2020-09-30
AVAV->ANCHOR:US_DOD:S
KTOS->ANCHOR:US_DOD:S
LDOS->ANCHOR:US_DOD:S
RKLB->ANCHOR:US_DOD:S@2021-08-25
MA->XYZ:S
MA->FOUR:S@2020-06-05
MA->TOST:S@2021-09-22
MA->AFRM:S@2021-01-13
MA->NU:S@2021-12-09
MA->SOFI:S@2021-06-01
NVDA->AMD:C
AVGO->MRVL:C@2018-01-01
COHR->LITE:C
AMAT->LRCX:C
PANW->CRWD:C@2019-06-12
PANW->FTNT:C
PANW->ZS:C@2018-03-16
ZS->NET:C@2019-09-13
CRWD->OKTA:C@2019-06-12
SNOW->MDB:C@2020-09-16
NOW->DDOG:C@2019-09-19
CARR->TT:C@2020-04-03
VRT->MOD:C@2020-02-10
FIX->EME:C
ETN->HUBB:C
CEG->VST:C@2022-01-19
META->TTD:C@2016-09-21
APP->TTD:C@2021-04-15
NFLX->SPOT:C@2018-04-03
AMZN->SHOP:C@2015-05-21
SHOP->MELI:C@2015-05-21
UBER->DASH:C@2020-12-09
TDG->HEI:C
AVAV->KTOS:C
MA->ANCHOR:VISA:C
FOUR->TOST:C@2021-09-22
XYZ->TOST:C@2021-09-22
AFRM->SOFI:C@2021-06-01
HOOD->IBKR:C@2021-07-29
HOOD->COIN:C@2021-07-29
ISRG->BSX:C
DXCM->PODD:C
NTRA->TEM:C@2024-06-14
VRTX->ALNY:C
CAVA->SHAK:C@2023-06-15
SHAK->WING:C@2015-06-12
DECK->ONON:C@2021-09-15
LLY->DXCM:C@2023-01-01
LLY->VRTX:C
```

**Weight and note per edge** (same order). Format: weight | note.

```text
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for AI Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Custom AI Silicon & Networking
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Foundry & Semi Equipment
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Cybersecurity
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Enterprise AI & Cloud Software
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Power & Grid Infrastructure
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Consumer Internet & E-Commerce
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Aerospace, Defense & Autonomous
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Fintech, Payments & Digital Brokerage
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Biopharma, MedTech & Diagnostics
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
1.0 | Primary economic driver for Consumer Brands & Dining
0.85 | AI GPU rack thermal & liquid cooling capex
0.85 | Data-center thermal cooling systems
0.85 | Data-center MEP construction backlog
0.85 | Data-center electrical contracting
0.85 | Data-center switchgear & power management
0.85 | AI data-center baseload power generation
0.85 | Nuclear PPA power for hyperscale AI clusters
0.85 | Gas turbines & grid electrification for AI load
0.85 | AWS hyperscale compute & custom silicon capex
0.85 | Meta Llama / AI cluster infrastructure capex
0.85 | Azure / OpenAI hyperscale capex
0.85 | GCP / TPU hyperscale capex
0.8 | EUV/DUV lithography systems to TSMC
0.8 | Deposition & materials engineering tools to TSMC
0.8 | Wafer etch & clean equipment to TSMC
0.8 | Process control & wafer inspection to TSMC
0.8 | Automated semiconductor test systems
0.8 | Lithography tools for DRAM/HBM fabs
0.8 | High-aspect-ratio etch tools for 3D NAND/DRAM
0.8 | Wafer fab equipment for memory manufacturing
0.8 | Metrology & inspection for memory fabs
0.8 | Grace CPU architecture licensing
0.8 | Embedded & networking CPU IP
0.8 | System controller & security processor IP
0.8 | DPU & infrastructure processor IP
0.8 | Snapdragon mobile & compute architecture IP
0.8 | Apple Silicon instruction set license
0.8 | Leading-edge wafer foundry & CoWoS packaging
0.8 | 7nm/5nm/3nm CPU & GPU wafer fabrication
0.8 | Custom AI XPU & networking switch silicon foundry
0.8 | Custom ASIC & electro-optics silicon foundry
0.8 | Mobile modem & SoC wafer foundry
0.8 | High-speed SerDes & AEC chip fabrication
0.8 | Exclusive A-series & M-series wafer foundry
0.8 | HBM3E high-bandwidth memory for AI GPUs
0.8 | HBM memory for Instinct AI accelerators
0.8 |  monolithic power management modules for GPU boards
0.8 | Server CPU/GPU power delivery ICs
0.8 | 800G/1.6T optical transceivers for AI fabrics
0.8 | High-speed optical transceivers
0.8 | EML lasers & optical transceivers
0.8 | Coherent optical components
0.8 | Datacom optical transceivers for AI clusters
0.8 | Hyperscale custom AI server & switch manufacturing
0.8 | TPU rack & networking hardware EMS
0.8 | Active Electrical Cables (AEC) for AWS clusters
0.8 | AEC interconnect cables for Azure AI racks
0.8 | Spine-leaf Ethernet AI/cloud data-center switches
0.8 | Cloud networking Ethernet switches
0.8 | Data-center AI training & inference GPUs
0.8 | AI cluster GPU infrastructure
0.8 | AWS EC2 GPU compute instances
0.8 | GCP GPU compute infrastructure
0.8 | Co-designed TPU custom AI silicon & Tomahawk switches
0.8 | MTIA custom silicon & Ethernet switching ASICs
0.8 | RF filters & wireless connectivity chips
0.8 | 5G cellular baseband modems
0.8 | AWS custom cloud silicon & optical DSPs
0.8 | High-voltage transmission & utility grid EPC
0.8 | Grid interconnection & renewable EPC
0.8 | Utility-scale thin-film solar modules for EPC projects
0.8 | LEAP & GE9X commercial aircraft turbofan engines
0.8 | Investment-cast superalloy turbine airfoils
0.8 | Aerospace titanium fasteners & structural castings
0.8 | Proprietary aircraft actuation & cockpit components
0.8 | FAA-approved PMA replacement aerospace parts
0.8 | CFM56 / V2500 commercial engine aftermarket ecosystem
0.8 | Gotham/Maven defense AI decision platforms
0.8 | Loitering munitions & tactical UAS systems
0.8 | Unmanned tactical target & combat drones
0.8 | Defense C4ISR, cyber & IT systems integration
0.8 | National security small-launch & space systems
0.8 | Card network rails for Cash App & Square
0.8 | Hospitality & commerce card network settlement
0.8 | Restaurant POS card processing network
0.8 | Affirm Card & BNPL virtual card rails
0.8 | Primary credit/debit card network partner in LatAm
0.8 | Galileo / SoFi card issuing network rails
0.7 | Data-center & discrete GPU rivalry
0.7 | Custom AI XPU ASIC & switching silicon competition
0.7 | Optical transceiver & laser component peers
0.7 | Wafer fab deposition & etch equipment peers
0.7 | Enterprise XDR & cloud security platform competition
0.7 | Next-gen firewall & SASE network security competition
0.7 | Zero-trust network access (ZTNA) competition
0.7 | Zero-trust & cloud edge security competition
0.7 | Identity & endpoint threat protection overlap
0.7 | Cloud data platform workload competition
0.7 | ITOM, AIOps & enterprise observability overlap
0.7 | Commercial HVAC & data-center chiller competition
0.7 | Data-center thermal management competition
0.7 | Commercial/industrial MEP specialty contracting peers
0.7 | Grid electrical distribution equipment peers
0.7 | Competitive merchant nuclear/gas power generation
0.7 | Digital & CTV advertising budget competition
0.7 | Programmatic performance ad-tech competition
0.7 | Consumer subscription streaming media peers
0.7 | Merchant e-commerce & fulfillment ecosystem competition
0.7 | Digital commerce & merchant checkout platforms
0.7 | On-demand local food & grocery delivery competition
0.7 | High-margin aerospace aftermarket component peers
0.7 | Tactical unmanned defense drone competition
0.7 | Global card payment network duopoly
0.7 | Restaurant & hospitality POS acquiring competition
0.7 | SMB & restaurant POS ecosystem competition
0.7 | Consumer fintech lending competition
0.7 | Active retail brokerage & options trading competition
0.7 | Retail spot crypto trading competition
0.7 | Minimally invasive surgical & medtech hospital budgets
0.7 | CGM & automated insulin delivery diabetes ecosystem
0.7 | Oncology molecular diagnostics & genomic testing peers
0.7 | Specialty genetic & rare-disease biopharma peers
0.7 | Fast-casual urban restaurant growth peers
0.7 | Fast-casual dining concepts
0.7 | Premium performance running footwear (HOKA vs On)
0.65 | GLP-1 obesity/diabetes therapy read-through & metabolic care overlap
0.6 | Large-cap commercial biopharma institutional allocation peers
```

Canonical SHA-256 of engine/economic_graph.json: 75ab20cbdcb032017464915131d2f68d588fbc2bf80db447c6d4ebf949d5c163
<!-- GRAPH_INVENTORY_END -->

---

## 5. Python Modules — Contracts, Formulas, CLI

Path resolution is not identical across modules. `gate2_daily_scan.py`, `gate2_auto_decider.py`, `render_telegram_cards.py`, and `export_homework_snapshot.py` set `BASE_DIR = Path(__file__).resolve().parent`. `vm_health_probe.py` sets `DEFAULT_BASE = Path(__file__).resolve().parent`. `gate1_ab_backtest.py` does **not** define `BASE_DIR`; its default paths are relative filenames (`economic_graph.json`, `book_b_96_stocks_daily_10y_listed_only_cleaned.csv`, `book_b_regime_benchmarks_daily.csv`) resolved from the process working directory. `gate3_readiness_service.py` also has no `BASE_DIR`; it reads `--state-json` or uses a built-in Day-2 baseline. Runtime `state/` and `data/` are never committed.

### 5.1 `engine/gate1_ab_backtest.py`

Public types:
* `@dataclass(frozen=True) SlotDecision`: `candidate`, `as_of_date`, `allowed`, `slot_tier` (`BASE_1_4`, `ORTHOGONAL_5_6`, or `BLOCKED`), `reason_code`, `min_hops_to_holdings`, `closest_holding`, `violated_hub_or_peer`, `active_holdings_checked`. `to_json_dict()` replaces infinite hops with `"INF"`.
* `class EconomicGraphGuard`: `__init__(graph_path, base_slots=4, max_expanded_slots=6, max_per_chain=2, strictly_greater_than_hops=2, max_expanded_gross_exposure=0.90, count_trimmed_in_chain_cap=True)`. Requires exactly 96 tradable nodes and rejects edges that reference unknown nodes. Methods: `_bucket_index_for_date(as_of_date)`, `get_graph_asof(as_of_date)`, `_adjacent_hubs(g, ticker)`, `shortest_distance(g, ticker_a, ticker_b)`, `evaluate_candidate(candidate, open_holdings, untrimmed_open_count, projected_gross_exposure, as_of_date, untrimmed_holdings=None)`, `get_1hop_context(ticker, as_of_date)`.
* `@dataclass BacktestConfig`: `initial_capital=50000.0`, `one_way_cost_bps=15.0`, `cash_sweep_yield_annual=0.03`, `cash_sweep_buffer_pct=0.30`, `risk_per_trade_pct=0.0075`, `max_single_position_pct=0.15`, `min_stop_pct=0.02`, `max_stop_pct=0.08`, `atr_stop_mult=2.2`, `trim_gain_pct=0.09`, `start_date="2017-01-01"`, `oos_start_date="2022-01-01"`, `gate1_max_oos_dd_cap_pct=16.5`.

Functions: `load_and_prepare_market_data(stocks_csv, bench_csv)`, `simulate_variant(data, cfg, variant_mode, graph_guard=None)`, `compute_window_metrics(eq_df, trades_df, window_start=None, window_end=None)`, `run_ab_study(data, graph_guard, cfg, out_dir=None)`, `_build_synthetic_market_data(tickers)`, `parse_args(argv=None)`, `main(argv=None)`.

Indicators (`Volume < 1000` becomes NaN):
* `ema20 = close.ewm(span=20, adjust=False, min_periods=20).mean()`
* `sma50 = close.rolling(50, min_periods=50).mean()`
* `rs20` / `rs60` = stock `pct_change(n, fill_method=None)` minus QQQ `pct_change(n, fill_method=None)`
* true range = `max(H-L, |H-prevC|, |L-prevC|)`; `atr14` = 14-day rolling mean, `min_periods=14`
* `low3 = low.rolling(3, min_periods=1).min()`
* pullback `pb_signal`: `(sma50 > sma50.shift(5)) & (ema20 > sma50*0.98) & (low3 <= ema20*1.02) & (low3 >= ema20*0.97) & (close > ema20) & (close > high.shift(1))`
* QQQ SMA50: `qqq.rolling(50, min_periods=50).mean()`. Regime green iff QQQ SMA50 is not NaN and `QQQ_close >= 0.99 * QQQ_SMA50`.

Point-in-time graph: undirected `nx.Graph`. An edge is active when `(valid_from or 1900-01-01) <= as_of_date <= (valid_to or 9999-12-31)`. Graphs are cached by the bucket of edge-change dates.

Graph guard order:
1. Candidate already held: `BLOCKED` / `ALREADY_HELD`.
2. `untrimmed_open_count >= 6`: `BLOCKED` / `MAX_EXPANDED_SLOTS_FULL`.
3. Rule A shared hub: if any 1-hop `MACRO_DRIVER` or `ANCHOR_BELLWETHER` of the candidate is already shared by `max_per_chain` (2) reference holdings, `RULE_A_SHARED_HUB_CAP`. Reference holdings are all open holdings when `count_trimmed_in_chain_cap` is true; otherwise the untrimmed holdings.
4. Rule A direct edge: if the candidate has a direct edge to at least 2 reference holdings, `RULE_A_DIRECT_EDGE_CAP`.
5. If `untrimmed_open_count < 4`: allow `BASE_1_4` / `ALLOWED_BASE_SLOT`.
6. Rule B exposure: if `projected_gross_exposure > 0.90 + 1e-9`, `RULE_B_GROSS_EXPOSURE_CAP`.
7. Rule B distance: if minimum shortest-path hops to any open holding is `<= 2`, `RULE_B_INSUFFICIENT_ORTHOGONALITY`.
8. Otherwise allow `ORTHOGONAL_5_6` / `ALLOWED_ORTHOGONAL_SLOT_5_6`.

Simulation is `T-close signal -> T+1-open execution`. One-way cost = `one_way_cost_bps / 10000`.
* Sells at next open: fill `open * (1 - cost)`, falling back to close if open is missing. `TRIM` sells `qty // 2` only if not already trimmed and `qty >= 2`, then raises stop to `max(stop, cost)`. Otherwise the position is closed. `net_pnl = total_proceeds - initial_outlay`.
* Buys at next open: fill `open * (1 + cost)`. Skip if open is missing or non-positive. Stop distance `raw_dist = (px - stop_ref) / px` if `px > stop_ref`, else `0.03`, then clamp to `[0.02, 0.08]`. `stop_px = px * (1 - dist_pct)`.
* Cash reserve: `10%` of open NLV for `ORTHOGONAL_5_6`, or for `V1_1_NAIVE_6SLOT` when `len(positions) >= 4`; otherwise `2%`.
* Whole-share size: `risk_sh = floor(nlv_open * 0.0075 / (px - stop_px))`, `cap_sh = floor(nlv_open * 0.15 / px)`, `cash_sh = floor(max(0, cash - nlv_open * min_cash_pct) / px)`, `qty = min(...)`. Enter only if `qty >= 1`.
* Cash sweep: `sweep_principal = max(0, cash - nlv_open * 0.30)`; `cash += sweep_principal * (0.03 / 252)`.
* EOD exits, staged for next open. Untrimmed: exit if `close < stop` or `close < sma50`; else trim if `close >= cost * 1.09`. Trimmed: exit if `close < stop` or `close < ema20`.
* Weekly Top-12 on the last trading day of each `W-FRI` period, and on the first simulated day if Top-12 is empty: `comp_score = 0.55 * rs20.rank(pct=True) + 0.45 * rs60.rank(pct=True)`, eligible if `close >= 0.97 * sma50`, take `nlargest(12)`.
* New entries only when regime is green. Candidates are Top-12 names not held with a pullback signal and finite close, ATR, and RS20. `stop_ref = close - 2.2 * atr14`. Sort by RS20 descending.

Variants:
* `V1_BASELINE_4SLOT` (label `V1_Baseline_4Slot`): fill `max(0, 4 - untrimmed)` slots, tier `BASE_1_4`, no graph.
* `V1_1_NAIVE_6SLOT` (label `V1_1_Naive_6Slot_NoGraph`): fill `max(0, 6 - untrimmed)` slots. Tier `BASE_1_4` while `untrimmed + index < 4`, else `NAIVE_5_6`. No graph.
* `V1_2_GRAPH_6SLOT` (label `V1_2_Graph_Orthogonal_6Slot`): requires the graph guard. Walk candidates in RS20 order. Stop if simulated untrimmed count reaches 6. Estimated distance uses the same clamp. `est_weight = min(0.15, 0.0075 / est_dist)`. Projected exposure = current gross exposure + estimated weight. Call `evaluate_candidate` with simulated open holdings and untrimmed tickers. Accepted names are appended to the simulated sets. Rule A blocks and Rule B blocks are counted separately. Do not pre-spend unexecuted T+1 exits.

Metrics for windows `FULL_10Y`, `IN_SAMPLE` (start through the day before OOS start), and `OUT_OF_SAMPLE`:
* `n_years = len(sub) / 252`; `cagr = ((end/start) ** (1/n_years) - 1) * 100`
* annualized volatility = daily NLV return std * sqrt(252)
* Sharpe uses excess over `0.03/252`; Sortino uses downside-return std
* max drawdown = min of `(nlv / cummax - 1) * 100`; Calmar = CAGR / abs(max DD)
* win rate and profit factor from closed trades whose exit date falls in the window; infinite profit factor is stored as `99.99`

Gate-1 verdict: `PASS -> PROMOTE TO GATE 2 (ALPACA PAPER)` iff Graph V1.2 OOS CAGR > baseline 4-slot OOS CAGR and `abs(V1.2 OOS max DD) <= gate1_max_oos_dd_cap_pct`; otherwise `HOLD -> REVIEW GRAPH CAPS`.

Synthetic self-test: numpy generator seed 42, business days 2020-01-02 through 2024-12-31, synthetic start `2020-06-01`, OOS start `2023-01-01`, all 96 tradable tickers, no output directory.

CLI flags:

| Flag | Type | Default |
| :--- | :--- | :--- |
| `--graph` | str | `economic_graph.json` |
| `--stocks-csv` | str | `book_b_96_stocks_daily_10y_listed_only_cleaned.csv` |
| `--bench-csv` | str | `book_b_regime_benchmarks_daily.csv` |
| `--start-date` | str | `2017-01-01` |
| `--oos-start` | str | `2022-01-01` |
| `--initial-capital` | float | `50000.0` |
| `--cost-bps` | float | `15.0` |
| `--max-oos-dd-cap` | float | `16.5` |
| `--out-dir` | str | empty string |
| `--cli-check` | flag | false |
| `--as-of` | str | `2026-12-22` |
| `--candidate` | str | empty string |
| `--holdings` | str | empty string, comma-separated |
| `--untrimmed-count` | int | `0` |
| `--projected-exposure` | float | `0.0` |
| `--synthetic-self-test` | flag | false |

`--cli-check` requires `--candidate` and prints JSON with `decision` and `neighbor_context_for_tavily`. If `--out-dir` is set, write `gate1_ab_summary.csv`, `gate1_daily_equity_curves.csv`, and `gate1_v12_trade_log.csv`.

### 5.2 `engine/gate2_daily_scan.py`

Constants: `BASE_DIR` = module directory; `DATA_DIR = BASE_DIR / "data"`; `STATE_DIR = BASE_DIR / "state"`; `ENV_PATH = BASE_DIR / ".env"`; `GRAPH_PATH = BASE_DIR / "economic_graph.json"`; stocks CSV `book_b_96_stocks_daily_10y_listed_only_cleaned.csv`; benchmarks CSV `book_b_regime_benchmarks_daily.csv`; `BENCH_TICKERS = ("SPY", "QQQ", "IWM", "SMH")`; `PAPER_HOST = "paper-api.alpaca.markets"`; `ET = America/New_York`.

Functions: `load_dotenv`, `atomic_write_json`, `atomic_write_csv`, NYSE calendar helpers, `ensure_state_csvs`, `fetch_alpaca_daily_bars`, `sync_state_csv`, `fetch_broker_state`, `reconcile_positions`, `compute_top12_leaders`, `evaluate_signals`, `parse_args`, `main`.

Calendar:
* Holidays: observed New Year's Day, 3rd Monday of January, 3rd Monday of February, Good Friday (Easter Sunday minus 2 days, Anonymous Gregorian algorithm), last Monday of May, observed July 4, 1st Monday of September, 4th Thursday of November, observed December 25. Juneteenth observed from 2022. If next January 1 is Saturday, December 31 is a holiday. Saturday holiday observed Friday; Sunday holiday observed Monday.
* Early close: December 24 if it is a trading day; the day after Thanksgiving; July 3 when July 4 is Tuesday through Friday.
* Latest completed close: if today is a trading day and ET time is at or after 16:00, or 13:00 on an early close, use today; otherwise walk back to the previous trading day.
* `W-FRI` period end: the date is a trading day and no later trading day exists before that week's Friday.

Bar sync:
* If state CSVs are missing, copy them from `data/`. `data/` stays read-only.
* Fetch the data API `/v2/stocks/bars` using `ALPACA_DATA_URL`, with `timeframe=1Day`, `adjustment=split`, `limit=10000`, chunks of 50 symbols, pagination via `next_page_token`. Try `feed=sip`, and on HTTP 403 or 422 fall back to `feed=iex`.
* Append only dates after the CSV max date through the effective as-of date. Stocks rows include `row_id = YYYYMMDD_TICKER`. Deduplicate on `Date, ticker`, keep last, sort, atomic write.
* `--skip-sync` leaves state CSVs unchanged.

Broker lock in `fetch_broker_state`, before any request: parse `ALPACA_PAPER_URL` and refuse unless the scheme is `https` and the hostname is exactly `paper-api.alpaca.markets`. This check is unconditional.
Then GET `/v2/account` and `/v2/positions`. Account guard: `expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()`; enforce equality only when non-empty and not starting with `YOUR_` or `REPLACE_`.

Reconciliation: SGOV is excluded from equity positions. `liquid_cash = settled cash + SGOV market value`. `nlv_close = liquid_cash + equity market value at the as-of close`. Missing stop uses ATR distance `2.2 * atr / avg_entry`, or 3% if ATR is missing, clamped to `[2%, 8%]`, stored in `state/positions_meta.json`.

Top-12 uses the latest completed `W-FRI` rebalance date on or before the as-of date, same composite formula as Gate 1, and writes `state/top12_state.json`.

Signal evaluation:
* Untrimmed exit if close < active stop or close < SMA50. Untrimmed trim if close >= cost * 1.09 and qty >= 2; trim qty = qty // 2; post-trim stop = max(stop, cost). Trimmed exit if close < active stop or close < EMA20.
* Entries only if regime green. Same candidate ranking and graph guard as Gate 1 V1.2. Stop is computed from the signal close, not the next open: `stop_px = round(close * (1 - est_dist), 2)`. The scanner stages a reference close; the later order path submits a whole-share `DAY` `LIMIT` at that reference close. Sizing uses close and the unrounded stop distance, with 10% cash reserve for `ORTHOGONAL_5_6` and 2% otherwise. If staged qty < 1, block with `ZERO_STAGED_SHARES`.
* SGOV funding: required cash = staged buy notional * 1.01. If settled cash is short and SGOV is held, sell `min(held, ceil(shortfall / sgov_price))`.
* Risk tiers `GREEN` / `YELLOW` / `RED` are not assigned by this scanner. They are applied later by the read-only Ollama classifier in workflow 1 and consumed by the 14:00 decider.

CLI: `--as-of` str default None, meaning the latest completed US close; a later date is clamped. `--skip-sync` flag. `--json` flag.

Output JSON keys: `as_of`, `requested_as_of`, `top12_rebalance_date`, `is_rebalance_day`, `regime`, `sync_summary`, `portfolio_state`, `open_positions`, `top12_leaders`, `staged_signals`, `blocked_candidates`, `sgov_funding`.
State files written: state copies of the two CSVs, `state/positions_meta.json`, `state/top12_state.json`.
### 5.3 `engine/gate2_auto_decider.py`

Constants: `BROKER_MODE="paper_only"`, `DECISION_ACTOR="AUTO_2PM_FALLBACK"`, `DD_GUARD_ABS_PCT=6.0`, `MAX_STOP_PCT=0.0801`, `MAX_RISK_FRACTION_OF_NLV=0.0076`, `GREEN_MIN_COMP=0.80`, `YELLOW_MIN_COMP=0.88`, `YELLOW_MAX_STOP_PCT=0.065`, `TRIM_TARGET_PCT=0.09`, `RR_NORMALIZER=2.25`, `ORTHOGONAL_BONUS=0.15`, `DEFAULT_MAX_APPROVALS=2`.

Reason codes: `AUTO_REJECTED_2PM_RED_OR_EARNINGS`, `AUTO_REJECTED_2PM_DRAWDOWN_GUARD`, `AUTO_REJECTED_2PM_RISK_BUDGET_GUARD`, `AUTO_APPROVED_2PM_GREEN_POSITIVE_EV`, `AUTO_REJECTED_2PM_LOW_COMP_SCORE`, `AUTO_APPROVED_2PM_YELLOW_HIGH_RR`, `AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD`, `AUTO_REJECTED_2PM_DAILY_CLUSTER_CAP`, `AUTO_REJECTED_2PM_INVALID_CANDIDATE`.

Input may be a bare list, or an object with `candidates`, `pending_orders`, or a single `ticker`. Field aliases: `order_id|signal_id`, `ref_close|limit_px|limit_price`, `stop_px|stop_ref|stop_price`, `risk_tier|risk_badge|badge`, `comp_score|composite_score`. A composite score above 1 and at most 100 is divided by 100. Risk tier text containing GREEN, YELLOW, or RED is normalized to that tier.

Decision order:
1. Missing ticker, non-BUY action, or missing comp score: invalid candidate.
2. RED or `earnings_within_5d`: red/earnings veto.
3. `abs(max_paper_dd_pct) >= 6.0` or `ops_error_count > 0`: drawdown guard.
4. `qty <= 0`, `ref_close <= 0`, missing or invalid stop, `stop_pct <= 0` or `> 0.0801`, missing NLV, or `(ref_close - stop_px) * qty > 0.0076 * NLV`: risk budget guard.
5. GREEN approves iff `comp_score >= 0.80`.
6. YELLOW approves iff `comp_score >= 0.88`, `stop_pct <= 0.065`, and tail verdict is `LOW_DOWNSIDE_TAIL`. A top-level tail verdict applies when the candidate has none.

`stop_pct = (ref_close - stop_px) / ref_close`. `rr_trim = 0.09 / stop_pct`.
`ev_score = round(0.50*comp + 0.35*min(1.0, rr_trim/2.25) + (0.15 if slot_tier == "ORTHOGONAL_5_6" else 0), 4)`.
Eligible approvals sort by `(-ev_score, -comp_score, ticker, input_index)`. Approvals beyond `max_approvals` become cluster-cap rejects. qty, limit, and stop are preserved.

NLV precedence: CLI `--nlv`, payload `nlv` or `nlv_close`, then last readiness `daily_nlvs`. Drawdown precedence: payload, Gate-3 metrics from state, peak-to-trough of state NLVs, else 0.

CLI: `--candidates-json` str default None (omit or `-` reads stdin), `--readiness-state` default `state/gate2_readiness_state.json`, `--nlv` float default None, `--max-approvals` int default None (then payload or 2), `--compact` flag.
Output: `broker_mode`, `decision_actor`, `dry_run`, `target_us_open_date`, `guard_context`, `summary`, `decisions`, `approved`, `rejected`. Invalid input prints an error object and exits 2. The module never places orders and never writes state.

### 5.4 `engine/gate3_readiness_service.py`

`Gate3Thresholds`: `min_trading_days=63`, `min_closed_trades=20`, `min_orthogonal_trades=6`, `min_profit_factor=1.20`, `max_mean_slippage_bps=15.0`, `max_drawdown_cap_pct=8.0`, `max_ops_errors=0`.

`evaluate_gate3_readiness(as_of_date, daily_nlvs, closed_trades, fill_slippages_bps, ops_error_count=0, cfg=Gate3Thresholds())`:
* `trading_days = max(0, len(daily_nlvs) - 1)`. Day-0 baseline must be positive.
* `net_return_pct = (current/start - 1) * 100`. Worst drawdown is peak-to-trough over the NLV series.
* Orthogonal count is closed trades with `slot_tier == "ORTHOGONAL_5_6"`.
* Profit factor = gross wins / abs(gross losses). No trades: null. No losses and positive wins: 99.99.
* Mean slippage is the mean of recorded fill slippages, or null.
* G3_1 days >= 63. G3_2 closed trades >= 20. G3_3 orthogonal >= 6. G3_4 net return > 0 and PF >= 1.20. G3_5 mean slippage <= 15 and at least 20 fills. G3_6 abs(drawdown) <= 8 and ops errors <= 0.
* Circuit breaker if abs(drawdown) > 8 or ops errors > 0.
* Score = `0.25*min(1, days/63) + 0.25*min(1, trades/20) + 0.15*min(1, ortho/6) + (0.15 if G3_4) + (0.10 if G3_5) + (0.10 if G3_6)`, then `round(score*100, 1)`.
* Verdict: `HOLD_PAPER_CIRCUIT_BREAKER`, else `READY_FOR_HUMAN_GATE3_REVIEW` if all six pass, else `ACCUMULATING_GATE2_EVIDENCE`.

Other functions: `render_deterministic_fallback_brief(scorecard)`, `generate_ollama_readiness_brief(scorecard, api_key=None, model=None, api_url=None, timeout_sec=25)`, `send_telegram_briefing(text)`, `main()`.

CLI: `--state-json` str, `--demo-day2` flag (accepted; the built-in baseline is the Day-2 sample when no state file is given), `--call-ollama` flag, `--send-telegram` flag.
Default baseline: as-of `2026-12-24`, NLVs `[31931.75, 31942.85, 31945.07]`, no trades, no fills, 0 ops errors.
Output: `scorecard`, `daily_briefing` (`source`, `briefing`), `telegram_sent`. Without an Ollama key, briefing source is `deterministic_fallback`. If `OLLAMA_MODEL` is unset, the code default is `gpt-oss:120b`.

### 5.5 `engine/render_telegram_cards.py`

Constants: `PAPER_HOST="paper-api.alpaca.markets"`, `HKD_PER_USD=7.80`, `MAX_SLOTS=6`, `DD_CAP_PCT=8.0`, `TARGET_GAIN=0.09`, `FUNDING_BUFFER=1.01`, `RR_NORMALIZER=2.25`, `ORTHOGONAL_BONUS=0.15`, canvas `1280x920`.
Gate-1 display baselines: CAGR 14.91, daily drift 0.0552, daily range 0.938, max DD -16.45, slippage cap 15.0, average invested 38.57, profit factor 1.61, win rate 48.75. The displayed normal band uses `0.94 * sqrt(days)`.
Colors: bg `#0F172A`, card `#1E293B`, card2 `#172033`, border `#334155`, text `#F8FAFC`, muted `#94A3B8`, green `#10B981`, green2 `#22C55E`, amber `#F59E0B`, red `#EF4444`, sky `#38BDF8`.
Matplotlib mathtext is disabled (`text.parse_math = False`) so dollar signs stay literal.

Broker read is GET-only. If `ALPACA_PAPER_URL` is missing or does not contain `paper-api.alpaca.markets`, the broker read is skipped. Account guard matches invariant 2.

Morning/status layout, 1280x920:
* Header with title, settlement subtitle, and pills `PAPER ONLY` plus QQQ regime. Status mode adds `LIVE STATUS` and a live HKT timestamp.
* Four hero cards at y=100, height 160, gap 16, left margin 28: Total Account NLV (USD and HKD at 7.80), Cumulative Net P&L, Real-Trade Readiness, 12:30 HKT Queued.
* Left panel: Gate-3 readiness gauge and six gate rows.
* Right top: allocation mix, or open equity holdings when equities are open.
* Right bottom: Top-6 weekly leaders watchlist.
* Bottom comparison panel at x=28, y=708, width 1224, height 192, with the five plain-English rows.

Lunch layout:
* Left card at (28, 276), 640x318: 60-day close / EMA20 / SMA50 chart with right-hand price pills separated by `solve_label_positions`.
* Right card: Before vs. After impact, plus the compact five-row comparison.
* Bottom strip: AI Risk Coach, pullback reason, catalyst check, and coach action badge.

Caption rules: allowed tags `b`, `i`, `code`; max 650 characters in the renderer validator; strip snake_case, ALL_CAPS enums, and CJK. stdout JSON: `png_path`, `width`, `height`, `mode`, `html_caption`, `caption_length`, `account_source`, and `parity` when present. Errors exit 2.

CLI: `--mode` required, choices `morning_dashboard`, `status_dashboard`, `lunch_decision`; `--out-png` default `/tmp/bookb_morning.png`, `/tmp/bookb_status.png`, or `/tmp/bookb_decision_<TICKER>.png`; `--input-json` path or `-`; `--skip-broker` flag; `--ticker`, `--qty` float, `--ref-close` float, `--stop-px` float, `--risk-tier`, `--comp-score` float, `--slot-tier`, `--target-us-open-date`.

### 5.6 `engine/export_homework_snapshot.py`

Constants: `PAPER_HOST="paper-api.alpaca.markets"`, `BROKER_MODE="paper_only"`, window `2026-12-23` through `2027-01-07`, holiday `2027-01-01`, `TARGET_SESSIONS=10`, `BASELINE_NLV=31931.75`, `SLIPPAGE_BUDGET_BPS=15.0`, `SGOV_FALLBACK_ANNUAL=0.0435`, same Gate-1 baselines as the renderer.

Broker GET refuses unless the paper host string is present, then applies the optional account guard.

Sections:
1. Finalized sessions in the window, holiday-skip proof for 2027-01-01, daily NLV versus QQQ and SGOV baselines, peak-to-trough drawdown.
2. Weekly Top-12 rotation, 2026-12-24 versus 2026-12-31.
3. Signal/order/position table by decision actor, risk tier, and slot tier, with slippage versus 15 bps and realized plus unrealized P&L.
4. Gate-3 scorecard via `evaluate_gate3_readiness`.
Plus `live_vs_gate1_parity`.

JSON snapshot keys: `report` (`BOOK_B_JAN8_HOMEWORK_SNAPSHOT`), `generated_at_utc`, `generated_at_hkt`, `broker_mode`, `readiness_as_of_date`, `inputs`, `broker`, `section_1_sessions_and_baselines`, `section_2_top12_rotation`, `section_3_signals_orders_positions`, `section_4_gate3_scorecard`, `live_vs_gate1_parity`.
Markdown headings: the five-row comparison heading, then sections 1 through 4.
Default outputs: `state/jan8_homework_snapshot.json` and `state/jan8_homework_summary.md`.

CLI: `--readiness-state` default state readiness JSON, `--top12-state` default state Top-12 JSON, `--sheet-json` path or `-`, `--out-json`, `--out-md`, `--skip-broker`, `--print-md`, `--json`, `--today` YYYY-MM-DD ET override.

### 5.7 `engine/vm_health_probe.py`

Constants: `DEFAULT_BASE` = module directory; data CSVs are the 96-stock file, `book_b_cash_sweep_etfs_daily.csv`, and the benchmarks file; venv modules `numpy`, `pandas`, `matplotlib`, `PIL`, `requests`, `networkx`; log markers `ERROR`, `CRITICAL`, `Traceback`, `Exception`.

Metric computation:
* `timestamp_hkt`: now in Asia/Hong_Kong, `YYYY-MM-DD HH:MM:SS HKT`.
* `uptime_hours`: `/proc/uptime` seconds / 3600.
* CPU load: `os.getloadavg()`; `cpu_load` is the 1-minute value rounded to 2 decimals; `cpu_load_1m_5m_15m` is the three values.
* RAM and swap: `MemAvailable` and `SwapFree` from `/proc/meminfo`, kB / 1024, rounded to 1 decimal MB.
* Disk: `shutil.disk_usage("/")`; free GB and used percent.
* `venv_ok`: `base/.venv/bin/python` exists and can import the venv modules within 20 seconds.
* `data_csvs_ok`: all three data CSVs exist and are non-empty.
* Last CSV dates: last parseable `Date` in the tail of the state stocks and benchmarks CSVs.
* Ops errors: +1 if readiness state is missing; +1 for each corrupt JSON among readiness, Top-12, positions meta, and homework snapshot; +1 if Top-12 state is missing; plus log lines in `logs/*.log` containing an error marker; plus readiness `ops_error_count`; plus 1 for each missing stocks or benchmarks last date.
* Broker mode: first non-empty `broker_mode` from readiness, positions meta, or homework snapshot, else `unknown`.
* Paper trading days: readiness field, nested metrics field, length of `synced_dates`, or `len(daily_nlvs) - 1`.
* `classify`: CRITICAL if disk used > 85, RAM available < 200, ops errors > 0, broker mode != `paper_only`, venv missing, or data missing. WARN if disk used > 75 or RAM available < 350. Else HEALTHY.

CLI: `--json` flag, `--base-dir` default module directory. `--json` prints indented JSON; otherwise `key: value` lines. Always exits 0. Read-only.

---

## 6. Plain-English 5-Row Gate-1 OOS Comparison

Heading, asserted by `test_plain_english_panel_labels_and_no_jargon`:

`LIVE PAPER vs. GATE-1 BACKTEST (2022–2026 OOS, Graph V1.2, 281 Trades)`

Baseline: `+14.91%/yr`, daily drift `+0.0552%`, normal band `±0.94% * sqrt(days)`, historical OOS worst drawdown `-16.45%`, paper hard cap `-8.0%`, profit factor `1.61x`, win rate `48.75%`, about `1.1` trades/week, `61.4%` average T-Bill cash, slippage budget `15.0` bps.

Formula in `compute_parity`:

* `live_cum = (nlv_current / baseline_nlv - 1) * 100`
* `exp = ((1 + 0.0552/100) ** days - 1) * 100` when days > 0, else 0
* `band = 0.94 * sqrt(days)` when days > 0, else 0
* If `days == 0` or `live_cum` is missing: `QUIET`
* Else if `live_cum > exp + band`: `AHEAD`
* Else if `live_cum < exp - band`: `QUIET`
* Else: `ON PACE`

| Row | Live column | Benchmark column |
| :--- | :--- | :--- |
| Return Pace | Live net USD and cumulative % | `+14.91%/yr` pace and `normal band ±0.94%*sqrt(days)` |
| Win & Payoff | Live win rate and profit factor | `48.75%` win and `1.61x` profit factor |
| Drawdown Safety | Live MaxDD | `-8.0%` paper hard cap (`-16.45%` historical OOS worst) |
| Pace & Patience | Live closed-trade count, trades/week, SGOV share of NLV | `~1.1 trades/wk` and `61.4%` average T-Bill cash |
| Fill Slippage | Live average slippage and fill count | `15.0 bps (0.15%)` cost budget |

Describe the pace test only with this plain-English normal band. The renderer tests reject statistical score jargon in panel labels and captions.

The same five rows appear on the morning dashboard, the status dashboard, and in the homework markdown.

---

## 7. Pytest Suites (113 collected)

Run from `engine/`: `pytest -v`.

| Suite | Collected |
| :--- | ---: |
| `test_gate1_graph.py` | 4 |
| `test_gate2_auto_decider.py` | 45 |
| `test_gate3_readiness.py` | 4 |
| `test_render_telegram_cards.py` | 46 |
| `test_vm_health_probe.py` | 14 |
| **Total** | **113** |

On the Engine VM, with `state/` and `data/` present: **113 passed**. On a clean clone with no `state/` or `data/`, and `.env.example` copied to `.env`: **112 passed, 1 skipped, 0 failed**. The skip is `test_live_probe_json_is_healthy`, the live-VM probe check, which needs the live `state/` and `data/` directories.

### `test_gate1_graph.py` (4)
* `test_exact_96_universe_loaded`: exactly 96 tradable tickers, including NVDA, VRT, VST, LLY, GE, PANW, ZS, MA, XYZ, CAVA.
* `test_rule_a_blocks_third_ai_datacenter_position_post_2023`: on 2025-06-15, VST against holdings NVDA and VRT is blocked with `RULE_A_SHARED_HUB_CAP` on `MACRO:HYPERSCALER_AI_CAPEX`.
* `test_point_in_time_anti_time_travel_pre_2023`: on 2021-06-15, VST against NVDA and ANET is allowed as `BASE_1_4`.
* `test_rule_b_unlocks_slot_5_for_orthogonal_biopharma_and_blocks_correlated_tech`: with holdings NVDA, VRT, PANW, ZS, TSM and CRWD are blocked for slot 5, LLY unlocks slot 5, GE unlocks slot 6, and MA is blocked with `MAX_EXPANDED_SLOTS_FULL`.

### `test_gate2_auto_decider.py` (45 collected; 39 functions, with parametrized cases)
* `test_red_risk_tier_veto`, `test_red_badge_emoji_string_veto`: RED rejects with `AUTO_REJECTED_2PM_RED_OR_EARNINGS`.
* `test_earnings_within_5d_veto`, `test_earnings_within_5d_string_true_veto`: earnings within 5 sessions uses the same veto, including string true.
* `test_drawdown_guard_veto_from_payload`, `test_drawdown_guard_veto_positive_sign_abs`: drawdown guard uses absolute value.
* `test_drawdown_below_threshold_not_vetoed`: drawdown inside the guard still approves.
* `test_drawdown_computed_from_state_via_gate3`: state NLVs produce about -9.0909% and the drawdown veto.
* `test_ops_error_count_veto_payload`, `test_ops_error_count_veto_from_state_bare_list`: ops errors trigger the drawdown guard.
* `test_veto_order_red_before_drawdown`, `test_veto_order_drawdown_before_risk_budget`: veto precedence.
* `test_qty_non_positive_veto`: 2 cases, qty 0 and qty -3, risk-budget veto.
* `test_ref_close_non_positive_veto`, `test_stop_pct_above_limit_veto`, `test_stop_at_or_above_ref_veto`, `test_risk_dollars_exceed_budget_veto`: risk-budget veto.
* `test_risk_dollars_within_budget_ok`: risk inside 0.76% of NLV approves.
* `test_green_approve`, `test_green_comp_boundary_080_approve`: GREEN at or above 0.80 approves.
* `test_green_low_comp_reject`: GREEN below 0.80 is `AUTO_REJECTED_2PM_LOW_COMP_SCORE`.
* `test_yellow_approve_all_conditions`, `test_yellow_stop_boundary_0065_approve`: YELLOW approves when all conditions hold, including stop 6.5%.
* `test_yellow_reject_when_any_condition_missing`: 4 cases — elevated tail, missing tail, 7% stop, comp 0.87 — reject with `AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD`.
* `test_top_level_ollama_tail_verdict_applies`: top-level `LOW_DOWNSIDE_TAIL` approves a YELLOW candidate.
* `test_ev_score_formula_base`, `test_ev_score_orthogonal_bonus`, `test_shop_reference_numbers`: EV formula, orthogonal +0.15, SHOP reference numbers.
* `test_sort_desc_ev_and_cluster_cap`: approvals BBB and CCC; AAA hits the cluster cap; REDX stays a red veto; input order is preserved in `decisions`.
* `test_tie_break_comp_then_ticker`: equal EV breaks by comp score then ticker.
* `test_max_approvals_override`: cap override keeps only BBB.
* `test_preserves_qty_limit_stop`: qty, limit, and stop unchanged.
* `test_limit_px_alias_and_sheet_field_names`: sheet aliases map, composite 95.5 becomes 0.955, decision approves.
* `test_output_contract_header`: `paper_only`, `AUTO_2PM_FALLBACK`, dry-run flag, target date.
* `test_bare_list_uses_state_nlv`: bare list uses state NLV 31945.07.
* `test_empty_candidates`: zero candidates, empty approved and rejected.
* `test_cli_stdin_object`, `test_cli_candidates_json_file_bare_list`, `test_cli_dash_reads_stdin`: CLI input modes; compact dash output is one line.
* `test_cli_invalid_json_errors`: exit 2 and an error object.
* `test_cli_does_not_modify_state`: readiness state bytes unchanged.

### `test_gate3_readiness.py` (4)
* `test_day2_live_baseline_accumulating_evidence`: Day-2 baseline is not eligible, verdict `ACCUMULATING_GATE2_EVIDENCE`, remaining 61 days, 20 trades, 6 orthogonal, score 10.8.
* `test_full_quarter_graduation_unlocks_human_gate3_review`: full sample is eligible, verdict `READY_FOR_HUMAN_GATE3_REVIEW`, score 100.0, no blockers.
* `test_drawdown_breach_trips_circuit_breaker_even_after_63_days`: drawdown breach yields `HOLD_PAPER_CIRCUIT_BREAKER` and blocker `G3_6_dd_le_8pct_zero_ops_err`.
* `test_offline_briefing_renders_deterministic_fallback_without_key`: empty key uses `deterministic_fallback` and includes 10.8% and `2/63 days`.

### `test_render_telegram_cards.py` (46 collected)
* `test_morning_zero_equity`: morning PNG is 1280x920, caption has Morning Dashboard, 2 Candidates, and 10.8%.
* `test_morning_open_equity`: caption has `2 / 6 Stock Slots` and 2 Candidates.
* `test_morning_live_standalone_default_path`: account source is live paper or state fallback.
* `test_morning_regime_red_and_state_fallback`: caption contains QQQ Risk-Off.
* `test_lunch_variants`: 4 cases — GREEN with ample cash and no coach, GREEN with low cash and coach, YELLOW with ample cash and coach, YELLOW with low cash and no coach. Checks ticker and SGOV funding wording.
* `test_lunch_cli_flags_and_stdin_list`: CLI flags and stdin list select APP.
* `test_lunch_default_output_name_and_missing_ticker`: default `/tmp/bookb_decision_MOD.png`; missing ticker exits 2.
* `test_lunch_synthetic_ohlcv_override`: synthetic OHLCV override renders.
* `test_dollar_signs_do_not_trigger_mathtext`: mathtext off and three dollar signs remain.
* `test_label_solver_separates_close_values`, `test_label_solver_respects_bounds_and_identical_values`: label gap at least 32 and stays in bounds.
* `test_lunch_pills_do_not_overlap_for_tight_stop`: three pills do not overlap.
* `test_caption_escape_and_validation`: escaping, allowed tags, unclosed tags, disallowed tags, length 651, snake_case, CJK, and enum codes are rejected.
* `test_caption_sanitizer_removes_internal_codes`: sanitized caption has no issues.
* `test_ev_formula_matches_auto_decider`: renderer EV matches the decider.
* `test_morning_png_labels_english_only`, `test_lunch_png_labels_english_only_and_legacy_coach_fallback`: drawn labels are English.
* `test_english_coach_keys`: 4 cases for English pullback/catalyst keys and fallbacks.
* `test_top_level_english_coach_keys`: top-level English coach keys are used.
* `test_renderer_source_has_no_display_cjk`: renderer source has no display CJK.
* `test_status_dashboard_live_shape`: status PNG 1280x920, Live Status title, Return Pace, ON PACE, parity present.
* `test_status_dashboard_default_path`: default `/tmp/bookb_status.png`.
* `test_parity_return_pace_status_logic`: days, live cumulative return, expected pace, and normal band match; inside band is ON PACE; baseline CAGR 14.91 and drift 0.0552.
* `test_parity_days_zero_is_quiet`: zero days is QUIET.
* `test_parity_ahead_and_quiet_outside_band`: above band is AHEAD, below band is QUIET.
* `test_parity_invested_slippage_pf_win_and_dd`: invested percent, slippage, fills, closed trades, profit factor, win rate, drawdown, SGOV share.
* `test_plain_english_panel_labels_and_no_jargon`: five row labels and heading are present; captions contain Return Pace and ON PACE; jargon check passes.
* `test_coach_action_en_locations`: 9 cases, 3 actions by 3 locations (candidate, coach, top).
* `test_coach_action_en_rendered_and_caption_safe`: 3 cases; badge is drawn and raw action codes are absent from the caption.
* `test_export_homework_parity_block`: homework markdown contains the comparison heading and baseline figures, and the parity object has no statistical-score field.

### `test_vm_health_probe.py` (14)
* `test_live_probe_json_is_healthy`: skipped unless both `state/` and `data/` exist. Live report is HEALTHY, paper_only, venv ok, data ok, ops errors 0, timestamp ends with HKT.
* `test_classify_healthy`: disk 31, RAM 1500, no ops errors, paper_only, venv and data ok -> HEALTHY.
* `test_classify_warn_disk`: 75.1 WARN, 75.0 HEALTHY.
* `test_classify_warn_ram`: 349.9 WARN, 350.0 HEALTHY.
* `test_classify_critical_disk`: 85.1 CRITICAL, 85.0 WARN.
* `test_classify_critical_ram`: 199.9 CRITICAL, 200.0 WARN.
* `test_classify_critical_ops_errors`: one ops error is CRITICAL.
* `test_classify_critical_broker_mode`: live or unknown is CRITICAL.
* `test_classify_critical_missing_venv_or_data`: missing venv or data is CRITICAL.
* `test_base_dir_reads_state_dates_and_paper_days`: custom base reads state dates and paper trading days 2.
* `test_missing_data_csvs_are_critical`: missing data CSVs are CRITICAL.
* `test_non_paper_broker_mode_is_critical`: non-paper mode is CRITICAL.
* `test_log_error_markers_increment_ops_errors`: log markers increment ops errors and become CRITICAL.
* `test_corrupt_readiness_json_counts_as_ops_error`: corrupt readiness JSON counts as an ops error and is CRITICAL.

---

## 8. n8n Workflows and Google Sheets Schema

Four sanitized workflows, **147** nodes = 37 + 47 + 51 + 12. The combined bundle `workflows/book_b_n8n_workflows_sanitized.json` is a JSON array of the same four workflow objects, in that order.

Sanitization convention: credential ids are `REPLACE_CREDENTIAL_ID` and credential names equal the credential type; Google Sheet id is `REPLACE_WITH_GOOGLE_SHEET_ID`; Telegram chat id is `YOUR_TELEGRAM_CHAT_ID`; the Telegram bot username is `YOUR_TELEGRAM_BOT_USERNAME`; the n8n ngrok host is `REPLACE_WITH_N8N_NGROK_HOST`; `webhookId` fields are omitted. Telegram Bot API calls that edit cards use the n8n expression `$env.TELEGRAM_BOOK_B_BOT_TOKEN`.

#### Workflow 1: Book B Gate 2 — Post-Close Scan & Tiered Risk Cards (37 nodes, timezone America/New_York)

File: `workflows/01_book_b_post_close_scan_and_risk_cards.json`

Nodes in file order:

1. Schedule Regular Close (16:20 ET) (scheduleTrigger)
2. Schedule Early Close (13:20 ET Dec 24) (scheduleTrigger)
3. Manual Trigger (manualTrigger)
4. Build Scan Command (code)
5. SSH Deterministic Scan (ssh)
6. Read Current account_state!A2 (httpRequest)
7. Parse Scan & Idempotency Guard (code)
8. If Skip Holiday / Already Ran (if)
9. Log Skip to grok_activity_log (httpRequest)
10. Sync account_state & candidate_pool (httpRequest)
11. If Has Staged Signals (if)
12. Expand Staged Signals (code)
13. Tavily Earnings Search (httpRequest)
14. Tavily News Search (httpRequest)
15. Build Ollama Risk Prompt (code)
16. Ollama Cloud Risk Classifier (httpRequest)
17. Apply Deterministic Badge Floor & Format Card (code)
18. Append to daily_orders (httpRequest)
19. Log Signals to grok_activity_log (httpRequest)
20. Gate 3: Read Sheet State (httpRequest)
21. Gate 3: Read Existing Readiness State (ssh)
22. Gate 3: Build Idempotent State JSON (code)
23. Gate 3: Atomic Write & Evaluate (ssh)
24. Gate 3: Parse Scorecard & Build Ollama Prompt (code)
25. Gate 3: Ollama Cloud Briefing (httpRequest)
26. Gate 3: Format Card & Audit Row (code)
27. Gate 3: Log Audit to grok_activity_log (httpRequest)
28. Morning Card: Render PNG via SSH (ssh)
29. Morning Card: Prepare Binary & Caption (code)
30. Morning Card: If PNG Ready (if)
31. Morning Card: Send Photo Telegram (telegram)
32. Morning Card: Fallback HTML Telegram (telegram)
33. Log VM: daily_scan (code)
34. Log VM: readiness_check (code)
35. Log VM: morning card_render (code)
36. Log TG: morning_dashboard send (code)
37. Append vm_telegram_log (httpRequest)

#### Workflow 2: Book B Gate 2 — Telegram Approval Gate & T+1 Drift Audit (47 nodes, timezone America/New_York)

File: `workflows/02_book_b_telegram_approval_and_drift_audit.json`

Nodes in file order:

1. Telegram Callback Trigger (telegramTrigger)
2. Answer Callback Query (telegram)
3. Read daily_orders (httpRequest)
4. Authorize & Match Signal Row (code)
5. Route Decision (switch)
6. Mark REJECTED in daily_orders (httpRequest)
7. Log Reject (httpRequest)
8. Mark DRY_RUN_APPROVED in daily_orders (httpRequest)
9. Log Dry-Run Approve (httpRequest)
10. Submit Alpaca Paper LIMIT Order (httpRequest)
11. Mark SUBMITTED in daily_orders (httpRequest)
12. Log Paper Submit (httpRequest)
13. Schedule T+1 Open Check (09:40 ET) (scheduleTrigger)
14. Schedule T+1 Close Check (16:05 ET) (scheduleTrigger)
15. Read daily_orders for T+1 Audit (httpRequest)
16. Filter SUBMITTED Orders (code)
17. Fetch Alpaca Order by client_order_id (httpRequest)
18. Evaluate Fill & Slippage (code)
19. Route T+1 Outcome (switch)
20. Update daily_orders FILLED (httpRequest)
21. Sync positions_meta.json over SSH (ssh)
22. Notify Fill on Telegram (telegram)
23. Log Fill (httpRequest)
24. Update daily_orders EXPIRED (httpRequest)
25. Log Expired (httpRequest)
26. Classify Telegram Update (code)
27. Route Telegram Update (switch)
28. Status: Render Dashboard PNG (ssh)
29. Status: Prepare Photo Binary (code)
30. Status: If PNG Ready (if)
31. Status: Send Photo Telegram (telegram)
32. Status: Fallback HTML Telegram (telegram)
33. Log TG: /status command (code)
34. Log VM: status card_render (code)
35. Log TG: /status send (code)
36. Log TG: callback (code)
37. Log TG: callback reply (code)
38. Log VM: positions_meta sync (code)
39. Log TG: T+1 fill notify (code)
40. Append vm_telegram_log (httpRequest)
41. Answer Callback No-Op (telegram)
42. Swap Processing Button (httpRequest)
43. Mark DRY_RUN_SKIPPED in daily_orders (httpRequest)
44. Stamp Card Caption (httpRequest)
45. Lock Styled Badge (httpRequest)
46. If Style Rejected (if)
47. Lock Plain Badge Fallback (httpRequest)

#### Workflow 3: Book B Gate 2 — HKT Lunchtime Window, 14:00 Auto-Fallback & Homework Checkpoints (51 nodes, timezone Asia/Hong_Kong)

File: `workflows/03_book_b_hkt_lunchtime_and_homework_snapshot.json`

Nodes in file order:

1. Schedule 12:30 HKT Lunchtime Prompt (scheduleTrigger)
2. Lunch 12:30: Read daily_orders (httpRequest)
3. Lunch 12:30: Filter Pending For Today (code)
4. Lunch 12:30: Send Interactive Card (telegram)
5. Lunch 12:30: Save telegram_message_id (httpRequest)
6. Schedule 13:45 HKT Reminder (scheduleTrigger)
7. Reminder 13:45: Read daily_orders (httpRequest)
8. Reminder 13:45: Build Reminder If Pending (code)
9. Reminder 13:45: Send Telegram (telegram)
10. Schedule 14:00 HKT Auto-Fallback (scheduleTrigger)
11. Auto 14:00: Batch Read Sheet State (httpRequest)
12. Auto 14:00: Parse Pending Candidates (code)
13. Auto 14:00: If YELLOW Tier (if)
14. Auto 14:00: Ollama YELLOW Tail Check (httpRequest)
15. Auto 14:00: Attach YELLOW Verdict (code)
16. Auto 14:00: Attach Non-YELLOW Verdict (code)
17. Auto 14:00: Merge Verdicts (merge)
18. Auto 14:00: Build Decider SSH Command (code)
19. Auto 14:00: Run gate2_auto_decider.py (ssh)
20. Auto 14:00: Fetch Alpaca Paper Account (httpRequest)
21. Auto 14:00: Parse Decisions & Plan Orders (code)
22. Auto 14:00: If Needs SGOV Funding Sell (if)
23. Auto 14:00: Submit SGOV Funding SELL (Alpaca Paper) (httpRequest)
24. Auto 14:00: Expand Approved Orders (code)
25. Auto 14:00: Submit LIMIT Order (Alpaca Paper) (httpRequest)
26. Auto 14:00: Update daily_orders (httpRequest)
27. Auto 14:00: Log Audit to grok_activity_log (httpRequest)
28. Auto 14:00: Send Execution Report Telegram (telegram)
29. Schedule Homework Draft (2027-01-07 08:30 HKT) (scheduleTrigger)
30. Schedule Homework Final (2027-01-08 05:30 HKT) (scheduleTrigger)
31. Homework: Batch Read All Sheet Tabs (httpRequest)
32. Homework: Build Snapshot SSH Command (code)
33. Homework: Run export_homework_snapshot.py (ssh)
34. Homework: Split Markdown <=3900 Chars (code)
35. Homework: Push Summary to Telegram (telegram)
36. Lunch 12:30: Render Decision PNG (ssh)
37. Lunch 12:30: Prepare Photo Binary (code)
38. Log VM: lunch card_render (code)
39. Log TG: 12:30 lunch card (code)
40. Log TG: 13:45 reminder (code)
41. Log TG: 14:00 lock (code)
42. Log VM: auto_decider (code)
43. Log TG: 14:00 report (code)
44. Log VM: homework_snapshot (code)
45. Log TG: homework push (code)
46. Append vm_telegram_log (httpRequest)
47. Auto 14:00: Expand Card Badges (code)
48. Auto 14:00: Stamp Card Caption (httpRequest)
49. Auto 14:00: Lock Styled Badge (httpRequest)
50. Auto 14:00: If Style Rejected (if)
51. Auto 14:00: Lock Plain Badge Fallback (httpRequest)

#### Workflow 4: Book B — 4x/Day Sheet Health Telemetry (12 nodes, timezone Asia/Hong_Kong)

File: `workflows/04_book_b_4x_daily_sheet_health_telemetry.json`

Nodes in file order:

1. Schedule 4x/Day HKT + Weekend (scheduleTrigger)
2. Manual Trigger (manualTrigger)
3. Check (a): Engine VM Health Probe (ssh)
4. Check (b): n8n Local Healthz (httpRequest)
5. Check (c): Core Workflows Active (httpRequest)
6. Check (d): ngrok Tunnel Healthz (httpRequest)
7. Check (e): Alpaca Paper Clock (httpRequest)
8. Build Snapshot & Rollup Status (code)
9. Overwrite vm_health_snapshot!A1:E18 (httpRequest)
10. Append vm_telegram_log VM_HEALTH (httpRequest)
11. IF Degraded (WARN or CRITICAL) (if)
12. Send Telegram Health Alert (telegram)


### Triggers, schedules, and main flow

Workflow 1, timezone America/New_York, 37 nodes.
* Triggers: cron `20 16 * * 1-5` (16:20 ET regular close), cron `20 13 24 12 *` (13:20 ET on Dec 24), and a manual trigger. All three enter `Build Scan Command`.
* Flow: SSH `gate2_daily_scan.py`, read current `account_state`, then the idempotency guard. Holiday or already-ran skips are logged to `grok_activity_log`. Otherwise sync `account_state` and `candidate_pool`, then split into the staged-signal branch and the Gate-3 branch.
* Staged signals: expand signals, Tavily earnings, Tavily news, build the Ollama prompt, classify risk, apply the deterministic badge floor, append `daily_orders`, log `grok_activity_log`.
* Gate-3 branch: read sheet state and existing readiness state, build idempotent state, atomic write and evaluate, optional Ollama briefing, format the card, render the morning PNG over SSH, send the photo or an HTML fallback, log the audit.
* VM and Telegram log nodes append `vm_telegram_log`.

Workflow 2, timezone America/New_York, 47 nodes.
* Triggers: Telegram trigger for `callback_query` and `message`; cron `40 9 * * 1-5` (09:40 ET); cron `5 16 * * 1-5` (16:05 ET).
* Telegram flow: `Classify Telegram Update` then `Route Telegram Update`. A real callback fans out to the toast, the processing-button swap, `Read daily_orders`, and callback logging. `/status` renders the status PNG and sends the photo or HTML fallback. A `noop` callback is answered and stops.
* Decision routes: reject, dry-run approve, submit Alpaca Paper LIMIT, dry-run skip, or stamp caption directly. After the sheet update, stamp caption, lock styled badge, and if the styled edit is rejected, lock the plain badge.
* T+1 flow: read `daily_orders`, filter SUBMITTED, fetch Alpaca order by `client_order_id`, evaluate fill and slippage, then mark FILLED (sync positions meta, notify Telegram) or EXPIRED.

Workflow 3, timezone Asia/Hong_Kong, 51 nodes.
* Triggers: cron `30 12 * * 1-5` (12:30 HKT), `45 13 * * 1-5` (13:45 HKT), `0 14 * * 1-5` (14:00 HKT), `30 8 7 1 *` (2027-01-07 08:30 HKT draft), `30 5 8 1 *` (2027-01-08 05:30 HKT final).
* 12:30: read `daily_orders`, filter pending for today, render decision PNG, send interactive card, save `telegram_message_id`.
* 13:45: read pending orders and send a reminder if any remain.
* 14:00: batch-read sheet state, parse pending candidates, optional YELLOW tail check, merge verdicts, run `gate2_auto_decider.py`, fetch paper account, plan orders, optional SGOV funding sell, submit approved paper LIMIT orders, update `daily_orders`, log audit, send execution report, then expand card badges, stamp caption, lock styled badge, and plain fallback.
* Homework checkpoints: batch-read sheet tabs, run `export_homework_snapshot.py`, split markdown at 3900 characters, push summary to Telegram.

Workflow 4, timezone Asia/Hong_Kong, 12 nodes.
* One schedule trigger with five cron expressions: `25 5 * * 2-6`, `20 12 * * 1-5`, `5 14 * * 1-5`, `45 22 * * 1-5`, `0 12 * * 0,6`, plus a manual trigger.
* Flow: engine probe, n8n healthz, core workflows active, ngrok tunnel healthz, Alpaca Paper clock, build snapshot and rollup, overwrite `vm_health_snapshot!A1:E18`, append `VM_HEALTH` to `vm_telegram_log`, and send a Telegram alert only if WARN or CRITICAL.

### Callback button feedback (Workflow 2)
* The trigger feeds `Classify Telegram Update`, then `Route Telegram Update`.
* `callback_data == "noop"` is classified `CALLBACK_NOOP` and answered by `Answer Callback No-Op` with `Decision already recorded`, then stops.
* A real callback fans out in parallel to `Answer Callback Query` (toast `⏳ Recording decision...`), `Swap Processing Button` (`editMessageReplyMarkup` replacing Approve/Skip with one button `⏳ Processing...`, `callback_data: "noop"`), `Read daily_orders`, and `Log TG: callback`.
* After the sheet update, `Stamp Card Caption` calls `editMessageCaption`, then `Lock Styled Badge` calls `editMessageReplyMarkup` with one `noop` button: `✅ APPROVED • HH:MM` or `🧪 DRY-RUN APPROVED • NO ORDER` with `style: "success"`, or `⏭️ SKIPPED • HH:MM` with `style: "danger"`.
* `If Style Rejected` checks whether `$json.ok === true`; if the styled edit failed, `Lock Plain Badge Fallback` writes the same badge without `style`.
* Staged `DRY_RUN` rows and unstaged preview cards never call Alpaca.

### 14:00 HKT auto-decider badges (Workflow 3)
* `Auto 14:00: Expand Card Badges` emits one item per card, then `Auto 14:00: Stamp Card Caption`, `Auto 14:00: Lock Styled Badge` (`🤖 AUTO-APPROVED 14:00` with `style: "success"`, `🤖 AUTO-SKIPPED 14:00` with `style: "danger"`), `Auto 14:00: If Style Rejected`, and `Auto 14:00: Lock Plain Badge Fallback`.

### 4x/day health telemetry (Workflow 4)
* Schedule expressions (Asia/Hong_Kong): `25 5 * * 2-6`, `20 12 * * 1-5`, `5 14 * * 1-5`, `45 22 * * 1-5`, `0 12 * * 0,6`, plus a manual trigger.
* Checks: Engine VM probe over SSH, n8n local healthz, core workflows active, ngrok tunnel healthz, Alpaca Paper clock.
* Writes `vm_health_snapshot!A1:E18` (header plus 17 metric rows) and appends a `VM_HEALTH` row to `vm_telegram_log`. Sends a Telegram alert only when the rollup is WARN or CRITICAL.

### Google Sheets tab schema (live workbook, read-only inspection)

Tab order:
1. `account_state`
2. `grok_live_feed`
3. `universe_pool`
4. `candidate_pool`
5. `daily_orders`
6. `grok_activity_log`
7. `chat_log`
8. `vm_telegram_log`
9. `vm_health_snapshot`
10. `grok_activity_log_archive`
11. `vm_telegram_log_archive`

Headers:
* `account_state` (Tab 1), A:L: `as_of_us_date`, `nlv_usd`, `cash_usd`, `qqq_close`, `qqq_ema20`, `qqq_sma50`, `market_regime`, `universe_breadth_pct`, `breadth_5d_delta`, `regime_basis`, `untrimmed_sat_count`, `sat_risk_slot_cap`.
* `grok_live_feed` (Tab 2): A:E mirrors the `vm_telegram_log` headers (`timestamp_hkt`, `source`, `event_type`, `summary`, `details`); column F is blank; G:J mirrors the `chat_log` headers (`timestamp_hkt`, `speaker`, `message_text`, `actions_taken`).
  * A2: `=IFERROR(SORTN(FILTER(vm_telegram_log!A2:E, vm_telegram_log!A2:A<>""), 20, 0, 1, FALSE), "")`
  * G2: `=IFERROR(SORTN(FILTER(chat_log!A2:D, chat_log!A2:A<>""), 10, 0, 1, FALSE), "")`
  * Both sort by column 1 descending, so row 2 is newest.
* `daily_orders` A:Y (25 columns): `signal_id`, `created_at_hkt`, `valid_for_date`, `book`, `leg_type`, `ticker`, `side`, `qty`, `order_type`, `limit_price`, `stop_ref`, `reason_zh_hk`, `status`, `exec_note`, `slot_tier`, `min_hops`, `graph_reason_code`, `target_us_open_date`, `decision_actor`, `risk_tier`, `ref_close`, `comp_score`, `telegram_message_id`, `auto_reason_code`, `ev_score`.
* `vm_health_snapshot` A1:E18: `component`, `metric`, `value`, `status`, `updated_at_hkt`. 17 data rows. Do not copy live hostnames from the value column into the repository.
* `universe_pool`: `ticker`, `company_name`, `sector_bucket`, `enabled`, `fcf_positive_override`, `rev_yoy_15pct_override`, `theme_notes`, `fcf_and_rev_pass`, `next_earnings_date`, `last_close`, `ema20`, `sma50`, `rs_20d_vs_qqq`, `sector_breadth_pct`, `composite_score`, `pullback_setup`, `catalyst_3day_hold`, `armed_1h_watch`, `shortlist_tier`.
* `candidate_pool`: `ticker`, `sector_bucket`, `ref_close`, `fcf_and_rev_pass`, `earnings_within_5d`, `catalyst_flag`, `catalyst_3day_hold`, `pullback_setup`, `notes`, `composite_score`, `rs_20d_vs_qqq`, `rs_60d_vs_qqq`, `ema20`, `sma50`, `catalyst_date`, `armed_1h_watch`, `sector_breadth_pct`.
* `grok_activity_log` and its archive: `logged_at_hkt`, `trigger_source`, `sub_task`, `related_signals`, `actions_taken`, `grok_response_summary`, `broker_impact`, `tabs_modified`, `needs_dominic_action`, `run_status`.
* `chat_log`: `timestamp_hkt`, `speaker`, `message_text`, `actions_taken`.
* `vm_telegram_log` and its archive: `timestamp_hkt`, `source`, `event_type`, `summary`, `details`.

---

## 9. Other Folders and Byte-for-Byte Limits

* `assets/01_gate1_ab_backtest_chart.png` — Gate-1 walk-forward A/B ablation chart shown in the README. 3410×1188 RGBA, SHA-256 `55babfb839942deb9c1af803b17053e26db18555a25e581f9401e52d3c44284b`. A prose spec cannot reproduce a PNG byte-for-byte. Match the chart content and accept different bytes unless the original image is supplied.
* `vibe-rebuild/1_ONE_SHOT_MANIFEST.md` — this spec. Copy this file as given. It is the regeneration source and cannot embed itself.

The graph inventory is lossless. The documents below are included in full so an agent can rebuild them exactly. Python and workflow JSON remain specified by contract, counts, node lists, flows, and hashes.

### `docs/REPLICATION_MANIFEST.md`

````markdown
# Book B — Portable AI Agent Replication Manifest (English Runtime v1.4)

Use `book_b_manifest.yaml` and this prompt with **Grok Bot**, **Google Antigravity**, **OpenCode**, or **Cursor** to replicate or audit Book B.

## Mandatory Runtime Rules
1. **English-Only Visual & Telegram Contract:** All PNG visuals (`1280×920`), HTML captions (`parse_mode="HTML"`, `appendAttribution=false`, `<= 1,024` chars), inline buttons, `/status` cards, `Ollama Cloud` JSON fields (`pullback_reason_en`, `catalyst_check_en`), and `jan8_homework_summary.md` outputs must be in plain English with no raw `snake_case` or enum codes.
2. **Immutable Data & `paper_only` Lock:** Keep `/opt/book-b/data/*.csv` read-only, write mutable state to `/opt/book-b/state/`, route orders strictly to `[https://paper-api.alpaca.markets](https://paper-api.alpaca.markets)`, and exclude `SGOV` cash-sweep holdings from equity slot counts.
3. **Verification Gate:** All `pytest` suites in `engine/` must pass (`0` failures) and `grep` secret/IP checks must return `CLEAN` before committing.
````

### `docs/SYSTEM_DESIGN_MANIFEST.md`

This design note still describes the normal band as `±0.938% * sqrt(N)`. Keep that wording when reproducing this file. The renderer and the vibe-rebuild prompts use the plain-English `±0.94% * sqrt(days)` normal band.

````markdown
# Book B — System Design Manifest (Graph V1.2 & English Visual Runtime)

## 1. Deterministic Core vs. English Visual Decision Aid
1. **Zero-Rewrite Python Core (`gate1_ab_backtest.py` & `gate2_daily_scan.py`):** Identical indicator, whole-share `DAY` `LIMIT` sizing, and `NetworkX` point-in-time topology rules govern the 10-year walk-forward backtest and daily Alpaca Paper scans (`paper_only`).
2. **English Visual Dashboards (`render_telegram_cards.py`):** Renders `1280×920` English PNG cards and HTML captions (`parse_mode="HTML"`, `appendAttribution=false`, `<= 1,024` chars) for `morning_dashboard`, `lunch_decision`, and `/status` (`status_dashboard`).
3. **Read-Only English Risk Coach (`Ollama Cloud` `deepseek-v4.1-flash`):** Summarizes 72-hour `Tavily` news and 5-day earnings across 1-hop `economic_graph.json` peers into plain-English *Pullback Reason* and *5-Day Catalyst Check* lines with no authority over pricing or sizing.

## 2. Live Paper vs. Gate-1 Out-of-Sample Backtest Benchmark
Every English Morning Dashboard, `/status` card, and `jan8_homework_summary.md` compares live forward Alpaca Paper results against the 5 core Gate-1 Out-of-Sample (`2022–2026`, `Graph V1.2`, `281` trades, `$50k` start, `15 bps` 1-way cost, `3.0%` sweep) reference figures:
* **Same-Window Return Pace:** Live cumulative USD/`%` return vs. backtest same-day compound pace (`+14.91%/yr` = `+0.0552%/day`) and normal volatility band (`±0.938% * sqrt(N)`).
* **Downside Safety:** Live MaxDD vs. `-8.0%` Gate-2 hard cap and `-16.45%` historical OOS MaxDD.
* **Trade Activity & Cash Patience:** Live trade count and `SGOV` sweep `%` vs. `~1.1 trades/week` (`~61.4%` average T-Bill cash waiting for setups).
* **Fill Slippage Cost:** Realized `T+1` `slippage_bps` vs. `15.0 bps` (`0.15%`) budget.
* **Win Rate & Payoff:** Realized closed-trade payoff vs. `1.61x` Profit Factor (`48.75%` win rate).
````

### `book_b_manifest.yaml`

````yaml
schema_version: "1.4.0"
system_id: "book-b-deterministic-trading-factory"
title: "Book B — 96-Stock Deterministic Trading Factory (Economic Graph V1.2)"
language_contract:
  ui_and_telegram_language: "en"
  visualization_language: "en"
  report_export_language: "en"
  telegram_parse_mode: "HTML"
  telegram_max_photo_caption_chars: 1024
  append_n8n_attribution: false

safety_invariants:
  broker_mode: "paper_only"
  alpaca_endpoint: "https://paper-api.alpaca.markets"
  immutable_data_dir: "/opt/book-b/data"
  mutable_state_dir: "/opt/book-b/state"
  llm_pricing_authority: "none_read_only_risk_triage_only"
  sgov_cash_sweep_excluded_from_equity_slots: true

backtest_reference_baseline:
  window: "Gate-1 Out-of-Sample (2022-01-03 to 2026-12-17, Graph V1.2 6-Slot, 281 Closed Trades)"
  assumptions: "$50,000 initial capital, 15.0 bps one-way cost, 3.0% cash sweep, 96-stock 2026 listed_only universe"
  annual_return_cagr_pct: 14.91
  baseline_4slot_oos_cagr_pct: 11.85
  profit_factor: 1.61
  win_rate_pct: 48.75
  max_drawdown_pct: -16.45
  live_paper_hard_dd_cap_pct: -8.00
  normal_trade_cadence_per_week: 1.13
  avg_tbill_cash_patience_pct: 61.43
  slippage_cost_budget_bps: 15.0
  same_window_daily_avg_pace_pct: 0.0552
  same_window_daily_range_band_pct: 0.938

architecture:
  engine_modules:
    - "engine/economic_graph.json"
    - "engine/gate1_ab_backtest.py"
    - "engine/gate2_daily_scan.py"
    - "engine/gate2_auto_decider.py"
    - "engine/gate3_readiness_service.py"
    - "engine/render_telegram_cards.py"
    - "engine/export_homework_snapshot.py"
    - "engine/vm_health_probe.py"
  n8n_workflows:
    - "workflows/01_book_b_post_close_scan_and_risk_cards.json (America/New_York)"
    - "workflows/02_book_b_telegram_approval_and_drift_audit.json (America/New_York)"
    - "workflows/03_book_b_hkt_lunchtime_and_homework_snapshot.json (Asia/Hong_Kong)"
    - "workflows/04_book_b_4x_daily_sheet_health_telemetry.json (Asia/Hong_Kong)"

gate3_real_money_promotion_gates:
  G3_1_min_trading_days: 63
  G3_2_min_closed_equity_trades: 20
  G3_3_min_orthogonal_5_6_trades: 6
  G3_4_min_profit_factor_and_positive_return: 1.20
  G3_5_max_mean_slippage_bps: 15.0
  G3_6_max_paper_drawdown_pct_and_zero_ops_errors: 8.0

homework_evidence_checkpoints:
  due_date_hkt: "2027-01-08"
  early_draft_export_hkt: "2027-01-07 08:30 HKT (9 finalized US sessions)"
  final_turnin_export_hkt: "2027-01-08 05:30 HKT (10 finalized US sessions)"
````

### `README.md`

Preserve the existing capstone walkthrough links exactly as written here.

````markdown
# GraphGuard-96 — One Manifest, Three Gates: A Vibe-Coded Deterministic Equity Swing Desk

A manifest-first quantitative swing-trading pipeline combining a unit-tested **Python + NetworkX** economic topology engine with a 4-workflow **`n8n`** orchestration runtime, read-only **Tavily + Ollama Cloud** English risk-coach triage (`🟢 / 🟡 / 🔴`), **1280×920 English visual decision & live-vs-backtest benchmark dashboards**, Google Sheets state tracking, and an HKT lunchtime (`12:30–14:00 HKT`) Telegram human-in-the-loop gate with an Expected-Value (`EV`) `14:00 HKT` auto-fallback live on **Alpaca Paper** (`paper_only`).[^book-b]

> **Peer-Rebuildable Vibe Coding Package:** Want to rebuild GraphGuard-96 from scratch in **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode**? Start with [`vibe-rebuild/1_ONE_SHOT_MANIFEST.md`](vibe-rebuild/1_ONE_SHOT_MANIFEST.md), follow the 5 modular prompts in [`vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md`](vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md), and read the build log & demo script in [`vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md`](vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md).
>
> **Capstone Walkthrough Video (4K UHD + Synced `.vtt`):** Watch or download the high-resolution `3840×2160` (`30 fps`, `02:10`) walkthrough and speech-paced subtitles on Google Drive: [GraphGuard-96 Capstone Demo Folder](https://drive.google.com/drive/folders/1x8ee0kVrwcyeTRBT4DfqSlm9sPnD-KVC) · [4K Master MP4](https://drive.google.com/file/d/1vwDNJtsszkO8v1RKsFtBDXK9CX44IzAJ/view) · [Synced WebVTT (`.vtt`)](https://drive.google.com/file/d/1K4Jxz6S8wvQ0wueIwIKcpgvrGsI7nnOZ/view).

![Gate 1 Walk-Forward A/B Ablation](assets/01_gate1_ab_backtest_chart.png)

## 1. 5-Minute Offline Laptop Quickstart

Runs 100% offline on a clean clone using only `.env.example` — **no real API keys, broker credentials, or private CSV/state files required**.

```bash
# 1. Clone and create an isolated Python environment
git clone https://github.com/domidataguy/book-b-trading-factory.git
cd book-b-trading-factory
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Clean-clone unit & guardrail check (113 tests: graph anti-time-travel, 14:00 EV decider, Gate-3, PNG cards, VM health probe; 112 pass + 1 live-only probe check skipped without VM state/data)
(cd engine && pytest -v)

# 3. Synthetic 96-stock Gate-1 walk-forward A/B ablation smoke test (no external CSVs needed)
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test

# 4. Render a sample 1280x920 English Telegram decision card offline (--skip-broker)
python engine/render_telegram_cards.py \
  --mode lunch_decision \
  --ticker MOD \
  --qty 10 \
  --ref-close 252.92 \
  --stop-px 238.00 \
  --risk-tier GREEN \
  --comp-score 0.98125 \
  --slot-tier BASE_1_4 \
  --target-us-open-date 2026-12-29 \
  --skip-broker \
  --out-png /tmp/graphguard96_sample_card.png
```

Expected outputs:
* `pytest -v` collects **113** tests across `test_gate1_graph.py`, `test_gate2_auto_decider.py`, `test_gate3_readiness.py`, `test_render_telegram_cards.py`, and `test_vm_health_probe.py`: all 113 pass on the Engine VM, and a clean clone passes 112 with the 1 live-VM probe check skipped.
* `--synthetic-self-test` prints the 3-variant walk-forward ablation table (`V1_Baseline_4Slot` vs. `V1_1_Naive_6Slot_NoGraph` vs. `V1_2_Graph_Orthogonal_6Slot`) and a `GATE 1 VERDICT`.
* `render_telegram_cards.py` writes a `1280×920` dark-slate PNG to `/tmp/graphguard96_sample_card.png` and emits a validated JSON payload with an HTML-escaped English caption (`<= 650` chars, zero CJK or raw enum leakage).

## 2. Architectural Boundary: Deterministic Math vs. Bounded Runtime AI

* **Deterministic Runtime Math (`engine/`):** Price indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), whole-share `DAY` `LIMIT` sizing (`0.75%` equity risk cap), `NetworkX` point-in-time supply-chain graph rules (`Rule A` & `Rule B`), `14:00 HKT` Expected-Value fallback scoring, same-window Live-vs-Backtest benchmarking, and Gate-3 real-money promotion booleans execute in deterministic Python validated by `pytest`.
* **English Visual Dashboards & Backtest Benchmark Comparison (`render_telegram_cards.py`):** Renders `1280×920` dark-slate English PNG cards and HTML-escaped captions (`<= 1,024` chars Telegram limit, enforced `<= 650` chars, `appendAttribution = false`) comparing live Alpaca Paper performance against the 5 decision-relevant Gate-1 Out-of-Sample (`2022–2026`, `Graph V1.2`, `281` trades) benchmarks: **`+14.91%/yr` CAGR**, **`1.61x` Profit Factor (`48.75%` win rate)**, **`-16.45%` historical MaxDD** (`-8.0%` live paper cap), **`~1.1 trades/week` (`~61.4%` average T-Bill cash patience)**, and **`15.0 bps` (`0.15%`) slippage budget**.
* **Read-Only English Risk Coach (`Ollama Cloud` `deepseek-v4.1-flash`):** Summarizes 72-hour `Tavily` news and 5-day earnings across 1-hop `economic_graph.json` peers into plain-English *Pullback Diagnosis* and *5-Day Catalyst Check* lines with **zero authority** over entry prices, stop levels, share quantities, or broker mode.

## 3. Repository Structure

```text
├── .env.example                     # Sanitized placeholder-only env template (no live secrets)
├── book_b_manifest.yaml             # Machine-readable replication & safety contract (v1.4.0, English UX)
├── vibe-rebuild/                    # Peer-rebuildable Vibe Coding capstone package
│   ├── 1_ONE_SHOT_MANIFEST.md       # Single drop-in manifest (Goal -> Cards/Ledger -> Tools -> Done)
│   ├── 2_STEP_BY_STEP_VIBE_PROMPTS.md # 5 modular prompts for Cursor / Antigravity / Grok Build / OpenCode
│   └── HOW_WE_VIBE_CODED_THIS.md    # Build-Time Vibe Coding vs. Runtime AI Triage + 2-min demo cues
├── engine/
│   ├── economic_graph.json          # Point-in-time 96-equity + macro/anchor NetworkX topology (116 nodes, 213 edges)
│   ├── gate1_ab_backtest.py         # Shared 10Y A/B walk-forward engine & --cli-check adapter
│   ├── gate2_daily_scan.py          # Incremental Alpaca SIP bar sync, SGOV sweep exclusion & EOD scanner
│   ├── gate2_auto_decider.py        # 14:00 HKT EV maximization & tail-risk veto fallback engine
│   ├── gate3_readiness_service.py   # 6-gate (63-day / 20-trade) real-money promotion evaluator
│   ├── render_telegram_cards.py     # 1280x920 English visual PNG dashboards & Backtest Benchmark renderer
│   ├── export_homework_snapshot.py  # Automated Jan 7 / Jan 8 forward paper evidence exporter
│   ├── vm_health_probe.py           # Read-only Engine VM & pipeline health probe (JSON, paper_only)
│   └── test_*.py                    # 113 automated pytest checks (graph, 14:00 EV decider, Gate-3, English PNG cards, VM health probe)
├── workflows/                       # Sanitized 4-workflow / 147-node n8n orchestration templates
│   ├── 01_book_b_post_close_scan_and_risk_cards.json       # Workflow 1 (37 nodes, America/New_York)
│   ├── 02_book_b_telegram_approval_and_drift_audit.json    # Workflow 2 (47 nodes, America/New_York)
│   ├── 03_book_b_hkt_lunchtime_and_homework_snapshot.json  # Workflow 3 (51 nodes, Asia/Hong_Kong)
│   ├── 04_book_b_4x_daily_sheet_health_telemetry.json      # Workflow 4 (12 nodes, Asia/Hong_Kong)
│   └── book_b_n8n_workflows_sanitized.json                 # Combined sanitized 4-workflow bundle
├── docs/
│   ├── SYSTEM_DESIGN_MANIFEST.md    # End-to-end architecture, English UX, backtest parity & safety spec
│   └── REPLICATION_MANIFEST.md      # Concise AI agent replication contract (v1.4)
├── assets/
│   └── 01_gate1_ab_backtest_chart.png
└── requirements.txt
```

## 4. Known Boundaries

* Gate-1 10-year walk-forward results (`14.91%` OOS CAGR, `-16.45%` OOS MaxDD on `$50,000` initial capital, `15 bps` one-way cost, `3.0%` sweep yield) reflect the cleaned 2026 `listed_only` 96-stock universe, motivating mandatory Gate-2 forward Alpaca Paper validation (`63` trading days, `20` closed trades, `6` orthogonal Slot 5–6 trades, `<= 15 bps` mean slippage, `<= 8.0%` live drawdown) prior to human Gate-3 review.
* All broker endpoints are locked to `paper_only` (`https://paper-api.alpaca.markets`); private credentials, webhook URLs, server IPs, and runtime CSV/state files are excluded from version control.

[^book-b]: In multi-strategy trading desks, a 'Book' is an isolated strategy ledger; `book-b` is the internal sleeve ID separating this deterministic 96-stock NetworkX engine from parallel paper experiments.
````

### `vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md`

````markdown
# GraphGuard-96 — 5-Step Modular Vibe Coding Prompts

> **How to use this prompt pack:** Run Prompts **1 -> 5** in order inside **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode**. Each prompt builds one bounded module and finishes with an exact offline verification command before you move to the next step. Keep `.env.example` placeholder-only — never paste live API keys, tokens, webhook URLs, or IPs into prompts or commits.

---

## Prompt 1 — Pandas EMA20 Pullback Math & Weekly Top-12 Simulator

**Target files:** `engine/gate1_ab_backtest.py`, `requirements.txt`

```text
Build the deterministic quantitative indicator and walk-forward backtest engine in
`engine/gate1_ab_backtest.py` (Python 3.12, pandas, numpy) for a 96-stock US equity swing desk:

1. Market data & anti-lookahead indicators (`load_and_prepare_market_data`):
   - Load 96-stock OHLCV CSV and benchmark CSV (`QQQ`), setting `Volume < 1000` to NaN.
   - Compute daily panels:
     - `ema20 = close.ewm(span=20, adjust=False, min_periods=20).mean()`
     - `sma50 = close.rolling(50, min_periods=50).mean()`
     - `rs20` and `rs60`: 20-day and 60-day relative return vs. `QQQ` (`pct_change(n, fill_method=None)`).
     - `atr14`: 14-day rolling mean of True Range (`max(H-L, |H-prevC|, |L-prevC|)`).
     - `low3 = low.rolling(3, min_periods=1).min()`
   - Define the 6-condition EMA20 pullback trigger `pb_signal`:
     `(sma50 > sma50.shift(5)) & (ema20 > sma50 * 0.98) & (low3 <= ema20 * 1.02) & (low3 >= ema20 * 0.97) & (close > ema20) & (close > high.shift(1))`

2. Weekly Top-12 leader rotation & regime filter (`simulate_variant`):
   - Green regime iff `QQQ_close >= 0.99 * QQQ_sma50`.
   - Every `W-FRI` period-end trading day, compute composite rank:
     `comp_score = 0.55 * rs20.rank(pct=True) + 0.45 * rs60.rank(pct=True)`
     filtered to `Close >= 0.97 * SMA50`, and select the `nlargest(12)` leaders.

3. Strict `T-close signal -> T+1-open execution` accounting (`BacktestConfig`):
   - Initial capital `$50,000`, `15.0 bps` one-way execution cost, `3.0%` annual SGOV cash-sweep
     yield on idle cash above a `30%` NLV buffer.
   - Whole-share sizing capped by min of: `0.75%` equity risk per trade (`px - stop_px`),
     `15%` max single-position weight, and available cash above reserve (`2%` base slots 1-4,
     `10%` expanded slots 5-6).
   - Clamp stop distance to `[2%, 8%]` using `stop_ref = close - 2.2 * atr14`.
   - EOD exits/trims staged for next open: if untrimmed, exit on `close < stop` or `close < sma50`,
     or trim 50% at `+9%` gain and raise stop to breakeven; if trimmed, exit on `close < stop` or `close < ema20`.
   - Support 3 ablation modes (`V1_BASELINE_4SLOT`, `V1_1_NAIVE_6SLOT`, `V1_2_GRAPH_6SLOT`)
     and a `--synthetic-self-test` CLI flag that generates deterministic synthetic OHLCV across all
     96 graph tickers so anyone can run a full walk-forward smoke test offline with zero CSV files.
```

**Verify Prompt 1:**
```bash
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test
```

---

## Prompt 2 — NetworkX Rules A & B + Pytest Anti-Time-Travel Checks

**Target files:** `engine/economic_graph.json`, `engine/gate1_ab_backtest.py` (`EconomicGraphGuard` + `--cli-check`), `engine/test_gate1_graph.py`

```text
Add a point-in-time NetworkX economic topology guard (`EconomicGraphGuard`) and anti-time-travel
unit tests to prevent hidden supply-chain concentration and lookahead bias:

1. Point-in-time graph schema (`engine/economic_graph.json`):
   - Exactly `96` tradable US equity nodes (`node_type: "TRADABLE_EQUITY"`, `tradable: true`)
     plus non-tradable `MACRO_DRIVER` and `ANCHOR_BELLWETHER` hub nodes (`116` total nodes, `213` edges).
   - Every edge carries `valid_from` and `valid_to` (`YYYY-MM-DD`) so structural regime shifts
     (such as hyperscaler AI power/cooling linkages beginning post-May 2023) do not leak backward
     into pre-2023 backtest dates.

2. Deterministic guard rules (`EconomicGraphGuard.evaluate_candidate`):
   - `get_graph_asof(as_of_date)` caches undirected NetworkX graphs containing only edges active on `as_of_date`.
   - **Rule A1 (Shared Hub Cap):** Block (`RULE_A_SHARED_HUB_CAP`) if `>= 2` current holdings already
     connect to any 1-hop `MACRO_DRIVER` or `ANCHOR_BELLWETHER` hub adjacent to the candidate.
   - **Rule A2 (Direct Edge Cap):** Block (`RULE_A_DIRECT_EDGE_CAP`) if `>= 2` current holdings have
     a direct 1-hop commercial/peer edge to the candidate.
   - **Base Slots 1-4:** If `untrimmed_open_count < 4` and Rule A passes, allow with `slot_tier = "BASE_1_4"`.
   - **Rule B (Orthogonal Slots 5-6 Unlock):** If `4 <= untrimmed_open_count < 6`, require Rule A,
     `projected_gross_exposure <= 0.90` (`RULE_B_GROSS_EXPOSURE_CAP`), and shortest-path distance `> 2`
     hops to EVERY open holding (`RULE_B_INSUFFICIENT_ORTHOGONALITY`), returning `ORTHOGONAL_5_6`.
   - Block any 7th slot (`MAX_EXPANDED_SLOTS_FULL`) and any duplicate holding (`ALREADY_HELD`).
   - Expose `get_1hop_context(ticker, as_of_date)` and a `--cli-check` JSON CLI adapter so n8n and
     `gate2_daily_scan.py` call the exact same Python guard with zero rule drift.

3. Pytest anti-time-travel suite (`engine/test_gate1_graph.py`):
   - Assert exact 96 tradable equities loaded.
   - Assert Rule A blocks `VST` on `2025-06-15` when holding `["NVDA", "VRT"]` via `MACRO:HYPERSCALER_AI_CAPEX`.
   - Assert anti-time-travel allows `VST` on `2021-06-15` when holding `["NVDA", "ANET"]` (pre-2023).
   - Assert Rule B blocks correlated `TSM` and `CRWD` for Slot 5, unlocks `LLY` (Slot 5) and `GE` (Slot 6),
     and hard-blocks a 7th position `MA`.
```

**Verify Prompt 2:**
```bash
(cd engine && pytest -v test_gate1_graph.py)
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --cli-check \
  --as-of 2026-12-22 --candidate LLY --holdings NVDA,VRT,PANW,ZS \
  --untrimmed-count 4 --projected-exposure 0.72
```

---

## Prompt 3 — 1280×920 English PNG Card Renderer & Live-vs-Backtest Parity

**Target files:** `engine/render_telegram_cards.py`, `engine/test_render_telegram_cards.py`

```text
Build a read-only `1280x920` dark-slate English visual dashboard & Telegram decision-card renderer
in `engine/render_telegram_cards.py` (matplotlib Agg + Pillow) with comprehensive pytest coverage:

1. Safety & portability contract:
   - Resolve `BASE_DIR = Path(__file__).resolve().parent` (works identically in `/opt/book-b` and on
     clean laptop clones).
   - Strictly read-only: never places orders, never writes to `state/` or `data/`, refuses any
     broker URL without `paper-api.alpaca.markets`, and supports `--skip-broker` offline mode.
   - Set `matplotlib.rcParams["text.parse_math"] = False` and `axes.unicode_minus = False` so `$`
     prices never invoke LaTeX mathtext.

2. Three visual card modes (`--mode`):
   - `morning_dashboard`: NLV (USD + HKD), Cumulative Net P&L, Gate-3 Readiness %, Queued count,
     QQQ Regime, Account Allocation (SGOV + Cash vs. Equities), Holdings/Top-6 Leaders table, and
     a **Live Paper vs. Gate-1 OOS Parity** panel comparing live performance against:
     `+14.91%/yr` CAGR (`+0.0552%/day` drift, plain-English `±0.94% * sqrt(days)` normal band; use zero statistical-score jargon),
     `-16.45%` historical OOS MaxDD vs `-8.0%` live cap, `15.0 bps` slippage budget,
     `38.57%` avg invested (`~61.4%` T-Bill cash patience), and `1.61x` PF / `48.75%` win rate.
   - `status_dashboard`: Same layout with live `Asia/Hong_Kong` timestamp for Telegram `/status`.
   - `lunch_decision`: Per-candidate card with colored risk pill (`GREEN`/`YELLOW`/`RED`),
     order size, `+9.0%` trim target, worst-case stop risk, SGOV funding requirement, 60-day
     `Close / EMA20 / SMA50` chart with non-overlapping right-hand price pills (`solve_label_positions`),
     Before-vs-After impact table, and bottom **AI Risk Coach** strip (`coach_action_en`, `Pullback`,
     `Catalyst & Risk`).

3. Strict English caption validator & clean-clone tests (`test_render_telegram_cards.py`):
   - Emit single-line JSON to stdout with `png_path`, `width`, `height`, `mode`, `html_caption`,
     `caption_length`, `account_source`, and `parity`.
   - Enforce HTML-escaped captions `<= 650` chars with zero CJK characters, zero raw `snake_case`,
     and zero `ALL_CAPS` enum codes.
   - Provide inline synthetic `TOP12` and OHLCV fixtures whenever `engine/state/` is absent so
     all card tests pass 100% offline on a clean clone.
```

**Verify Prompt 3:**
```bash
(cd engine && pytest -v test_render_telegram_cards.py)
python engine/render_telegram_cards.py \
  --mode lunch_decision --ticker MOD --qty 10 --ref-close 252.92 --stop-px 238.00 \
  --risk-tier GREEN --comp-score 0.98125 --slot-tier BASE_1_4 \
  --target-us-open-date 2026-12-29 --skip-broker --out-png /tmp/graphguard96_sample_card.png
```

---

## Prompt 4 — Bounded Read-Only Tavily/Ollama Risk Note + 14:00 HKT EV Auto-Decider

**Target files:** `engine/gate2_auto_decider.py`, `engine/gate3_readiness_service.py`, `engine/vm_health_probe.py`, `engine/test_gate2_auto_decider.py`, `engine/test_gate3_readiness.py`, `engine/test_vm_health_probe.py`

```text
Implement the bounded AI risk-triage boundary, the deterministic `14:00 HKT` Expected-Value
auto-fallback decider, and the 6-gate Gate-3 real-money promotion service:

1. Bounded Read-Only AI Risk Coach contract:
   - `Tavily` searches 72-hour news and 5-day earnings across the candidate and its 1-hop
     `economic_graph.json` peers.
   - `Ollama Cloud` (`deepseek-v4.1-flash`, `temperature: 0.1`) returns strict JSON containing
     `risk_tier` (`GREEN` / `YELLOW` / `RED`), `earnings_within_5d`, `pullback_reason_en`,
     `catalyst_check_en`, `coach_action_en`, and optional `ollama_tail_verdict` (`OK` / `VETO`).
   - Hard boundary: AI outputs NEVER alter `qty`, `ref_close` (`limit_px`), `stop_px`, or
     `broker_mode = "paper_only"`.

2. Deterministic `14:00 HKT` Auto-Fallback Decider (`engine/gate2_auto_decider.py`):
   - Decide unanswered `PENDING_APPROVAL` BUY orders using strict veto precedence:
     (a) Veto `RED` tier or `earnings_within_5d == True` (`AUTO_REJECTED_2PM_RED_OR_EARNINGS`).
     (b) Veto if `abs(max_paper_dd_pct) >= 6.0` or `ops_error_count > 0` (`AUTO_REJECTED_2PM_DRAWDOWN_GUARD`).
     (c) Veto if `qty <= 0`, `ref_close <= 0`, `stop_pct <= 0` or `> 8.01%`, or per-trade risk
         `> 0.76%` of NLV (`AUTO_REJECTED_2PM_RISK_BUDGET_GUARD`).
     (d) Approve `GREEN` iff `comp_score >= 0.80` (`AUTO_APPROVED_2PM_GREEN_POSITIVE_EV`).
     (e) Approve `YELLOW` iff `comp_score >= 0.88`, `stop_pct <= 6.5%`, and `ollama_tail_verdict == "OK"`
         (`AUTO_APPROVED_2PM_YELLOW_HIGH_RR`); otherwise `AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD`.
   - Compute deterministic EV score:
     `ev_score = 0.50 * comp_score + 0.35 * min(1.0, (0.09 / stop_pct) / 2.25) + (0.15 if slot_tier == "ORTHOGONAL_5_6" else 0.0)`
   - Rank approvals by `(-ev_score, -comp_score, ticker)` and enforce daily cluster cap
     (`max_approvals = 2`; excess candidates become `AUTO_REJECTED_2PM_DAILY_CLUSTER_CAP`).
   - Preserve exact incoming `qty`, `limit_px`, and `stop_px` verbatim.

3. 6-Gate Gate-3 Readiness Evaluator (`engine/gate3_readiness_service.py`):
   - Evaluate `G3_1` (`>= 63` trading days), `G3_2` (`>= 20` closed trades), `G3_3` (`>= 6` orthogonal
     Slot 5-6 trades), `G3_4` (net positive & PF `>= 1.20x`), `G3_5` (mean slippage `<= 15.0 bps` across
     `>= 20` fills), and `G3_6` (`max_dd <= 8.0%` & `0` ops errors).
   - Provide `render_deterministic_fallback_brief` when `OLLAMA_API_KEY` is unset so all tests run offline.

4. Read-Only Engine VM Health Probe (`engine/vm_health_probe.py`) + 14 tests (`engine/test_vm_health_probe.py`):
   - Never writes files and never contacts the broker. Default `--base-dir` is the module directory.
   - `classify`: CRITICAL if disk used `> 85%`, RAM available `< 200` MB, ops errors `> 0`,
     broker mode is not `paper_only`, the venv is missing, or data CSVs are missing.
     WARN if disk used `> 75%` or RAM available `< 350` MB. Otherwise HEALTHY.
   - `--json` prints the health report. Cover classification, missing data, non-paper mode,
     log error markers, and corrupt readiness JSON. `test_live_probe_json_is_healthy` is the
     live-VM check and is skipped on a clean clone without `state/` and `data/`.
```

**Verify Prompt 4:**
```bash
(cd engine && pytest -v test_gate2_auto_decider.py test_gate3_readiness.py test_vm_health_probe.py)
python engine/gate3_readiness_service.py --demo-day2
```

---

## Prompt 5 — Sanitized 4-Workflow n8n Orchestration JSON Templates

**Target files:** `workflows/01_book_b_post_close_scan_and_risk_cards.json`, `workflows/02_book_b_telegram_approval_and_drift_audit.json`, `workflows/03_book_b_hkt_lunchtime_and_homework_snapshot.json`, `workflows/04_book_b_4x_daily_sheet_health_telemetry.json`, `workflows/book_b_n8n_workflows_sanitized.json`, `.env.example`

```text
Create four sanitized, import-ready n8n workflow JSON templates (and a combined 4-workflow bundle)
with strict secret hygiene (zero real API keys, tokens, webhook URLs, sheet IDs, or server IPs):

1. Workflow 1 — Post-Close Scan & Tiered Risk Cards (`America/New_York`, 37 nodes):
   - Triggers at `16:20 ET` (regular close) and `13:20 ET` (Dec 24 early close).
   - Executes `gate2_daily_scan.py`, logs holiday/duplicate skips (`SKIP_HOLIDAY_OR_ALREADY_RAN`),
     syncs `account_state` & `candidate_pool` in Google Sheets, calls read-only `Tavily` earnings/news
     and `Ollama Cloud` classifier, appends staged candidates to `daily_orders`, logs to
     `grok_activity_log`, and runs the daily Gate-3 readiness audit branch.

2. Workflow 2 — Telegram Approval Gate & T+1 Drift Audit (`America/New_York`, 47 nodes):
   - `Telegram Callback Trigger` routes both inline button callbacks (`APPROVE` / `REJECT` / `DRY_RUN`)
     and `/status` commands.
   - Fires an immediate `Answer Callback Query` toast in parallel with colored badge card updates
     and `daily_orders` / `grok_activity_log` HTTP updates; approved orders submit whole-share `DAY`
     `LIMIT` orders strictly to `https://paper-api.alpaca.markets`.
   - `/status` invokes `render_telegram_cards.py --mode status_dashboard` and sends the `1280x920`
     PNG with an HTML caption (`appendAttribution: false`).
   - Scheduled `09:40 ET` and `16:05 ET` T+1 audits fetch Alpaca orders by `client_order_id`,
     compute `slippage_bps`, update `daily_orders` (`FILLED` / `EXPIRED`), sync `positions_meta.json`,
     and notify Telegram.

3. Workflow 3 — HKT Lunchtime Window, 14:00 Auto-Fallback & Homework Checkpoints (`Asia/Hong_Kong`, 51 nodes):
   - `12:30 HKT`: renders `lunch_decision` PNG cards for pending candidates and saves `telegram_message_id`.
   - `13:45 HKT`: sends a concise reminder for any still-pending candidates.
   - `14:00 HKT`: batch-reads Sheet state, runs optional `Ollama` YELLOW tail check, invokes
     `gate2_auto_decider.py`, submits any needed `SGOV` funding sell + approved paper `LIMIT` orders,
     and updates `daily_orders` & `grok_activity_log`.
   - Scheduled evidence checkpoints (`2027-01-07 08:30 HKT` draft, `2027-01-08 05:30 HKT` final)
     run `export_homework_snapshot.py`.

4. Workflow 4 — 4x/Day Sheet Health Telemetry (`Asia/Hong_Kong`, 12 nodes):
   - Schedules `25 5 * * 2-6`, `20 12 * * 1-5`, `5 14 * * 1-5`, `45 22 * * 1-5`, and `0 12 * * 0,6`, plus a manual trigger.
   - Checks the Engine VM probe, n8n local healthz, core workflows active, ngrok tunnel healthz,
     and the Alpaca Paper clock.
   - Overwrites `vm_health_snapshot!A1:E18` and appends a `VM_HEALTH` row to `vm_telegram_log`.
     Sends a Telegram alert only when the rollup is WARN or CRITICAL.

5. Callback feedback on Workflow 2 and the 14:00 HKT badges on Workflow 3:
   - A `noop` callback is answered with `Decision already recorded` and stops.
   - A real callback fans out in parallel to an `Answer Callback Query` toast
     (`⏳ Recording decision...`) and a `Swap Processing Button` that replaces Approve/Skip
     with one `⏳ Processing...` button whose `callback_data` is `noop`.
   - After the decision, stamp the card caption, then lock one badge with Bot API
     `style: "success"` or `style: "danger"`. If the styled edit is rejected, write the same
     badge without `style`.

6. Sanitization requirements:
   - Replace every Google Sheet ID with `REPLACE_WITH_GOOGLE_SHEET_ID` and every Telegram chat ID
     with `YOUR_TELEGRAM_CHAT_ID`.
   - Store credential references as n8n placeholder stubs only; never embed tokens, webhook URLs,
     or host IP addresses.
```

**Verify Prompt 5:**
```bash
python3 -c '
import json, glob
for p in sorted(glob.glob("workflows/*.json")):
    d = json.load(open(p))
    print(p, "OK", len(d) if isinstance(d, list) else len(d.get("nodes", [])))
'
(cd engine && pytest -v)
```
````

### `vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md`

````markdown
# How We Vibe-Coded GraphGuard-96 (Build Log & 2-Minute Demo Script)

> **Core Thesis:** Use AI aggressively at **build time** to write, test, and refactor deterministic engineering systems — then put AI inside a **read-only box at runtime** so no LLM hallucination can ever move a stop price, size a trade, or flip a broker lock off `paper_only`.

---

## 1. Build-Time Vibe Coding vs. Bounded Runtime AI Triage

Many "AI trading bots" fail because they ask an LLM at runtime to invent ticker picks, limit prices, or share quantities from raw headlines. **GraphGuard-96** draws a hard architectural line between **Build-Time Vibe Coding** and **Runtime AI Triage**:

| Dimension | Build-Time Vibe Coding | Bounded Runtime AI Triage |
| :--- | :--- | :--- |
| **Tools Used** | Cursor, Google Antigravity, Grok Build, OpenCode | `Tavily` (72h news / 5d earnings) + `Ollama Cloud` (`deepseek-v4.1-flash`) |
| **What AI Produces** | Pure Python (`pandas`, `NetworkX`, `matplotlib`), `pytest` guardrails, sanitized `n8n` JSON workflows, and `book_b_manifest.yaml` | Plain-English *Pullback Diagnosis*, *5-Day Catalyst Check*, risk badge (`🟢 / 🟡 / 🔴`), and optional YELLOW tail check |
| **Execution Authority** | **None directly** — every artifact is gated by `113` automated `pytest` checks (`112` offline + `1` live-VM probe check) and secret-hygiene diffs | **Strictly read-only** — zero write access to `qty`, `limit_px`, `stop_px`, `EconomicGraphGuard`, Gate-3 booleans, or `paper_only` lock |
| **Failure Mode Handling** | Failing tests block merge/push immediately | Timeout or missing API key gracefully degrades to deterministic fallback text without halting execution |

### Why "One Manifest, Three Gates"?
1. **One Manifest (`book_b_manifest.yaml` + `vibe-rebuild/1_ONE_SHOT_MANIFEST.md`):** Locks the language contract (plain English, HTML captions, zero raw enum leakage), broker safety (`paper-api.alpaca.markets` only), and Gate-1 benchmark figures before a single line of orchestration is wired.
2. **Gate 1 (Walk-Forward A/B Ablation):** Proves in 10-year `T-close -> T+1-open` simulation that adding point-in-time `NetworkX` supply-chain orthogonality (`Rule A` + `Rule B`) improves OOS CAGR (`+14.91%/yr` vs. `+11.85%/yr` 4-slot baseline) while keeping OOS MaxDD (`-16.45%`) controlled and eliminating hidden sector clustering.
3. **Gate 2 (Forward Alpaca Paper + HKT Human-in-the-Loop):** Runs the exact same Python core daily via `n8n`, delivers `1280×920` English visual cards during HKT lunchtime (`12:30–14:00 HKT`), and falls back to a deterministic `14:00 HKT` EV decider when the operator is away.
4. **Gate 3 (Real-Money Readiness Gate):** Enforces 6 hard statistical and operational booleans (`63` trading days, `20` closed trades, `6` orthogonal Slot 5–6 trades, PF `>= 1.20x`, mean slippage `<= 15 bps`, MaxDD `<= 8.0%`, `0` ops errors) before human review is ever unlocked.

---

## 2. Key Build-Time Pivots & Lessons Learned

* **Zero-Rewrite Adapter (`--cli-check`):** Instead of re-implementing supply-chain rules inside n8n JavaScript nodes, `gate1_ab_backtest.py` exposes `EconomicGraphGuard` directly via Python import and `--cli-check` JSON CLI. Backtest math and daily live paper math cannot drift.
* **Point-in-Time Anti-Time-Travel Edges:** Early graph prototypes linked power utilities (`VST`) to AI chips (`NVDA`) across the entire 10-year history — a subtle lookahead leak. Dating every edge (`valid_from` / `valid_to`) and locking a unit test (`test_point_in_time_anti_time_travel_pre_2023`) guarantees `VST` is independent in 2021 and capped post-May 2023.
* **Visual Card Hygiene Traps Caught by Tests:**
  * Matplotlib treats pairs of `$` signs as LaTeX math unless `text.parse_math = False` is set explicitly.
  * Tight stops cause Target/Limit/Stop price tags to collide on the chart axis; adding a 1D constrained spacing solver (`solve_label_positions`) with automated bounding-box assertions solved overlap permanently.
  * Telegram HTML captions silently reject unescaped `<`/`>` or ugly `SNAKE_CASE` enums; a dedicated `caption_issues()` linter now runs inside `pytest`.
* **Timezone-Clean 4-Workflow Split:** Separating US market schedules (`Workflow 1` & `Workflow 2` in `America/New_York`) from HKT lunchtime human decisions (`Workflow 3` in `Asia/Hong_Kong`) and the 4x/day health telemetry (`Workflow 4` in `Asia/Hong_Kong`) eliminated DST edge-case bugs across all `147` n8n nodes.
* **Clean-Clone Offline Reproducibility:** Removing hardcoded `/opt/book-b` assumptions (`BASE_DIR = Path(__file__).resolve().parent`) and adding synthetic fixtures when gitignored `engine/state/` CSVs are absent lets any peer verify all `113` tests (`112` offline + `1` live-VM probe check) in under a minute on a laptop with `.env.example` only.

---

## 3. Timed 2-Minute Video Walkthrough — Voiceover & Caption Cues

Designed for a steady 3-tab screen recording (~3–4 second pauses on each view so on-screen captions stay readable):

| Timestamp | Screen / Tab View | Voiceover Script | On-Screen Caption Cue |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:15** | **Tab 1 — GitHub `README.md`** (top title + Gate-1 chart) | *"This is GraphGuard-96 — One Manifest, Three Gates: a vibe-coded deterministic equity swing desk. Notice `book-b` in the filenames is simply our isolated strategy sleeve ID inside a multi-book desk."* | **GraphGuard-96** · One Manifest, Three Gates · Deterministic 96-Stock Desk |
| **0:15 – 0:28** | **Tab 1 — `README.md` Quickstart** (scroll slowly) | *"Anyone — including our instructor and classmates — can clone this repo offline with `.env.example` only, pass all 113 pytest guardrails (112 offline + 1 live-VM probe check), run the synthetic 96-stock ablation, and render a 1280×920 English decision card in under 5 minutes."* | **5-Min Offline Quickstart** · 99 Pytest Guardrails · Zero Live Secrets |
| **0:28 – 0:42** | **Tab 1 — `vibe-rebuild/`** (open `1_ONE_SHOT_MANIFEST.md` & `2_STEP_BY_STEP_VIBE_PROMPTS.md`) | *"Inside `vibe-rebuild/`, we packaged a single one-shot manifest plus five modular prompts for Cursor, Google Antigravity, Grok Build, or OpenCode — covering EMA20 pullback math, point-in-time NetworkX Rules A and B, PNG cards, bounded AI triage, and sanitized n8n templates."* | **Peer-Rebuildable Pack** · 1 Manifest + 5 Modular Vibe Prompts |
| **0:42 – 1:02** | **Tab 2 — n8n `Book B Telegram Callback` Canvas** (fit to screen, pause ~3s) | *"Switching to our live paper orchestration in n8n: here is the Telegram Approval Gate canvas. When I tap Approve or Reject during HKT lunch, it fires an instant callback toast in parallel with colored badge updates, logs to Sheets, and routes whole-share limit orders strictly to Alpaca Paper."* | **n8n Callback Gate** · Parallel Instant-Toast + Colored Badge HTTP Nodes |
| **1:02 – 1:15** | **Tab 2 — n8n Workflows List** (`4/4` active schedules, pause ~3s) | *"Returning to the workflow list, all 4 of 4 schedules are active across US Eastern and Hong Kong timezones — separating post-close scans, Telegram callbacks plus T+1 slippage audits, the 12:30 to 14:00 HKT lunch and EV auto-fallback window, and the 4x/day sheet health telemetry."* | **4/4 Active Workflows (147 Nodes)** · ET Post-Close + HKT Lunch Gate |
| **1:15 – 1:27** | **Tab 3 — Google Sheet `account_state`** (pause 3s) | *"Finally, our hybrid paper ledger in Google Sheets. `account_state` tracks daily NLV, SGOV T-Bill cash sweep excluded from equity slots, QQQ regime, and Gate-3 readiness progress."* | **Ledger Tab 1: `account_state`** · NLV · SGOV Sweep · Gate-3 Progress |
| **1:27 – 1:39** | **Tab 3 — Google Sheet `grok_live_feed`** (Row 2 newest-first, pause 4s) | *"Clicking `grok_live_feed`, Row 2 always surfaces newest-first runtime telemetry — showing bounded Tavily and Ollama Cloud risk triage alongside deterministic audit entries."* | **Ledger Tab 2: `grok_live_feed`** · Row 2 Newest-First Runtime Telemetry |
| **1:39 – 1:49** | **Tab 3 — Google Sheet `daily_orders`** (pause 3s) | *"`daily_orders` records every staged signal, whole-share limit and stop price, human or 14:00 HKT auto-fallback actor, and realized T+1 fill slippage against our 15-basis-point budget."* | **Ledger Tab 3: `daily_orders`** · Immutable Prices · T+1 Slippage Audit |
| **1:49 – 2:00** | **Tab 3 — Google Sheet `vm_health_snapshot`** (`17/17 HEALTHY`, pause 3s) | *"And `vm_health_snapshot` confirms 17 of 17 operational health checks green. Build-time AI wrote the code; runtime deterministic math and 113 tests guard the risk. Thanks for watching!"* | **Ledger Tab 4: `vm_health_snapshot`** · 17/17 HEALTHY · Paper-Only Lock |
````

---

## 10. Done Checklist

- [ ] All 29 paths in section 2 exist.
- [ ] `(cd engine && pytest -v)` collects 113 tests: 113 passed on the Engine VM; 112 passed and 1 skipped on a clean clone without `state/` and `data/`.
- [ ] `python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test` prints the 3-variant ablation table and `GATE 1 VERDICT`.
- [ ] `python engine/render_telegram_cards.py --mode lunch_decision --ticker MOD --qty 10 --ref-close 252.92 --stop-px 238.00 --risk-tier GREEN --comp-score 0.98125 --slot-tier BASE_1_4 --target-us-open-date 2026-12-29 --skip-broker --out-png /tmp/graphguard96_sample_card.png` exits 0 and writes a 1280×920 PNG.
- [ ] Rebuilding `engine/economic_graph.json` from section 4 matches SHA-256 `75ab20cbdcb032017464915131d2f68d588fbc2bf80db447c6d4ebf949d5c163`.
- [ ] Workflow JSON parses; node counts are 37, 47, 51, 12; the bundle contains 4 workflows.
- [ ] No real account number, API key, token, chat ID, sheet ID, ngrok host, or non-loopback IP is present.
