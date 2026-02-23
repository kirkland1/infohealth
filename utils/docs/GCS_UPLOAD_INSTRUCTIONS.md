# GCS Upload Instructions for Gemini Batch API

## Quick Upload

If you've already created a GCS bucket, upload the batch file:

```bash
# From project root
gsutil cp gemini_batch_requests.jsonl gs://your-bucket-name/
```

## Configure Submit Script

After uploading, set these environment variables:

```bash
export GCS_BUCKET="your-bucket-name"
export GCS_BATCH_FILE="gemini_batch_requests.jsonl"  # Optional, defaults to this name
```

Then run:

```bash
cd src
python3 submit_gemini_batch_native.py
```

The script will:
1. ✅ Check if file exists in GCS
2. ✅ Use GCS path automatically
3. ✅ Submit batch job with GCS source

## Alternative: Use Local File

If you prefer to use the local file (no GCS upload needed):

```bash
cd src
python3 submit_gemini_batch_native.py
```

The script will automatically use the local file if `GCS_BUCKET` is not set.

## Verify Upload

Check that file is in GCS:

```bash
gsutil ls gs://your-bucket-name/gemini_batch_requests.jsonl
```

## File Size

The batch file is typically 50-100 MB. GCS upload usually takes a few minutes.

## Next Steps After Upload

1. **Set environment variables** (if using GCS):
   ```bash
   export GCS_BUCKET="your-bucket-name"
   ```

2. **Submit batch job**:
   ```bash
   cd src
   python3 submit_gemini_batch_native.py
   ```

3. **Check status** (later):
   ```bash
   python3 check_gemini_batch_status.py
   ```

4. **Process results** (when completed):
   ```bash
   python3 process_gemini_batch_results.py
   ```
