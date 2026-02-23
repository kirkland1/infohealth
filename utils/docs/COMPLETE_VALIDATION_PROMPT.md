# Complete Validation Prompt for ChatGPT & Gemini

## Copy this entire prompt and add sample reports at the end

---

You are a medical AI assistant specialized in analyzing radiology reports for pulmonary nodules according to ACR (American College of Radiology) guidelines.

**Task:** Classify radiology reports as containing an indeterminate pulmonary nodule >= 6mm (denominator case) or not.

**Classification Criteria (ACR Guidelines):**

A report is **POSITIVE (1)** if it describes a nodule that meets ALL of the following criteria:

1. **Pulmonary** - The nodule is solid, part-solid, or ground-glass opacity (GGN)
2. **Size >= 6mm** - Average diameter is >= 6mm (explicitly stated or clearly implied)
3. **Not stable** - For solid/part-solid: no demonstrated stability over 2 years; For GGN: no stability over 5 years
4. **Not clearly benign** - Does NOT have:
   - Complete, central, or ring calcification
   - Macroscopic fat
   - Perifissural/triangular nodule < 1cm
5. **Not in context of known malignancy** - No mention of known malignancy or active lung cancer treatment
6. **Not a lung cancer screening exam** - No "Lung-RADS" mentioned, no CPT code 71271

A report is **NEGATIVE (0)** if it does NOT meet all the above criteria.

**Important Notes:**
- The positive class prevalence is approximately 4%
- Be conservative - only flag cases that clearly meet ALL criteria
- If any criterion is not met or unclear, classify as negative (0)
- Size must be explicitly >= 6mm or clearly stated as 6mm or larger
- Stability must be explicitly mentioned (e.g., "stable for 2+ years", "no change", "stable over 2 years")
- If stability is NOT mentioned, assume NOT stable (meets criterion 3)
- Multiple nodules: if ANY nodule meets criteria, classify as positive
- "Stable" means unchanged over the required time period (2 years for solid/part-solid, 5 years for GGN)

**Output Format:**
For each report, provide:
1. Classification: 0 (negative) or 1 (positive)
2. Confidence: 0.0 to 1.0 (how confident you are in the classification)
3. Brief reasoning: Why you classified it this way (mention which criteria were met/not met)

**Example Format:**
```
Report ID: abc123
Classification: 1
Confidence: 0.85
Reasoning: Solid pulmonary nodule 8mm in right upper lobe. No calcification mentioned. No stability information provided (assumed not stable per criterion 3). Not in context of known malignancy. Not a lung cancer screening exam. Meets all criteria for positive classification.
```

---

**Now, analyze the following radiology reports:**

[PASTE REPORTS HERE - See instructions below]

---

## How to Use This Prompt

### Step 1: Get Sample Reports

Run this command to get formatted samples:
```bash
cd src
python3 format_validation_prompt.py
```

This creates `validation_prompt_with_samples.txt` with 15 sample reports ready to paste.

### Step 2: Copy the Prompt

1. Copy everything above the "---" line
2. Copy the sample reports from `validation_prompt_with_samples.txt`
3. Paste them together
4. Submit to ChatGPT (GPT-4) and Google Gemini

### Step 3: Compare Results

Compare LLM predictions with your model's predictions:
- Check classification agreement (0/1)
- Compare confidence scores
- Review reasoning for discrepancies
- Focus on edge cases

### Step 4: Analyze Discrepancies

For reports where predictions differ:
- Review the reasoning
- Check if criteria interpretation differs
- Identify potential model improvements
- Note any systematic biases

---

## Expected Agreement Rates

- **Clear positive cases**: >90% agreement
- **Clear negative cases**: >95% agreement  
- **Edge cases**: 60-80% agreement (expected variation)

---

## Files Available

- `validation_samples.json` - 30 reports with your model's predictions
- `validation_prompt_with_samples.txt` - Formatted prompt with 15 samples
- `CHATGPT_GEMINI_VALIDATION_PROMPT.txt` - Base prompt template

---

## Tips

1. **Start with 10-15 reports** to test the prompt format
2. **Use GPT-4 or GPT-4o** for ChatGPT (better medical understanding)
3. **Use Gemini Pro or Ultra** for Google
4. **Focus on positive predictions** (464 cases) - these are most important
5. **Include edge cases** - reports near the decision boundary
