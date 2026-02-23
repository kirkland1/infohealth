# How to Get ChatGPT's Predictions File

## Step 1: Ask ChatGPT to Export Predictions

Send this prompt to ChatGPT:

```
Please export your predictions in the exact format required:

File: predictions.jsonl
Format: One JSON object per line
Each line: {"id": "<study_sha>", "prediction": 0 or 1, "confidence": 0.0-1.0}

Please provide all 48,531 predictions in this format.
```

## Step 2: Save ChatGPT's Predictions

Save ChatGPT's output as: `chatgpt_predictions.jsonl`

## Step 3: Compare Predictions

Once you have ChatGPT's predictions file, run:

```bash
cd src
python3 analyze_discrepancies.py ../chatgpt_predictions.jsonl
```

This will:
- Find cases where ChatGPT says positive but we say negative
- Find cases where we say positive but ChatGPT says negative
- Create a review file with discrepancy cases
- Help identify which model is more accurate

## Step 4: Manual Review

Focus on reviewing:
1. **ChatGPT-only positives** (3,223 cases) - Are they valid?
2. **Our-only positives** (464 cases) - Are they valid?
3. **Both positive** - Agreement cases

## Expected Insights

- If ChatGPT's positives are mostly valid → Our model is too conservative
- If ChatGPT's positives are mostly invalid → ChatGPT is overcounting
- Target: Find the right balance around 2-4% prevalence
