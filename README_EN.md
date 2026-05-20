# MDT Timeline Aligner

## Product Positioning

A dedicated tool for the Medical Affairs Office / Consultation Coordinator: input multi-disciplinary team (MDT) consultation records, automatically detect logical timeline conflicts between conclusions, and output a conflict report PDF with timeline visualization for the Medical Affairs Office to archive and follow up.

## Core Features

- **Timeline Conflict Detection**: Supports cycle detection (circular dependencies) and reverse sequence detection (timestamp violations)
- **Fallback Path**: Automatically switches to regex matching when LLM is unavailable
- **Visualization Output**: Timeline chart (matplotlib) + conflict report PDF (ReportLab)
- **CLI Delivery**: One command to complete the entire workflow

## Minimum Data Contract

Input JSON fields:

| Field | Type | Description |
|-------|------|-------------|
| `consult_id` | string | Unique consultation record identifier |
| `dept_name` | string | Department/specialty name |
| `doctor_name` | string | Attending physician name |
| `input_time` | string | ISO8601 timestamp |
| `record_content` | string | Consultation conclusion body |
| `dependency_mention` | string/null | Dependency description (e.g., "pending B department's opinion") |

## MVP Acceptance Story

Input an MDT consultation JSON package involving 4 specialties → System outputs "3 logical timeline contradictions found" report → Based on this, the committee confirms with relevant departments, and the Medical Affairs Office archives.

## Tech Stack

- Python 3.10+
- ReportLab (PDF generation)
- matplotlib (timeline visualization)
- Pydantic (data validation)
- LLM API (dependency extraction, fallback to regex)

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# Prepare .env (optional, LLM mode)
# ANTHROPIC_API_KEY=sk-...

# Run (standard mode)
python -m src.main --input data/sample_mdt_4dept.json --output ./output

# Run (regex fallback mode, disable LLM)
python -m src.main --input data/sample_mdt_4dept.json --output ./output --no-llm
```

## Output Description

- `output/conflict_report.pdf`: Conflict report with conflict list and statistical summary
- `output/timeline.png`: Timeline visualization chart, red nodes indicate conflict points

## Project Structure

```
mdt-timeline-aligner/
├── src/
│   ├── parser/       # Data parsing module
│   ├── engine/       # Conflict detection engine
│   └── output/       # Report generation module
├── data/             # Sample data
├── tests/            # Test suite
├── README.md
└── requirements.txt
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
