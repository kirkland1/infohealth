# Project Structure

This document describes the reorganized project structure with provider-specific folders.

## Directory Structure

```
InfoHealth/
├── README.md                          # Main project README
├── requirements.txt                   # Dependencies
│
├── data/                              # Input data
│   └── reports.jsonl                  # 48,531 radiology reports
│
├── guidelines/                        # ACR guidelines (PDF)
│
├── gemini/                            # Gemini Implementation ⭐ (Current)
│   ├── README.md                      # Gemini-specific README
│   ├── run_gemini_files_classifier.py # Main runner script
│   ├── analyze_gemini_predictions.py  # Analysis tool
│   ├── src/
│   │   └── gemini_files_classifier.py # Classifier implementation
│   ├── output/
│   │   └── predictions.jsonl          # Final predictions (48,531 reports)
│   └── docs/
│       ├── GEMINI_FILES_API_GUIDE.md
│       ├── GEMINI_FILES_API_SUMMARY.md
│       ├── PROMPTS_USED.md
│       ├── RESULTS_AND_ANALYSIS.md
│       ├── EXECUTIVE_SUMMARY.md
│       └── ANALYZE_PREDICTIONS_GUIDE.md
│
├── openai/                            # OpenAI Implementation
│   ├── README.md
│   ├── src/
│   │   ├── main.py                    # Main pipeline
│   │   ├── llm_extractor.py           # OpenAI-only extractor
│   │   ├── generate_predictions.py    # Generate from ML model
│   │   ├── compare_chatgpt_predictions.py
│   │   └── review_discrepancies.py
│   ├── output/                        # (predictions would go here)
│   └── docs/
│       └── GET_CHATGPT_PREDICTIONS.md
│
├── anthropic/                         # Anthropic Implementation
│   ├── README.md
│   ├── test_anthropic.py
│   ├── src/
│   │   └── llm_extractor_multi.py     # Multi-provider extractor
│   ├── output/                        # (predictions would go here)
│   └── docs/
│       ├── ANTHROPIC_MODELS.md
│       └── ANTHROPIC_RATE_LIMIT_FIX.md
│
└── utils/                             # Shared Utilities
    ├── README.md
    ├── test_setup.py
    ├── src/
    │   ├── data_loader.py             # Data loading utilities
    │   ├── evaluator.py               # Evaluation metrics
    │   ├── ml_classifier.py           # ML models
    │   ├── analyze_discrepancies.py
    │   ├── analyze_missing_cases.py
    │   ├── compare_predictions.py
    │   ├── create_validation_samples.py
    │   ├── format_validation_prompt.py
    │   ├── test_improved_extraction.py
    │   ├── list_jobs.py
    │   └── pdf_reader.py
    └── docs/
        ├── ARCHITECTURE.md
        ├── VALIDATION_STRATEGY.md
        ├── TESTING_GUIDE.md
        ├── PERFORMANCE_TIPS.md
        ├── RATE_LIMIT_GUIDE.md
        └── (various troubleshooting guides)
```

## Current Implementation

**⭐ Gemini Implementation** (`gemini/`) is the current, production-ready implementation:
- Uses Gemini Files API
- Direct LLM classification (no ML model needed)
- Complete predictions: `gemini/output/predictions.jsonl`
- Results: 1,642 positives (3.38%)

## Usage

### Gemini (Current Implementation)

```bash
cd gemini
export GEMINI_API_KEY=your_key
python3 run_gemini_files_classifier.py
python3 analyze_gemini_predictions.py --reports ../data/reports.jsonl
```

### OpenAI (Legacy Implementation)

```bash
cd openai
export OPENAI_API_KEY=your_key
python3 src/main.py --data ../data/reports.jsonl --llm-provider openai
```

### Anthropic (Legacy Implementation)

```bash
cd anthropic
export ANTHROPIC_API_KEY=your_key
cd ../openai
python3 src/main.py --llm-provider anthropic
```

## File Organization Rationale

- **Provider-specific folders**: Each LLM provider has its own folder with implementation, output, and docs
- **Shared utilities**: Common code (data loading, evaluation, ML models) in `utils/`
- **Clear separation**: Easy to find provider-specific code and compare implementations
- **Modular**: Each provider folder is self-contained with its own README

## Import Paths

Provider implementations import utilities like this:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "utils" / "src"))

from data_loader import load_reports
from evaluator import Evaluator
```

## Output Files

- **Gemini**: `gemini/output/predictions.jsonl` (complete, 48,531 predictions)
- **OpenAI**: Would be in `openai/output/` if generated
- **Anthropic**: Would be in `anthropic/output/` if generated
