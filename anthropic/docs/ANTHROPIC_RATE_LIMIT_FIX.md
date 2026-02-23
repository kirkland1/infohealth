# Anthropic Token Rate Limit Fix

## Problem

Anthropic has a **token-based rate limit**: 30,000 input tokens per minute (not just requests).

When batching 10 reports with 10 parallel workers, you're sending too many tokens too fast.

## Solutions

### Option 1: Reduce Batch Size (RECOMMENDED)

Process fewer reports per API call:

```bash
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider anthropic \
  --llm-model claude-sonnet-4-20250514 \
  --batch-reports 3 \
  --max-workers 5
```

**Why this works:**
- Smaller batches = fewer tokens per call
- Fewer workers = lower token rate
- Still processes efficiently, just slower

### Option 2: Use Sequential Processing

Process one batch at a time:

```bash
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider anthropic \
  --llm-model claude-sonnet-4-20250514 \
  --batch-reports 5 \
  --no-parallel
```

### Option 3: Use Faster/Cheaper Model

Switch to Claude Haiku (faster, cheaper, may have different limits):

```bash
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider anthropic \
  --llm-model claude-3-haiku-20240307 \
  --batch-reports 5 \
  --max-workers 5
```

## Updated Code

The code now includes:
1. **Token-aware rate limiting** - Tracks token usage and throttles automatically
2. **Better error handling** - Detects token rate limits and waits appropriately
3. **Automatic worker reduction** - Reduces workers if token limit is low

## Recommended Settings for Anthropic

```bash
--batch-reports 3      # 3 reports per API call
--max-workers 5        # 5 parallel workers
```

This should keep you under 30,000 tokens/minute while still processing efficiently.

## Checkpoint

Your checkpoint is saved - you can resume from where you left off (you processed ~200 reports before hitting the limit).
