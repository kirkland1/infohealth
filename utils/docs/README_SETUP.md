# Setup Instructions

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Set up OpenAI API key:
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key: `OPENAI_API_KEY=sk-...`
   - Or export it as an environment variable: `export OPENAI_API_KEY=sk-...`

## Usage

### Full Pipeline (Extract → Train → Predict)

Run the complete pipeline:
```bash
cd src
python main.py --data ../data/reports.jsonl --output ../predictions.jsonl
```

### Step-by-Step Execution

1. **Extract features only** (useful for large datasets or debugging):
```bash
python main.py --extract-only --data ../data/reports.jsonl
```

2. **Train model on extracted features**:
```bash
python main.py --train-only --features-file ../features/train_features.json --model-file ../models/nodule_classifier.pkl
```

3. **Generate predictions** (using saved model):
```bash
python main.py --features-file ../features/all_features.json --model-file ../models/nodule_classifier.pkl --output ../predictions.jsonl
```

### Options

- `--data`: Path to reports.jsonl (default: `data/reports.jsonl`)
- `--output`: Output predictions file (default: `predictions.jsonl`)
- `--val-ratio`: Validation set ratio (default: 0.2)
- `--model-type`: ML model type - `random_forest`, `gradient_boosting`, or `logistic` (default: `random_forest`)
- `--llm-model`: OpenAI model for extraction (default: `gpt-4o-mini`)
- `--batch-size`: Batch size for LLM extraction (default: 10)
- `--features-file`: Load features from JSON file instead of extracting
- `--model-file`: Path to save/load model (default: `models/nodule_classifier.pkl`)
- `--skip-validation`: Skip validation split evaluation

### Example: Using Different Models

```bash
# Use gradient boosting classifier
python main.py --model-type gradient_boosting

# Use GPT-4 for feature extraction (more expensive but potentially better)
python main.py --llm-model gpt-4
```

## Project Structure

```
InfoHealth/
├── data/
│   └── reports.jsonl          # Input radiology reports
├── src/
│   ├── main.py                 # Main pipeline script
│   ├── data_loader.py          # Data loading utilities
│   ├── llm_extractor.py        # OpenAI-based feature extraction
│   ├── ml_classifier.py        # ML classification models
│   ├── evaluator.py            # Evaluation metrics
│   └── utils/
│       └── pdf_reader.py       # PDF reading utilities
├── guidelines/                 # ACR guidelines PDF
├── models/                     # Saved ML models (created at runtime)
├── features/                   # Extracted features (created at runtime)
├── predictions.jsonl           # Output predictions
├── requirements.txt            # Python dependencies
└── README.md                   # Project description
```

## Notes

- The pipeline creates a 20% validation split by default for evaluation
- Features are saved to `features/` directory for reuse
- Models are saved to `models/` directory
- The system uses `gpt-4o-mini` by default for cost efficiency, but you can use `gpt-4` for potentially better extraction quality
