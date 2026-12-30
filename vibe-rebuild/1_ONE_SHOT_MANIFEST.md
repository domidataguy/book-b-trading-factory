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
1. **Paper-Only Broker Lock:** `render_telegram_cards.py` and `export_homework_snapshot.py` assert `PAPER_HOST = "paper-api.alpaca.markets"` unconditionally before any broker GET. `gate2_daily_scan.py` sends requests to `ALPACA_PAPER_URL` from `.env` (template value `https://paper-api.alpaca.markets`) and does not contain a separate host-string assertion. Do not add one while regenerating, because that would change scanner logic.
2. **Account Guard From `.env`:** The expected paper account number is **not** hard-coded. Each of the three broker readers computes:

   `expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()`

   and enforces `account_number == expected_acct` **only** when `expected_acct` is non-empty and does not start with `("YOUR_", "REPLACE_")`. With the `.env.example` placeholder the account-number check is skipped. The paper-host assertion in the renderer and the homework exporter stays unconditional. Each module's `.env` loader stores every `KEY=VALUE` pair, so the new key is not filtered out. `export_homework_snapshot.py` imports `load_dotenv` from `gate2_daily_scan.py`.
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
| engine/gate2_daily_scan.py | 755 | d10a8abcea6e5a31ddf740c362e795580f41406cc3aa9ea09f150ca2c633bcd8 | 40591 |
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

All modules resolve `BASE_DIR = Path(__file__).resolve().parent`, so the same files run in `/opt/book-b` and in a clean clone. Runtime data lives in `state/` and `data/` beside the module and is never committed.

### 5.1 `engine/gate1_ab_backtest.py`
* `load_and_prepare_market_data`: `Volume < 1000` becomes NaN. Indicators:
  * `ema20 = close.ewm(span=20, adjust=False, min_periods=20).mean()`
  * `sma50 = close.rolling(50, min_periods=50).mean()`
  * `rs20`, `rs60` = stock `pct_change(n, fill_method=None)` minus QQQ `pct_change(n, fill_method=None)`
  * `atr14` = 14-day rolling mean of true range `max(H-L, |H-prevC|, |L-prevC|)`
  * `low3 = low.rolling(3, min_periods=1).min()`
  * Pullback `pb_signal`: `(sma50 > sma50.shift(5)) & (ema20 > sma50*0.98) & (low3 <= ema20*1.02) & (low3 >= ema20*0.97) & (close > ema20) & (close > high.shift(1))`
* Weekly `W-FRI` Top-12: `comp_score = 0.55*rs20.rank(pct=True) + 0.45*rs60.rank(pct=True)`, filtered to `close >= 0.97*sma50`, then `nlargest(12)`. Green regime iff `QQQ_close >= 0.99 * QQQ_sma50`.
* `BacktestConfig`: initial capital `50000`, one-way cost `15.0` bps, cash sweep yield `3.0%` above a `30%` NLV buffer, risk per trade `0.75%`, max single position `15%`, stop clamp `[2%, 8%]`, ATR stop multiple `2.2`, trim gain `9%`, start `2017-01-01`, OOS start `2022-01-01`, Gate-1 max OOS drawdown cap `16.5%`.
* `EconomicGraphGuard` enforces Rule A and Rule B point-in-time.
* CLI: `--graph` (default `economic_graph.json`), `--stocks-csv`, `--bench-csv`, `--start-date`, `--oos-start`, `--initial-capital`, `--cost-bps`, `--max-oos-dd-cap`, `--out-dir`, `--cli-check`, `--as-of` (default `2026-12-22`), `--candidate`, `--holdings`, `--untrimmed-count`, `--projected-exposure`, `--synthetic-self-test`.

### 5.2 `engine/gate2_daily_scan.py`
* Daily post-close scanner and zero-rewrite adapter over Gate-1 math. NYSE holiday and early-close calendar, incremental Alpaca bar sync into `state/`, SGOV excluded from equity slots, Top-12 leaders, signal evaluation, broker reconciliation.
* `.env` loader reads every `KEY=VALUE` line, so `ALPACA_EXPECTED_ACCOUNT` is available in the returned dict. Required keys: `APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`, `ALPACA_PAPER_URL`.
* `fetch_broker_state` applies the `.env` account guard in invariant 2. On mismatch it raises `RuntimeError`, and the error text does not echo the configured account value.
* CLI: `--as-of YYYY-MM-DD`, `--skip-sync`, `--json`.

### 5.3 `engine/gate2_auto_decider.py`
* Deterministic 14:00 HKT fallback. Never contacts the broker. `broker_mode = "paper_only"`, `decision_actor = "AUTO_2PM_FALLBACK"`. Never changes `qty`, `limit_px`, or `stop_px`.
* Veto order: RED or earnings within 5 sessions; `abs(max_paper_dd_pct) >= 6.0` or `ops_error_count > 0`; invalid sizing (`qty <= 0`, `ref_close <= 0`, `stop_pct <= 0` or `> 8.01%`, risk `> 0.76%` of NLV); GREEN requires `comp_score >= 0.80`; YELLOW requires `comp_score >= 0.88`, `stop_pct <= 6.5%`, and tail verdict `OK`.
* `ev_score = round(0.50*comp + 0.35*min(1.0, (0.09/stop_pct)/2.25) + (0.15 if slot_tier == "ORTHOGONAL_5_6" else 0.0), 4)`.
* Rank by `(-ev_score, -comp_score, ticker)`; daily cluster cap `2`.
* CLI: `--candidates-json`, `--readiness-state`, `--nlv`, `--max-approvals`, `--compact`.

