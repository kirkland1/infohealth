# Anthropic Implementation

This folder contains the Anthropic Claude-based implementation.

## Structure

```
anthropic/
├── src/
│   └── llm_extractor_multi.py         # Multi-provider extractor (includes Anthropic)
├── output/
│   └── (predictions would be saved here)
├── docs/
│   ├── ANTHROPIC_MODELS.md            # Model information
│   └── ANTHROPIC_RATE_LIMIT_FIX.md    # Rate limit troubleshooting
└── test_anthropic.py                  # Test script
```

## Usage

```bash
# Set API key
export ANTHROPIC_API_KEY=your_api_key

# Test connection
python3 test_anthropic.py

# Use with main pipeline (from openai folder)
cd ../openai
python3 src/main.py \
    --llm-provider anthropic \
    --llm-model claude-haiku-4-5-20251001
```

## Models Supported

- `claude-haiku-4-5-20251001` (recommended, 50k tokens/min)
- `claude-sonnet-4-20250514` (30k tokens/min)
- `claude-3-5-sonnet-20241022`

## Features

- Batch API support (optional)
- Token rate limiting
- Parallel processing
- Checkpoint/resume capability

## Rate Limits

- Claude Haiku: 50,000 input tokens/minute
- Claude Sonnet: 30,000 input tokens/minute

See `docs/ANTHROPIC_RATE_LIMIT_FIX.md` for troubleshooting.
