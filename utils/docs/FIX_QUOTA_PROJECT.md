# Fix Quota Project Warning

## The Warning

You're seeing:
```
Your application has authenticated using end user credentials from Google Cloud SDK without a quota project.
```

This is just a **warning**, not an error, but it can cause quota issues.

## Quick Fix

Set the quota project for application default credentials:

```bash
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Replace `YOUR_PROJECT_ID` with your actual Google Cloud project ID.

## Or Set Environment Variable

```bash
export GOOGLE_CLOUD_PROJECT="your-project-id"
```

Then run the script again - it will automatically use this project.

## Verify It Worked

After setting, run:

```bash
gcloud auth application-default print-access-token
```

You shouldn't see quota warnings anymore.

## Why This Matters

- **Without quota project**: Requests may fail with "quota exceeded" even if you have quota
- **With quota project**: Requests are properly attributed to your project and quota

## For Batch API

The Batch API needs proper quota attribution, so setting this is recommended.
