# Fix Application Default Credentials

## Problem

`gcloud auth list` shows `selvanvrajan@gmail.com` is active, but Python SDK is using `selvan.rajan@toptal.com`.

This is because **application default credentials** are different from gcloud default account.

## Solution: Re-authenticate Application Default Credentials

Run this command to set application default credentials to the correct account:

```bash
gcloud auth application-default login --account=selvanvrajan@gmail.com
```

This will:
1. Open a browser window
2. Ask you to sign in with `selvanvrajan@gmail.com`
3. Grant permissions
4. Save credentials for Python SDK to use

## Verify

After running the command above, test GCS access:

```bash
gsutil ls gs://radilens/
```

If this works, the Python script should work too.

## Then Run Submit Script

```bash
cd src
python3 submit_gemini_batch_native.py
```

## Alternative: Use Service Account

If you have a service account key file with proper permissions:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
```

This will override application default credentials.

## Why This Happens

- `gcloud auth list` shows your **gcloud CLI** default account
- `gcloud auth application-default login` sets credentials for **Python SDKs**
- They can be different accounts!

The Python `google-cloud-storage` library uses application default credentials, not the gcloud default account.
