# Testing Guide for Improved LLM Extraction

## Quick Test

Test the improved extraction on sample cases:

```bash
cd src
python3 test_improved_extraction.py 10
```

This will:
- Test on 10 sample cases from `chatgpt_only_positives_review.json`
- Extract features using the improved prompt
- Compare with previous extraction results
- Show improvements detected
- Save results to `extraction_test_results.json`

## What to Look For

### Success Indicators

1. **Nodule Detection**: Cases where `nodule_present` is now `true` (was `null` before)
2. **Size Extraction**: Cases where `max_size_mm` is now extracted (was `null` before)
3. **Size >=6mm Detection**: Cases where `size_6mm_or_larger` is now `true` (was `null` before)

### Expected Improvements

Based on our analysis:
- **Before**: Only 11.6% of ChatGPT-only cases had nodules detected
- **Target**: 30-50%+ nodule detection rate
- **Key cases to watch**:
  - "There is a 10 mm nodule" - Should now be detected
  - "0.3 cm nodule" - Should extract size correctly (3.0 mm)
  - "Stable 7 mm pulmonary nodule" - Should extract all features

## Test Cases

### Case 1: Obvious Nodule (Should Improve)
- **Text**: "There is a 10 mm nodule within the right lower lobe"
- **Expected**: `nodule_present=true`, `max_size_mm=10.0`, `size_6mm_or_larger=true`

### Case 2: Size in cm (Should Improve)
- **Text**: "0.3 cm nodule"
- **Expected**: `nodule_present=true`, `max_size_mm=3.0`, `size_6mm_or_larger=false`

### Case 3: Stable Nodule (Should Extract)
- **Text**: "Stable 7 mm pulmonary nodule"
- **Expected**: `nodule_present=true`, `max_size_mm=7.0`, `size_6mm_or_larger=true`, `stability_mentioned=true`

## Running Full Test

To test on more cases:

```bash
# Test on 50 cases
python3 test_improved_extraction.py 50

# Test on all 100 cases
python3 test_improved_extraction.py 100
```

## Interpreting Results

### Good Results
- Improvement rate > 30%: Promising, extraction is working better
- Nodule detection > 50%: Excellent, catching most cases
- Size extraction > 40%: Good, handling various formats

### Needs More Work
- Improvement rate < 20%: May need further prompt refinement
- Still missing obvious cases: Check specific examples to refine further

## Next Steps After Testing

1. **If improvements are good** (>30% improvement rate):
   - Re-extract features for validation set
   - Re-train model
   - Evaluate on full dataset

2. **If improvements are modest** (10-30%):
   - Review specific cases that still fail
   - Add more examples to prompt
   - Consider chain-of-thought prompting

3. **If improvements are minimal** (<10%):
   - Review failed cases in detail
   - Check if API is actually using the new prompt
   - Consider alternative approaches

## Cost Estimate

- Each test case = 1 API call
- 10 cases ≈ $0.01-0.02 (using gpt-4o-mini)
- 100 cases ≈ $0.10-0.20

## Troubleshooting

### API Key Error
```bash
export OPENAI_API_KEY="your-key-here"
```

### Import Error
```bash
cd src
python3 -c "from llm_extractor import LLMExtractor; print('OK')"
```

### Rate Limit Error
- Wait a few minutes and retry
- Reduce number of test cases
- Use a different API key
