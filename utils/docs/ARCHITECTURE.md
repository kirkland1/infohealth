# Solution Architecture

## Overview

This solution implements a hybrid LLM + ML approach for classifying radiology reports as containing indeterminate pulmonary nodules >= 6mm (positive class) or not (negative class).

## Architecture Components

### 1. **LLM Feature Extraction** (`src/llm_extractor.py`)

Uses OpenAI's GPT models to extract structured features from unstructured radiology report text.

**Key Features Extracted:**
- Nodule presence and type (solid, part-solid, ground-glass)
- Size measurements (max, average, >= 6mm check)
- Stability information (2-year for solid/part-solid, 5-year for GGN)
- Benign indicators (calcification type, macroscopic fat, perifissural/triangular)
- Exclusion criteria (known malignancy, Lung-RADS, CPT 71271)
- Multiple nodules flag

**Why LLM?**
- Handles unstructured text with medical terminology
- Extracts nuanced information (e.g., "stable over 2 years" vs "no change")
- Handles variations in reporting style
- Can identify implicit information (e.g., "no prior comparison" implies not stable)

### 2. **ML Classification** (`src/ml_classifier.py`)

Trains a machine learning classifier on the extracted features to make final predictions.

**Model Options:**
- **Random Forest** (default): Handles non-linear relationships, feature interactions
- **Gradient Boosting**: Strong performance on structured data
- **Logistic Regression**: Interpretable, fast, good baseline

**Features:**
- Handles class imbalance (4% positive) using `class_weight='balanced'`
- One-hot encoding for categorical features
- Missing value handling
- Rule-based label generation for training data

**Why ML after LLM?**
- Cost efficiency: Train once, predict many times
- Speed: ML inference is much faster than LLM calls
- Consistency: ML provides deterministic predictions
- Fine-tuning: Can optimize precision/recall tradeoffs

### 3. **Rule-Based Label Generation**

The `_apply_classification_rules()` method implements ACR guidelines to generate training labels:

1. **Pulmonary nodule present**
2. **Size >= 6mm** (average or maximum)
3. **Not stable** (no 2-year stability for solid/part-solid, no 5-year for GGN)
4. **Not clearly benign** (no complete/central/ring calcification, no fat, not perifissural < 1cm)
5. **Not in context of known malignancy**
6. **Not lung cancer screening** (no Lung-RADS/CPT 71271)

### 4. **Evaluation** (`src/evaluator.py`)

Implements comprehensive evaluation metrics:
- **AUROC** (primary): Ranking quality
- **F1 Score**: Balance of precision and recall
- **Precision**: Of flagged reports, how many are actually positive
- **Recall**: Of positive reports, how many are found
- Confusion matrix and class distribution analysis

### 5. **Pipeline** (`src/main.py`)

Orchestrates the entire workflow:
1. Load reports from JSONL
2. Create train/validation split
3. Extract features using LLM (or load from cache)
4. Train ML classifier
5. Evaluate on validation set
6. Generate predictions for all reports

**Flexible Execution:**
- `--extract-only`: Extract features without training
- `--train-only`: Train on pre-extracted features
- `--features-file`: Load features from JSON
- `--model-file`: Save/load trained models

## Data Flow

```
reports.jsonl
    ↓
[Data Loader] → train_reports, val_reports
    ↓
[LLM Extractor] → structured_features (JSON)
    ↓
[ML Classifier] → predictions + confidence
    ↓
[Evaluator] → metrics (AUROC, F1, Precision, Recall)
    ↓
predictions.jsonl
```

## Design Decisions

### 1. **Hybrid Approach**
- **LLM for extraction**: Handles unstructured text complexity
- **ML for classification**: Provides cost-effective, fast inference

### 2. **Feature Engineering**
- Structured extraction makes features interpretable
- One-hot encoding preserves categorical information
- Missing values handled explicitly (not imputed)

### 3. **Class Imbalance Handling**
- `class_weight='balanced'` in ML models
- Focus on AUROC (ranking) rather than accuracy
- Precision/recall metrics for actionable insights

### 4. **Validation Strategy**
- 20% validation split by default
- Rule-based labels for evaluation (no ground truth needed)
- Comprehensive metrics for model selection

### 5. **Modularity**
- Separate modules for each component
- Easy to swap LLM models or ML classifiers
- Features can be cached and reused

## Cost Considerations

**LLM Costs** (using gpt-4o-mini):
- ~48,500 reports × ~$0.00015 per report ≈ **$7.28** for full extraction
- Can be reduced by:
  - Using smaller models
  - Caching features
  - Sampling for training

**ML Training**:
- Negligible cost (runs locally)
- Fast inference (< 1ms per report)

## Performance Expectations

Given the 4% positive class prevalence:
- **High recall** is critical (don't miss positive cases)
- **Precision** can be optimized via threshold tuning
- **AUROC** should be > 0.85 for a good model
- **F1** balances precision/recall tradeoff

## Future Improvements

1. **Fine-tuning**: Use validation set to tune hyperparameters
2. **Ensemble**: Combine multiple models for better performance
3. **Threshold optimization**: Find optimal decision threshold for precision/recall
4. **Feature refinement**: Add more nuanced features based on guidelines PDF
5. **Active learning**: Use model confidence to prioritize manual review
6. **Domain-specific LLM**: Fine-tune on radiology reports for better extraction
