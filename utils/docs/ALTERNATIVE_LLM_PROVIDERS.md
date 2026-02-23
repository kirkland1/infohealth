# Alternative LLM Providers Guide

## Problem: OpenAI Rate Limits

If you're hitting OpenAI rate limits, here are excellent alternatives with better rate limits:

## Recommended Alternatives

### 1. **Google Gemini** ⭐ RECOMMENDED (Free Tier Available!)

**Why it's great:**
- **Free tier**: 15 requests/minute, 1,500 requests/day (free!)
- **Paid tier**: Much higher limits
- **Fast**: Good response times
- **Good JSON support**: Native JSON mode

**Setup:**
```bash
# Install
pip install google-generativeai

# Get API key (free): https://makersuite.google.com/app/apikey
export GOOGLE_API_KEY=your_key_here

# Use it
python main.py --data ../data/reports.jsonl --llm-provider google --llm-model gemini-1.5-flash --batch-reports 10
```

**Models:**
- `gemini-1.5-flash` (recommended - fast, free tier)
- `gemini-1.5-pro` (more capable, paid)

**Rate Limits:**
- Free: 15 req/min, 1,500/day
- Paid: Much higher (check Google Cloud pricing)

---

### 2. **Groq** ⚡ FASTEST (Excellent Rate Limits)

**Why it's great:**
- **Very fast**: Ultra-low latency
- **High rate limits**: 30 requests/second, unlimited daily
- **Open models**: Uses Llama, Mixtral, etc.
- **Cost-effective**: Very cheap

**Setup:**
```bash
# Install
pip install groq

# Get API key (free): https://console.groq.com/keys
export GROQ_API_KEY=your_key_here

# Use it
python main.py --data ../data/reports.jsonl --llm-provider groq --llm-model llama-3.1-8b-instant --batch-reports 10
```

**Models:**
- `llama-3.1-8b-instant` (recommended - fast, good quality)
- `llama-3.1-70b-versatile` (more capable)
- `mixtral-8x7b-32768` (long context)

**Rate Limits:**
- 30 requests/second
- Unlimited daily requests
- Perfect for large batches!

---

### 3. **Anthropic Claude** 🧠 HIGH QUALITY

**Why it's great:**
- **High quality**: Excellent at structured extraction
- **Good rate limits**: Higher than OpenAI free tier
- **Reliable**: Very consistent JSON output

**Setup:**
```bash
# Install
pip install anthropic

# Get API key: https://console.anthropic.com/
export ANTHROPIC_API_KEY=your_key_here

# Use it
python main.py --data ../data/reports.jsonl --llm-provider anthropic --llm-model claude-3-haiku-20240307 --batch-reports 10
```

**Models:**
- `claude-3-haiku-20240307` (recommended - fast, cheap)
- `claude-3-sonnet-20240229` (more capable)
- `claude-3-opus-20240229` (most capable)

**Rate Limits:**
- Varies by tier (check Anthropic dashboard)
- Generally higher than OpenAI free tier

---

## Quick Comparison

| Provider | Free Tier | Speed | Rate Limits | Cost | Best For |
|----------|-----------|-------|-------------|------|----------|
| **Google Gemini** | ✅ Yes | Fast | 15/min, 1.5k/day | Free/Paid | Free tier users |
| **Groq** | ✅ Yes | ⚡ Fastest | 30/sec, unlimited/day | Very cheap | Large batches |
| **Anthropic Claude** | ❌ No | Medium | Varies | Moderate | High quality |
| **OpenAI** | ⚠️ Limited | Fast | 10k/day (free) | Moderate | General use |

---

## Usage Examples

### Google Gemini (Recommended for Free Tier)
```bash
export GOOGLE_API_KEY=your_key
python main.py \
  --data ../data/reports.jsonl \
  --llm-provider google \
  --llm-model gemini-1.5-flash \
  --batch-reports 10 \
  --max-workers 10
```

### Groq (Recommended for Speed)
```bash
export GROQ_API_KEY=your_key
python main.py \
  --data ../data/reports.jsonl \
  --llm-provider groq \
  --llm-model llama-3.1-8b-instant \
  --batch-reports 10 \
  --max-workers 20
```

### Anthropic Claude
```bash
export ANTHROPIC_API_KEY=your_key
python main.py \
  --data ../data/reports.jsonl \
  --llm-provider anthropic \
  --llm-model claude-3-haiku-20240307 \
  --batch-reports 10 \
  --max-workers 10
```

---

## Migration from OpenAI

The code automatically handles different providers. Just:
1. Install the provider's package: `pip install google-generativeai` (or groq, anthropic)
2. Set the API key: `export GOOGLE_API_KEY=...`
3. Change the provider flag: `--llm-provider google`

**Checkpoint files are compatible** - you can switch providers mid-extraction if needed!

---

## Cost Estimates (for 48,500 reports with batch_size=10)

- **Google Gemini (Free)**: Free for first 1,500 API calls (~15,000 reports), then paid
- **Groq**: ~$5-10 (very cheap)
- **Anthropic Claude**: ~$20-50 (varies by model)
- **OpenAI**: ~$7-15 (varies by model)

---

## Recommendation

**For your situation (hitting rate limits):**

1. **Try Google Gemini first** - Free tier might be enough, or upgrade for higher limits
2. **Use Groq if you need unlimited** - Best rate limits, very fast
3. **Stick with OpenAI** - If you can wait for daily limit reset

All providers support the same batching and checkpoint features!