### 5.4 `engine/gate3_readiness_service.py`
* `Gate3Thresholds`: 63 trading days, 20 closed trades, 6 orthogonal trades, profit factor 1.20, mean slippage 15.0 bps, drawdown cap 8.0%, 0 ops errors.
* CLI: `--state-json`, `--demo-day2`, `--call-ollama`, `--send-telegram`. Offline fallback briefing when no Ollama key is set.

### 5.5 `engine/render_telegram_cards.py`
* Read-only `1280×920` dark-slate English PNG cards: `morning_dashboard`, `status_dashboard`, `lunch_decision`. `PAPER_HOST = "paper-api.alpaca.markets"` is checked unconditionally. `fetch_broker_readonly` applies the `.env` account guard; a mismatch warns and returns no broker snapshot.
* Constants: `HKD_PER_USD = 7.80`, `MAX_SLOTS = 6`, `DD_CAP_PCT = 8.0`, `TARGET_GAIN = 0.09`.
* CLI: `--mode` (required; `morning_dashboard`, `status_dashboard`, `lunch_decision`), `--out-png`, `--input-json`, `--skip-broker`, `--ticker`, `--qty`, `--ref-close`, `--stop-px`, `--risk-tier`, `--comp-score`, `--slot-tier`, `--target-us-open-date`.
* stdout is one JSON object including `png_path`, `html_caption`, and `parity`.

### 5.6 `engine/export_homework_snapshot.py`
* Evidence snapshot for 2026-12-23 .. 2027-01-07 (target 10 sessions), holiday proof for 2027-01-01, Top-12 rotation, order/slippage table, Gate-3 scorecard, and the plain-English comparison block. Writes JSON + Markdown atomically. GET-only broker access with the unconditional paper-host check and the `.env` account guard. A mismatch raises and refuses.
* CLI: `--readiness-state`, `--top12-state`, `--sheet-json`, `--out-json`, `--out-md`, `--skip-broker`, `--print-md`, `--json`, `--today`.

### 5.7 `engine/vm_health_probe.py`
* Read-only health probe. Default base is the module directory (`/opt/book-b` on the VM).
* `classify`: CRITICAL if disk used `> 85%`, RAM available `< 200` MB, ops errors `> 0`, broker mode not `paper_only`, venv missing, or data CSVs missing. WARN if disk used `> 75%` or RAM available `< 350` MB. Otherwise HEALTHY.
* JSON keys: `timestamp_hkt`, `uptime_hours`, `cpu_load`, `cpu_load_1m_5m_15m`, `ram_avail_mb`, `swap_free_mb`, `disk_free_gb`, `disk_used_pct`, `venv_ok`, `data_csvs_ok`, `stocks_last_date`, `benchmarks_last_date`, `readiness_as_of_date`, `top12_rebalance_date`, `broker_mode`, `paper_trading_days`, `ops_error_count`, `overall_status`.
* CLI: `--json`, `--base-dir`.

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

Clean-clone accommodations: card tests fall back to built-in Top-12 and OHLCV fixtures when `state/` is absent; the homework export test supplies temporary state files; the live probe test is skipped when `state/` or `data/` is missing.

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
* `docs/REPLICATION_MANIFEST.md` — short English runtime replication rules.
* `docs/SYSTEM_DESIGN_MANIFEST.md` — system design and the live-vs-backtest comparison description.
* `vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md` — five modular prompts.
* `vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md` — build log and 2-minute demo script.
* `vibe-rebuild/1_ONE_SHOT_MANIFEST.md` — this spec. Copy this file as given. It is the regeneration source and cannot embed itself.

The graph inventory is lossless. Python, workflow JSON, Markdown, and YAML are specified by contract, counts, node lists, and hashes, not by embedding every source byte. An agent following only the prose will produce functionally equivalent files whose hashes may differ from the table in section 2.

---

## 10. Done Checklist

- [ ] All 29 paths in section 2 exist.
- [ ] `(cd engine && pytest -v)` collects 113 tests: 113 passed on the Engine VM; 112 passed and 1 skipped on a clean clone without `state/` and `data/`.
- [ ] `python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test` prints the 3-variant ablation table and `GATE 1 VERDICT`.
- [ ] `python engine/render_telegram_cards.py --mode lunch_decision --ticker MOD --qty 10 --ref-close 252.92 --stop-px 238.00 --risk-tier GREEN --comp-score 0.98125 --slot-tier BASE_1_4 --target-us-open-date 2026-12-29 --skip-broker --out-png /tmp/graphguard96_sample_card.png` exits 0 and writes a 1280×920 PNG.
- [ ] Rebuilding `engine/economic_graph.json` from section 4 matches SHA-256 `75ab20cbdcb032017464915131d2f68d588fbc2bf80db447c6d4ebf949d5c163`.
- [ ] Workflow JSON parses; node counts are 37, 47, 51, 12; the bundle contains 4 workflows.
- [ ] No real account number, API key, token, chat ID, sheet ID, ngrok host, or non-loopback IP is present.
