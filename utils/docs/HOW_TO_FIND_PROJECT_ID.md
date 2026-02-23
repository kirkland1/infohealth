# How to Find Your Google Cloud Project ID

## Method 1: Google Cloud Console (Easiest)

1. Go to: https://console.cloud.google.com/
2. Look at the top of the page - you'll see the **Project ID** in the project selector dropdown
3. Or go to: https://console.cloud.google.com/iam-admin/settings
   - The **Project ID** is shown at the top

## Method 2: Using gcloud CLI

```bash
# List all your projects
gcloud projects list

# Get current project
gcloud config get-value project

# Set a project (if needed)
gcloud config set project YOUR_PROJECT_ID
```

## Method 3: From GCS Bucket

If you know your GCS bucket name (`radilens`), you can check which project it belongs to:

```bash
# Get bucket metadata (shows project)
gsutil ls -L -b gs://radilens | grep -i project
```

Or check in the console:
- Go to: https://console.cloud.google.com/storage/browser
- Click on your bucket (`radilens`)
- The project ID is shown in the URL or bucket details

## Method 4: From API Key

If you created the API key in Google AI Studio:
1. Go to: https://aistudio.google.com/app/apikey
2. Check which project the API key is associated with
3. That's your project ID

## Method 5: Check Current Default

```bash
# See current project
gcloud config get-value project

# If it shows a project, that's your project ID
```

## Quick Check

Run this to see your current project:

```bash
gcloud config get-value project
```

If it shows a project ID, use that. If it's empty or wrong, set it:

```bash
gcloud config set project YOUR_PROJECT_ID
```

## Then Set Quota Project

Once you have the project ID:

```bash
# Set quota project for application default credentials
gcloud auth application-default set-quota-project YOUR_PROJECT_ID

# Or set environment variable
export GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"
```

## Verify

After setting, verify:

```bash
# Check project is set
gcloud config get-value project

# Check quota project is set
gcloud auth application-default print-access-token 2>&1 | grep -i quota || echo "Check quota project with: gcloud auth application-default set-quota-project"
```
