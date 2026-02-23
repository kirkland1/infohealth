# LLM Extraction Prompt Improvements

## Changes Made

### Enhanced System Prompt

1. **More Explicit Instructions**:
   - Added emphasis: "Be thorough and extract ALL mentions of pulmonary nodules"
   - Clarified that extraction should happen even for small nodules (<6mm)
   - Made it clear that classification happens later

2. **Better Nodule Detection**:
   - Expanded what counts as a nodule: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
   - Added exclusions: lymph nodes, mediastinal masses, pleural masses (unless clearly pulmonary)

3. **Improved Size Extraction**:
   - Handle multiple formats: "10 mm", "10mm", "0.3 cm", "3mm", "sub-5 mm", "<5 mm"
   - Conversion rules: cm to mm, ranges, inequalities
   - Extract largest size if multiple sizes mentioned

4. **Better Stability Detection**:
   - More explicit about what counts as stability
   - Distinguish between "stable" (short-term) and "stable for 2+ years"

5. **Enhanced Malignancy Detection**:
   - Check clinical history section
   - Expanded keywords: "malignancy", "cancer", "neoplasm", "metastasis", "oncology", "chemotherapy", "radiation"

6. **Added Examples**:
   - Concrete examples of what to extract
   - Shows how to handle various size formats

### Enhanced User Prompts

- Added reminder to check both FINDINGS and IMPRESSION sections
- Emphasized thoroughness
- Added size conversion reminders

## Expected Impact

These improvements should:
1. **Increase nodule detection rate** from 11.6% to 30-50%+ in ChatGPT-only cases
2. **Better handle size variations** (cm, mm, ranges, inequalities)
3. **Catch more edge cases** (nodular densities, masses, etc.)
4. **Improve malignancy context detection**

## Next Steps

1. **Test on sample cases**: Re-extract features for `chatgpt_only_positives_review.json` cases
2. **Measure improvement**: Compare detection rates before/after
3. **Iterate if needed**: If still missing cases, add more examples or refine further

## Testing

To test the improved extraction:

```bash
cd src
python3 -c "
from llm_extractor import LLMExtractor
import json

extractor = LLMExtractor()
test_cases = json.load(open('../chatgpt_only_positives_review.json'))[:10]

for case in test_cases:
    features = extractor.extract_features(case['text'])
    print(f\"ID: {case['id']}\")
    print(f\"  Nodule present: {features.get('nodule_present')}\")
    print(f\"  Max size: {features.get('max_size_mm')} mm\")
    print(f\"  Size >=6mm: {features.get('size_6mm_or_larger')}\")
    print()
"
```
