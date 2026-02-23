# Guide: Analyzing Gemini Predictions (4% Positive Rate)

This guide explains how to analyze and validate the predictions, especially focusing on the expected 4% positive prevalence.

## Quick Start

```bash
# Basic analysis (prevalence, confidence distributions)
python3 analyze_gemini_predictions.py

# With report text for sampling positive cases
python3 analyze_gemini_predictions.py --reports data/reports.jsonl

# Extract more samples for review
python3 analyze_gemini_predictions.py --reports data/reports.jsonl --samples 50
```

## Analysis Components

### 1. Prevalence Analysis

**Expected:** ~4% positive rate (approximately 1,941 out of 48,531 reports)

**What to Check:**
- Does predicted prevalence match expected 4%?
- If significantly different (>2% difference), investigate why:
  - Too conservative? (lower than 4%)
  - Too aggressive? (higher than 4%)

**Example Output:**
```
📊 Prevalence Analysis
Total Reports:           48,531
Positive Predictions:    1,941 (4.00%)
Negative Predictions:    46,590 (96.00%)

Expected Positive Rate:   4.00%
Difference from Expected: +0.00%
```

### 2. Confidence Score Analysis

**What to Check:**
- **Positive predictions**: Should have high confidence (ideally >0.8)
- **Negative predictions**: Can have lower confidence (many are clear negatives)
- **Distribution**: High-confidence positives are more likely to be true positives

**Key Metrics:**
- Mean confidence for positives (should be high, e.g., >0.85)
- Standard deviation (lower = more consistent)
- High-confidence threshold (>=0.9) percentage

### 3. True Positive Validation (Manual Review)

Since we don't have ground truth labels, we need to manually review positive predictions to validate them.

**Process:**

1. **Sample Positive Predictions**
   ```bash
   python3 analyze_gemini_predictions.py --reports data/reports.jsonl --samples 50
   ```
   This creates `positive_samples_for_review.json` with:
   - Report ID
   - Prediction (should be 1)
   - Confidence score
   - Reasoning (if available)
   - Full report text

2. **Review Each Sample**
   For each positive prediction, check if it meets ALL ACR criteria:
   
   ✅ **Pulmonary nodule present?**
   - Look for: "nodule", "pulmonary nodule", "lung nodule", "mass" (if pulmonary)
   - Check FINDINGS and IMPRESSION sections
   
   ✅ **Size >= 6mm?**
   - Look for explicit size: "6 mm", "7mm", "0.6 cm", ">6mm", "at least 6mm"
   - Check if average or maximum diameter is stated
   
   ✅ **Not stable?**
   - For solid/part-solid: NOT stable for 2+ years
   - For GGN: NOT stable for 5+ years
   - If stability not mentioned, assume NOT stable (meets criterion)
   
   ✅ **Not clearly benign?**
   - NO complete/central/ring calcification
   - NO macroscopic fat
   - NO perifissural/triangular nodule < 1cm
   
   ✅ **Not in malignancy context?**
   - NO mention of known malignancy
   - NO active lung cancer treatment
   - Check clinical history section
   
   ✅ **Not screening exam?**
   - NO "Lung-RADS" mentioned
   - NO CPT code 71271

3. **Calculate Validation Metrics**
   - True Positives (TP): Correctly identified positives
   - False Positives (FP): Incorrectly flagged as positive
   - Precision = TP / (TP + FP)
   - Should aim for precision >0.80 (80% of positives are true)

### 4. Pattern Analysis

**What Patterns to Look For:**

- **High-confidence positives**: More likely to be true positives
- **Low-confidence positives**: May need review (could be edge cases)
- **Common false positive patterns**:
  - Small nodules (<6mm) incorrectly flagged
  - Stable nodules not properly identified
  - Benign features missed (calcification, fat)
  - Screening exams not excluded

- **Common false negative patterns** (if comparing to other models):
  - Large nodules missed
  - Size not explicitly stated but implied
  - Stability incorrectly assessed

## Validation Workflow

### Step 1: Check Prevalence

```bash
python3 analyze_gemini_predictions.py
```

