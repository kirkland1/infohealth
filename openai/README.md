# OpenAI Implementation

This folder contains the OpenAI-based feature extraction and classification pipeline.

## Structure

```
openai/
├── src/
│   ├── main.py                        # Main pipeline (feature extraction + ML)
│   ├── llm_extractor.py               # OpenAI-only feature extractor
│   ├── generate_predictions.py        # Generate predictions from trained model
│   ├── compare_chatgpt_predictions.py # Compare with ChatGPT predictions
│   └── review_discrepancies.py        # Review prediction discrepancies
├── output/
│   └── (predictions would be saved here)
└── docs/
    └── GET_CHATGPT_PREDICTIONS.md     # ChatGPT comparison guide
```

## Approach

This implementation uses a **two-stage pipeline**:

1. **Feature Extraction**: Uses OpenAI GPT models to extract structured features from reports
2. **ML Classification**: Trains a Random Forest/Gradient Boosting model on extracted features

## Usage

```bash
# Set API key
export OPENAI_API_KEY=your_api_key

# Run full pipeline
python3 src/main.py \
    --data ../data/reports.jsonl \
    --llm-provider openai \
    --llm-model gpt-4o-mini \
    --output output/predictions.jsonl

# Generate predictions from existing features
python3 src/generate_predictions.py
```

## Features

- Multi-provider support (OpenAI, Anthropic, Google, Groq)
- Feature extraction with checkpointing
- ML model training (Random Forest, Gradient Boosting, Logistic Regression)
- Validation split evaluation

## Dependencies

Requires utilities from `../utils/src/`:
- `data_loader.py`
- `ml_classifier.py`
- `evaluator.py`
