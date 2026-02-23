# Rate Limit Guide

## Problem: Daily Rate Limit Reached

If you see this error:
```
Rate limit reached for gpt-4o-mini in organization ... on requests per day (RPD): Limit 10000, Used 10000
```

## Solutions

### 1. **Use Batching (RECOMMENDED - Reduces API Calls by 5-10x)**

The updated code now batches multiple reports per API call. This dramatically reduces the number of API calls needed.

**Before:** 1 API call per report = 48,500 API calls needed  
**After (batch_size=5):** 5 reports per API call = ~9,700 API calls needed  
**After (batch_size=10):** 10 reports per API call = ~4,850 API calls needed

**Usage:**
```bash
# Process 10 reports per API call (10x reduction)
python main.py --data ../data/reports.jsonl --batch-reports 10

# Process 5 reports per API call (5x reduction) - default
python main.py --data ../data/reports.jsonl --batch-reports 5
```

### 2. **Wait for Limit Reset**

Daily limits reset at midnight UTC. You can:
- Check when your limit resets: https://platform.openai.com/account/rate-limits
- Resume extraction tomorrow - the checkpoint file will automatically resume from where you left off

### 3. **Upgrade Your OpenAI Plan**

- Free tier: 10,000 requests/day
- Pay-as-you-go: Higher limits (varies by tier)
- Check your limits: https://platform.openai.com/account/rate-limits

### 4. **Use a Different Model (May Have Different Limits)**

Different models may have different rate limits:
```bash
# Try gpt-4o (may have higher limits)
python main.py --data ../data/reports.jsonl --llm-model gpt-4o --batch-reports 10

# Try gpt-3.5-turbo (cheaper, may have different limits)
python main.py --data ../data/reports.jsonl --llm-model gpt-3.5-turbo --batch-reports 10
```

**Note:** `gpt-5-mini` doesn't exist. Available models include:
- `gpt-4o-mini` (default, cheapest)
- `gpt-4o` (more capable, may have higher limits)
- `gpt-3.5-turbo` (older, cheaper)

### 5. **Resume from Checkpoint**

When your limit resets, simply run the same command again:
```bash
python main.py --data ../data/reports.jsonl --checkpoint features/extraction_checkpoint_train.json
```

The checkpoint file automatically tracks progress and resumes from where you left off.

## Recommended Strategy

1. **Use batching** with `--batch-reports 10` to reduce API calls by 10x
2. **Process in chunks**: Extract features for a subset (e.g., 5,000 reports) per day
3. **Resume next day**: Use checkpoint to continue where you left off

## Example: Processing 48,500 Reports

**Without batching:**
- Need: 48,500 API calls
- At 10,000/day limit: **5 days** needed

**With batching (10 reports/call):**
- Need: ~4,850 API calls  
- At 10,000/day limit: **1 day** (fits in limit!)

**With batching (5 reports/call):**
- Need: ~9,700 API calls
- At 10,000/day limit: **1 day** (fits in limit!)

## Current Progress

You've processed **1,245 reports** out of **38,824** (or 48,531 total).

With batching enabled, you'll need:
- **~3,882 API calls** (with batch_size=10) - fits in your daily limit!
- **~7,765 API calls** (with batch_size=5) - fits in your daily limit!

## Next Steps

1. **Stop current extraction** (Ctrl+C)
2. **Restart with batching:**
   ```bash
   cd src
   python main.py --data ../data/reports.jsonl --output ../predictions.jsonl --batch-reports 10 --max-workers 10
   ```
3. The checkpoint will automatically resume from where you left off
4. With batching, you should be able to finish within your daily limit!
