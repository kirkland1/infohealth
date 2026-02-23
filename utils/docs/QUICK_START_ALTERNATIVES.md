# Quick Start: Alternative LLM Providers

## You're hitting OpenAI rate limits? Switch providers in 3 steps!

### Option 1: Google Gemini (FREE TIER AVAILABLE) ⭐ RECOMMENDED

```bash
# 1. Install
pip install google-generativeai

# 2. Get free API key: https://makersuite.google.com/app/apikey
export GOOGLE_API_KEY=your_key_here

# 3. Run with Google Gemini
cd src
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider google \
  --llm-model gemini-1.5-flash \
  --batch-reports 10 \
  --max-workers 10
```

**Free tier:** 1,500 API calls/day (with batch_size=10, that's ~15,000 reports/day!)

---

### Option 2: Groq (FASTEST, BEST RATE LIMITS)

```bash
# 1. Install
pip install groq

# 2. Get free API key: https://console.groq.com/keys
export GROQ_API_KEY=your_key_here

# 3. Run with Groq
cd src
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider groq \
  --llm-model llama-3.1-8b-instant \
  --batch-reports 10 \
  --max-workers 20
```

**Rate limits:** 30 requests/second, unlimited daily! Perfect for large batches.

---

### Option 3: Anthropic Claude (HIGH QUALITY)

```bash
# 1. Install
pip install anthropic

# 2. Get API key: https://console.anthropic.com/
export ANTHROPIC_API_KEY=your_key_here

# 3. Run with Claude
cd src
python main.py \
  --data ../data/reports.jsonl \
  --output ../predictions.jsonl \
  --llm-provider anthropic \
  --llm-model claude-3-haiku-20240307 \
  --batch-reports 10 \
  --max-workers 10
```

---

## That's it! 

The checkpoint system works with all providers - you can even switch providers mid-extraction if needed.

**Your existing checkpoint will be used automatically** - no need to start over!

---

## Which Should You Choose?

- **Need free tier?** → Google Gemini
- **Need speed + unlimited?** → Groq  
- **Need highest quality?** → Anthropic Claude
- **Can wait for OpenAI reset?** → Stick with OpenAI

All providers support the same batching and features!
