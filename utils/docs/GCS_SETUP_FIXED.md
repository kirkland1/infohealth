# GCS Setup - Fixed Instructions

## Issue Fixed

The Gemini Batch API **requires GCS storage** - it cannot use local files directly. The script now:
1. ✅ Automatically uploads local file to GCS if not already there
2. ✅ Uses GCS path for batch submission
3. ✅ Handles bucket name correctly (removes `gs://` prefix if present)

## Quick Setup

### Step 1: Set Environment Variables

```bash
export GCS_BUCKET="radilens"  # Just the bucket name, no gs:// prefix
export GCS_BATCH_FILE="inputs/gemini_batch_requests.jsonl"  # Your path in bucket
export GOOGLE_CLOUD_PROJECT="your-project-id"  # Optional but recommended
```

### Step 2: Run Submit Script

```bash
cd src
python3 submit_gemini_batch_native.py
```

The script will:
- ✅ Check if file exists in GCS
- ✅ If not, automatically upload the local file
- ✅ Submit batch job using GCS path

## Your Current Setup

Based on your error, you have:
- Bucket: `radilens`
- Path: `inputs/gemini_batch_requests.jsonl`

**Set these:**
```bash
export GCS_BUCKET="radilens"
export GCS_BATCH_FILE="inputs/gemini_batch_requests.jsonl"
export GOOGLE_CLOUD_PROJECT="your-project-id"  # If you have one
```

Then run:
```bash
cd src
python3 submit_gemini_batch_native.py
```

## Manual Upload (Alternative)

If you prefer to upload manually first:

```bash
# Upload file
gsutil cp gemini_batch_requests.jsonl gs://radilens/inputs/

# Then set environment variables and run submit script
export GCS_BUCKET="radilens"
export GCS_BATCH_FILE="inputs/gemini_batch_requests.jsonl"
cd src
python3 submit_gemini_batch_native.py
```

## Verify GCS Access

Test that you can access your bucket:

```bash
gsutil ls gs://radilens/
```

If this works, the script should work too.
