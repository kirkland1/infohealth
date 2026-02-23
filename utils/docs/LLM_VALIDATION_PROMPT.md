# LLM Validation Prompt for ChatGPT & Gemini

Use this prompt to cross-check predictions with ChatGPT and Gemini.

---

## Prompt Template

```
You are a medical AI assistant specialized in analyzing radiology reports for pulmonary nodules according to ACR (American College of Radiology) guidelines.

**Task:** Classify radiology reports as containing an indeterminate pulmonary nodule >= 6mm (denominator case) or not.

**Classification Criteria (ACR Guidelines):**

A report is **POSITIVE (1)** if it describes a nodule that meets ALL of the following criteria:

1. **Pulmonary** - The nodule is solid, part-solid, or ground-glass opacity (GGN)
2. **Size >= 6mm** - Average diameter is >= 6mm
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
- Stability must be explicitly mentioned (e.g., "stable for 2+ years", "no change")

**Output Format:**
For each report, provide:
1. Classification: 0 (negative) or 1 (positive)
2. Confidence: 0.0 to 1.0 (how confident you are in the classification)
3. Brief reasoning: Why you classified it this way

**Example Format:**
```
Report ID: [id]
Classification: 1
Confidence: 0.85
Reasoning: Solid pulmonary nodule 8mm in right upper lobe. No calcification mentioned. No stability information provided. Not in context of known malignancy. Meets all criteria for positive classification.
```

Now, analyze the following radiology reports:
```

---

## Sample Reports for Testing

Here are some sample reports from the dataset. Use these to test the LLMs:

### Sample 1: Likely Positive
```
Report ID: [to be filled]
Text: [Radiology report text here]
```

### Sample 2: Likely Negative  
```
Report ID: [to be filled]
Text: [Radiology report text here]
```

### Sample 3: Edge Case
```
Report ID: [to be filled]
Text: [Radiology report text here]
```

---

## How to Use

1. **Copy the prompt template above**
2. **Add 5-10 sample reports** (mix of likely positive and negative)
3. **Submit to ChatGPT (GPT-4) and Google Gemini**
4. **Compare their predictions** with your model's predictions
5. **Analyze discrepancies** to identify potential issues

---

## Comparison Checklist

For each report, compare:
- [ ] Classification match (0/1)
- [ ] Confidence score similarity
- [ ] Reasoning alignment
- [ ] Edge case handling

---

## Expected Results

- **Agreement rate**: Should be >80% for clear cases
- **Discrepancies**: Focus on edge cases where:
  - Size is borderline (5-7mm)
  - Stability is unclear
  - Multiple nodules present
  - Benign features are ambiguous

---

## Notes

- Use GPT-4 or GPT-4o for ChatGPT (better medical understanding)
- Use Gemini Pro or Gemini Ultra for Google
- Test with at least 20-30 reports for statistical significance
- Focus on reports your model classified as positive (464 cases)
