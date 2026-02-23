# Quick Fix: Wrong Account Authentication

## The Problem

- `gcloud auth list` shows `selvanvrajan@gmail.com` is active ✅
- But Python SDK is using `selvan.rajan@toptal.com` ❌

**Reason:** Application default credentials are separate from gcloud default account.

## Quick Fix

Run this command:

```bash
gcloud auth application-default login --account=selvanvrajan@gmail.com
```

This will:
1. Open a browser
2. Ask you to sign in with `selvanvrajan@gmail.com`
3. Grant permissions
4. Save credentials for Python SDK

## Verify It Worked

Test GCS access:

```bash
gsutil ls gs://radilens/
```

If this works, the Python script will work too.

## Then Run Submit Script

```bash
cd src
python3 submit_gemini_batch_native.py
```

## Why This Happens

- **gcloud CLI** uses: `gcloud config set account`
- **Python SDKs** use: `gcloud auth application-default login`
- They are **separate** authentication systems!

The `google-cloud-storage` library uses application default credentials, not the gcloud default account.
