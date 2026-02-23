# Gemini Files API Classification Guide

This guide explains how to use Google's Gemini Files API to classify radiology reports efficiently.

## Overview

The Gemini Files API approach is recommended for large datasets (75MB+, 48K reports) because:
- **Upload once**: Upload the dataset file once using Files API
- **Reference in requests**: Reference the uploaded file URI in `generate_content` requests
- **Better performance**: Reduces request latency and improves efficiency
- **File retention**: Files are stored temporarily for 48 hours

## Setup

### 1. Install Dependencies

```bash
pip install google-genai>=0.2.0
```

### 2. Get API Key

Get your Gemini API key from: https://aistudio.google.com/app/apikey

### 3. Set Environment Variable

```bash
export GEMINI_API_KEY=your_api_key_here
```

## Usage

### Basic Usage

```bash
python3 run_gemini_files_classifier.py
```

This will:
1. Upload `data/reports.jsonl` using Files API
2. Send a single request to Gemini referencing the uploaded file
3. Parse predictions and save to `predictions.jsonl`

### Advanced Options

```bash
# Specify custom data file and output
python3 run_gemini_files_classifier.py \
    --data-file data/reports.jsonl \
    --output my_predictions.jsonl

# Use a different model
python3 run_gemini_files_classifier.py \
    --model gemini-1.5-pro

# Force batch processing mode (if single request fails)
python3 run_gemini_files_classifier.py \
    --use-batch-processing \
    --batch-size 100

# Specify API key directly
python3 run_gemini_files_classifier.py \
    --api-key your_api_key
```

## How It Works

### Step 1: Upload File

```python
classifier = GeminiFilesClassifier(api_key=api_key)
uploaded_file = classifier.upload_dataset("data/reports.jsonl")
```

The file is uploaded to Gemini's storage and returns a file reference.

### Step 2: Reference File in Request

```python
response = client.models.generate_content(
    model="gemini-3.1-pro-preview",
    contents=[
        uploaded_file,  # Reference uploaded file directly
        "Analyze all reports and classify each one..."
    ],
    config=types.GenerateContentConfig(
        temperature=0.0,
        response_mime_type="application/json",
        system_instruction=system_prompt
    )
)
```

Instead of sending 75MB of data inline, we reference the uploaded file URI.

### Step 3: Parse and Save Predictions

The response contains predictions for all reports, which are parsed and saved to `predictions.jsonl`.

## Processing Modes

### Single Request Mode (Default)

- Uploads file once
- Sends single request referencing the file
- Gemini processes all 48K reports in one go
- **Best for**: Most efficient, works if model can handle full dataset

### Batch Processing Mode (Fallback)

- Uploads file once
- Processes reports in batches (e.g., 100 at a time)
- Each batch references the uploaded file
- **Best for**: When single request fails due to context limits or timeouts

## Output Format

The output file `predictions.jsonl` contains one JSON object per line:

```json
{"id": "99c61ddad1971e4448fd72777585f61d1ba349c2", "prediction": 0, "confidence": 0.0}
{"id": "92139db356c9b3a32aa25761971e3a2338e73d37", "prediction": 1, "confidence": 0.95}
```

- `id`: Report ID (matches input file)
- `prediction`: 0 (negative) or 1 (positive - contains indeterminate nodule >= 6mm)
- `confidence`: Confidence score 0.0 to 1.0

## Troubleshooting

### File Upload Fails

- Check file size (should be < 2GB)
- Verify API key is set correctly
- Try using `text/plain` mime type if JSONL not supported

### Single Request Fails

- The script automatically falls back to batch processing
- Or use `--use-batch-processing` flag to force batch mode
- Reduce `--batch-size` if batches still fail

### Rate Limits

- Free tier: 5 requests/minute
- Paid tier: Higher limits (check Google Cloud pricing)
- Use `--use-batch-processing` with smaller `--batch-size` to reduce rate limit issues

### Model Not Found

- Check model name: `gemini-3.1-pro-preview`, `gemini-1.5-pro`, `gemini-1.5-flash`, etc.
- Some models may not support Files API - check Gemini documentation

## Comparison with Inline Approach

| Approach | Pros | Cons |
|----------|------|------|
| **Files API** (this approach) | Efficient for large files, upload once reuse many times, better performance | Requires file upload step |
| **Inline** (previous approach) | Simple, no upload needed | Sends full data in each request, slower for large files |

## File Retention

- Files uploaded via Files API are stored temporarily
- Default retention: 48 hours
- Files are automatically deleted after retention period
- For persistent storage, use Google Cloud Storage (GCS) and register files from there

## Next Steps

1. Run the classifier: `python3 run_gemini_files_classifier.py`
2. Check predictions: `head predictions.jsonl`
3. Evaluate results using `src/evaluator.py` if you have ground truth labels

## References

- [Gemini Files API Documentation](https://ai.google.dev/gemini-api/docs/files)
- [Google GenAI Python SDK](https://googleapis.github.io/python-genai/)
