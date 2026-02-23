# MLE Take-Home: Pulmonary Nodule Classification

## Background

The ACR Indeterminate Lung Nodule Appropriate Recommendation Rate is a quality measure that tracks whether radiologists make appropriate follow-up recommendations for indeterminate pulmonary nodules. The first step in computing this measure is identifying the **denominator**: reports that describe one or more indeterminate lung nodules >= 6mm.

See `guidelines/` for the full ACR measure specification (PDF).

## Task

Build a system that identifies the denominator population — classifying each radiology report as:

- **1** — contains an indeterminate pulmonary nodule >= 6mm (denominator case)
- **0** — does not (excluded)

## Data

- `data/reports.jsonl` — ~48,500 de-identified radiology reports. Each line is `{"id": "<study_sha>", "text": "<report_text>"}`
- `guidelines/` — ACR RFU Indeterminate Lung Nodule measure specification (PDF)

## Project Structure

This project contains implementations for multiple LLM providers:

- **`gemini/`** ⭐ - Current implementation using Gemini Files API (complete predictions available)
- **`openai/`** - OpenAI-based feature extraction + ML pipeline
- **`anthropic/`** - Anthropic Claude implementation
- **`utils/`** - Shared utilities (data loading, evaluation, ML models)

See `PROJECT_STRUCTURE.md` for detailed organization.

## What to Submit

A file `predictions.jsonl` where each line is:

```json
{"id": "<study_sha>", "prediction": 0 or 1, "confidence": 0.0-1.0}
```

One prediction per report. The `id` must match the IDs in `data/reports.jsonl`.

**Note**: Predictions are located at `gemini/output/predictions.jsonl` (complete, 48,531 predictions).

## Evaluation

Your predictions will be evaluated on:

| Metric | What it measures |
|--------|-----------------|
| **AUROC** | Ranking quality (primary metric) |
| **F1** | Balance of precision and recall |
| **Precision** | Of the reports you flag, how many actually have trackable nodules |
| **Recall** | Of reports with trackable nodules, how many you find |

The positive class prevalence is approximately **4%**, so accuracy alone is not informative.

## Guidelines Summary

A report is **positive (1)** if it describes a nodule that is:

1. **Pulmonary** (solid, part-solid, or ground-glass)
2. **>= 6mm** average diameter
3. **Not stable** (solid/part-solid: no demonstrated stability over 2 years; GGN: 5 years)
4. **Not clearly benign** (no complete/central/ring calcification, no macroscopic fat, not a perifissural/triangular nodule < 1cm)
5. **Not in the context of known malignancy** or active lung cancer treatment
6. **Not a lung cancer screening exam** (no "Lung-RADS" / CPT 71271)

See `./guidelines` for the full ACR measure definitions and Fleischner Society tables.

## Constraints

- **Time**: 4 hours
- **Compute**: Use whatever resources you have available
- **LLM usage**: Permitted and expected — this is a practical engineering task
- **Libraries**: Any

## What We're Looking For

1. **Problem decomposition** — How you break down the clinical criteria into something computable
2. **Engineering quality** — Clean, reproducible code with clear documentation
3. **Evaluation rigor** — How you reason about performance
4. **Tradeoff awareness** — Precision vs recall, cost vs accuracy, latency vs quality
