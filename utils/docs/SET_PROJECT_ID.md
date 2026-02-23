# Set Your Project ID

## Your Current Project

Based on your gcloud config, your project ID is: **`peachesncream`**

## Quick Setup

Run these commands:

```bash
# Set quota project for application default credentials
gcloud auth application-default set-quota-project peachesncream

# Or set as environment variable
export GOOGLE_CLOUD_PROJECT="peachesncream"
```

## Verify It's Set

```bash
# Check current project
gcloud config get-value project

# Should show: peachesncream
```

## Then Run Batch Script

```bash
cd src
python3 submit_gemini_batch_native.py
```

The quota warnings should be gone (or reduced), and the script will use the correct project.

## Alternative: Find Project ID from GCS Bucket

If you want to verify which project your bucket belongs to:

```bash
# Check bucket project
gsutil ls -L -b gs://radilens | grep -i project
```

Or check in Google Cloud Console:
- Go to: https://console.cloud.google.com/storage/browser/radilens
- The project ID is shown in the URL or bucket details

## If Project ID is Different

If `peachesncream` is not the right project, find the correct one:

1. **Google Cloud Console**: https://console.cloud.google.com/
   - Look at the project selector at the top
   
2. **Google AI Studio**: https://aistudio.google.com/app/apikey
   - Check which project your API key is associated with

3. **List projects**:
   ```bash
   gcloud projects list
   ```

Then use that project ID instead.
