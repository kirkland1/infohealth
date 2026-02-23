# Anthropic Claude Model Names

## Problem: Model Not Found (404 Error)

If you see:
```
Error code: 404 - model: claude-3-haiku-20240307 not found
```

The model name is incorrect or deprecated.

## Valid Anthropic Models (2025)

### Recommended Models:

1. **claude-sonnet-4-20250514** ⭐ RECOMMENDED
   - Latest Sonnet model
   - Best balance of quality and speed
   - Used in your curl example

2. **claude-3-5-sonnet-20241022**
   - Previous generation Sonnet
   - Still available

3. **claude-3-opus-20240229**
   - Most capable model
   - Slower and more expensive

### Deprecated/Unavailable Models:

- ❌ `claude-3-haiku-20240307` - Not found (404)
- ❌ `claude-3-sonnet-20240229` - May be deprecated

## Usage

```bash
# Use the recommended model (from your curl example)
python main.py \
  --llm-provider anthropic \
  --llm-model claude-sonnet-4-20250514 \
  --batch-reports 3 \
  --max-workers 5
```

## Check Available Models

You can check available models in the Anthropic console:
https://console.anthropic.com/

Or check the API documentation:
https://docs.anthropic.com/claude/docs/models-overview
