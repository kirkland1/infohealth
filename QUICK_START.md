# Quick Start Guide

## Current Implementation: Gemini ⭐

The **Gemini implementation** is the current, production-ready solution with complete predictions.

### Run Classification

```bash
cd gemini
export GEMINI_API_KEY=your_api_key
python3 run_gemini_files_classifier.py
```

### Analyze Results

```bash
cd gemini
python3 analyze_gemini_predictions.py --reports ../data/reports.jsonl
```

### Results Location

- **Predictions**: `gemini/output/predictions.jsonl`
- **Analysis**: `gemini/docs/RESULTS_AND_ANALYSIS.md`
- **Samples for Review**: `gemini/output/positive_samples_for_review.json`

## Results Summary

- ✅ **48,531 reports processed**
- ✅ **1,642 positive predictions (3.38%)**
- ✅ **Expected: 4.00%** (within acceptable range)
- ✅ **High confidence**: Mean 0.936 for positives

## Other Implementations

### OpenAI (Legacy)

```bash
cd openai
export OPENAI_API_KEY=your_key
python3 src/main.py --data ../data/reports.jsonl --llm-provider openai
```

### Anthropic (Legacy)

```bash
cd anthropic
export ANTHROPIC_API_KEY=your_key
cd ../openai
python3 src/main.py --llm-provider anthropic
```

## Project Structure

See `PROJECT_STRUCTURE.md` for detailed organization.

## Documentation

- **Gemini**: `gemini/docs/` - Complete documentation and results
- **OpenAI**: `openai/docs/` - Usage guides
- **Anthropic**: `anthropic/docs/` - Model info and troubleshooting
- **Utils**: `utils/docs/` - Architecture and validation guides
