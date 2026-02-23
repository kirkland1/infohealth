# Fix Authentication - Wrong Google Account

## Problem

The script is using `selvan.rajan@toptal.com` but you need `selvanvrajan@gmail.com`.

## Solution: Switch to Correct Account

### Option 1: Switch Default Account (Recommended)

```bash
# List all authenticated accounts
gcloud auth list

# Set the correct account as default
gcloud config set account selvanvrajan@gmail.com

# Verify
gcloud auth list
```

### Option 2: Re-authenticate with Correct Account

```bash
# Login with the correct account
gcloud auth login selvanvrajan@gmail.com

# Set as default
gcloud config set account selvanvrajan@gmail.com

# For application default credentials (used by Python SDK)
gcloud auth application-default login
```

### Option 3: Use Application Default Credentials

```bash
# Login with application default credentials using correct account
gcloud auth application-default login --account=selvanvrajan@gmail.com
```

## Verify Authentication

After switching accounts:

```bash
# Check current account
gcloud auth list

# Test GCS access
gsutil ls gs://radilens/
```

## Then Run Submit Script Again

```bash
cd src
python3 submit_gemini_batch_native.py
```

## Alternative: Use Service Account

If you have a service account key file:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
```

This will override the default credentials.
