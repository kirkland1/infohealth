# Gemini Implementation

This folder contains the Gemini-based classification implementation using Google's Files API.

## Structure

```
gemini/
├── src/
│   └── gemini_files_classifier.py    # Main classifier implementation
├── output/
│   └── predictions.jsonl              # Final predictions (48,531 reports)
├── docs/
│   ├── GEMINI_FILES_API_GUIDE.md      # Usage guide
│   ├── GEMINI_FILES_API_SUMMARY.md    # Quick reference
│   ├── PROMPTS_USED.md                # Prompt documentation
│   ├── RESULTS_AND_ANALYSIS.md        # Comprehensive results analysis
│   ├── EXECUTIVE_SUMMARY.md           # Executive summary
│   └── ANALYZE_PREDICTIONS_GUIDE.md   # Validation guide
├── run_gemini_files_classifier.py     # Main runner script
└── analyze_gemini_predictions.py      # Analysis tool
```

## Quick Start

```bash
# Set API key
export GEMINI_API_KEY=your_api_key

# Run classifier
python3 run_gemini_files_classifier.py

# Analyze results
python3 analyze_gemini_predictions.py --reports ../data/reports.jsonl
```

## Results

- **Total Reports**: 48,531
- **Positive Predictions**: 1,642 (3.38%)
- **Expected Rate**: 4.00%
- **Model**: gemini-2.5-flash-lite (no rate limits)

## Key Features

- Uses Gemini Files API for efficient large file processing
- Batch processing with automatic checkpointing
- Resumable from interruptions
- High confidence scores (mean: 0.936 for positives)

See `docs/RESULTS_AND_ANALYSIS.md` for detailed analysis.