**Expected:** ~4% positive rate

**If too low (<2%):**
- Model may be too conservative
- Check if criteria are too strict
- Review prompt for clarity

**If too high (>6%):**
- Model may be too aggressive
- Check if exclusion criteria are being applied
- Review false positives

### Step 2: Sample and Review Positives

```bash
python3 analyze_gemini_predictions.py --reports data/reports.jsonl --samples 50
```

This creates `positive_samples_for_review.json` with 50 samples.

**Review Process:**
1. Open `positive_samples_for_review.json`
2. For each sample, read the report text
3. Check if it meets ALL 6 ACR criteria
4. Mark as:
   - ✅ True Positive (meets all criteria)
   - ❌ False Positive (doesn't meet criteria)

### Step 3: Calculate Validation Metrics

After reviewing samples:

```python
# Example calculation
total_reviewed = 50
true_positives = 42  # After manual review
false_positives = 8

precision = true_positives / (true_positives + false_positives)
# precision = 42 / 50 = 0.84 (84%)

# Estimate total true positives
total_positives = 1941  # From prevalence analysis
estimated_true_positives = total_positives * precision
# estimated_true_positives = 1941 * 0.84 = 1630
```

### Step 4: Analyze Confidence Patterns

**High Confidence (>=0.9):**
- Should have higher precision
- More reliable predictions
- Focus validation efforts here first

**Low Confidence (<0.7):**
- May indicate uncertain cases
- Could be edge cases or ambiguous reports
- May need more careful review

### Step 5: Compare with Expected Distribution

**Expected Distribution:**
- ~4% positive (1,941 reports)
- ~96% negative (46,590 reports)

**Confidence Distribution:**
- Positives: Should cluster around 0.85-0.95
- Negatives: Can be more spread out (0.0-0.5)

## Advanced Analysis

### Compare with Other Models

If you have predictions from other models (e.g., ChatGPT, previous ML model):

```python
# Load both predictions
import json

gemini_preds = {}
with open('predictions.jsonl') as f:
    for line in f:
        p = json.loads(line)
        gemini_preds[p['id']] = p

other_preds = {}  # Load other predictions similarly

# Find agreements and disagreements
gemini_positives = {id for id, p in gemini_preds.items() if p['prediction'] == 1}
other_positives = {id for id, p in other_preds.items() if p['prediction'] == 1}

both_positive = gemini_positives & other_positives
gemini_only = gemini_positives - other_positives
other_only = other_positives - gemini_positives

print(f"Both positive: {len(both_positive)}")
print(f"Gemini only: {len(gemini_only)}")
print(f"Other only: {len(other_only)}")
```

### Stratified Sampling

For more thorough validation, use stratified sampling:

1. **High confidence positives** (>=0.9): Sample 20
2. **Medium confidence positives** (0.7-0.9): Sample 20
3. **Low confidence positives** (<0.7): Sample 10

This ensures you review across the confidence spectrum.

## Reporting Results

After analysis, report:

1. **Prevalence:**
   - Predicted: X% (Y reports)
   - Expected: 4%
   - Difference: ±Z%

2. **Validation (from manual review):**
   - Samples reviewed: N
   - True positives: TP
   - False positives: FP
   - Precision: TP/(TP+FP)

3. **Confidence Analysis:**
   - Mean confidence (positives): X.XX
   - High confidence (>=0.9): Y%
   - Low confidence (<0.7): Z%

4. **Estimated Performance:**
   - Estimated true positives: ~X (based on precision)
   - Estimated false positives: ~Y
   - Estimated recall: (requires ground truth or comparison)

## Tools Available

1. **`analyze_gemini_predictions.py`**: Main analysis script
2. **`src/evaluator.py`**: Metrics computation (if you have ground truth)
3. **`positive_samples_for_review.json`**: Sampled positives for manual review

## Next Steps

1. Run basic analysis to check prevalence
2. Sample 50-100 positive predictions
3. Manually review samples against ACR criteria
4. Calculate precision from manual review
5. Estimate overall performance
6. If precision is low, identify common error patterns
7. Consider prompt refinement if needed
