# Utilities

This folder contains shared utilities used across all provider implementations.

## Structure

```
utils/
├── src/
│   ├── data_loader.py                 # Data loading utilities
│   ├── evaluator.py                   # Evaluation metrics
│   ├── ml_classifier.py               # ML model (Random Forest, etc.)
│   ├── analyze_discrepancies.py       # Discrepancy analysis
│   ├── analyze_missing_cases.py       # Missing case analysis
│   ├── compare_predictions.py         # Prediction comparison
│   ├── create_validation_samples.py   # Create validation samples
│   ├── format_validation_prompt.py   # Format validation prompts
│   ├── test_improved_extraction.py    # Test extraction improvements
│   ├── list_jobs.py                  # List batch jobs
│   └── pdf_reader.py                 # PDF reading utilities
├── docs/
│   ├── ARCHITECTURE.md                # System architecture
│   ├── VALIDATION_STRATEGY.md         # Validation approach
│   ├── TESTING_GUIDE.md               # Testing guide
│   ├── PERFORMANCE_TIPS.md            # Performance optimization
│   └── (various troubleshooting guides)
└── test_setup.py                     # Setup testing
```

## Key Utilities

### Data Loading (`data_loader.py`)
- Load reports from JSONL
- Create train/validation splits
- Save predictions

### Evaluation (`evaluator.py`)
- Compute metrics (AUROC, F1, Precision, Recall)
- Confusion matrix
- Classification reports

### ML Classifier (`ml_classifier.py`)
- Random Forest
- Gradient Boosting
- Logistic Regression
- Rule-based label generation

## Usage

These utilities are imported by provider-specific implementations:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "utils" / "src"))

from data_loader import load_reports, save_predictions
from evaluator import Evaluator
from ml_classifier import NoduleClassifier
```

## Documentation

See `docs/` folder for:
- Architecture details
- Validation strategies
- Testing guides
- Troubleshooting guides
