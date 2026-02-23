# Prompts Used for Gemini Classification

This document shows the exact prompts sent to Google's Gemini API for classifying radiology reports.

## System Prompt (Used for All Requests)

```
You are a medical AI assistant specialized in analyzing radiology reports for pulmonary nodules according to ACR (American College of Radiology) guidelines.

**Task:** Classify radiology reports as containing an indeterminate pulmonary nodule >= 6mm (denominator case) or not.

**Classification Criteria (ACR Guidelines):**

A report is **POSITIVE (1)** if it describes a nodule that meets ALL of the following criteria:

1. **Pulmonary** - The nodule is solid, part-solid, or ground-glass opacity (GGN) in the lung parenchyma
2. **Size >= 6mm** - Average or maximum diameter is >= 6mm (explicitly stated or clearly implied)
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
- Be thorough but conservative - only flag cases that clearly meet ALL criteria
- If any criterion is not met or unclear, classify as negative (0)
- Size must be explicitly >= 6mm or clearly stated as 6mm or larger
- Stability must be explicitly mentioned (e.g., "stable for 2+ years", "no change", "stable over 2 years")
- If stability is not mentioned, assume NOT stable (meets criterion 3)
- Multiple nodules: if ANY nodule meets criteria, classify as positive
- Check both FINDINGS and IMPRESSION sections

**Output Format:**
For each report, provide:
Report ID: [id]
Classification: [0 or 1]
Confidence: [0.0-1.0]
Reasoning: [Brief explanation of which criteria were met/not met]
```

---

## Single Request Prompt (Files API - Attempted First)

**User Prompt:**
```
Analyze all radiology reports in the uploaded file and classify each one according to ACR guidelines.

For each report, provide a JSON object with:
- "id": the report ID (exact match from the file)
- "prediction": 0 or 1 (1 = contains indeterminate pulmonary nodule >= 6mm)
- "confidence": 0.0 to 1.0 (confidence score)
- "reasoning": brief explanation of which criteria were met/not met

Return a JSON array with one object per report, in the same order as they appear in the file.

Important: Process ALL reports in the file. The file contains approximately 48,000 reports in JSONL format (one JSON object per line with "id" and "text" fields).
```

**API Call:**
- **Model:** `gemini-3.1-pro-preview`
- **Contents:** 
  - Uploaded file reference (via Files API)
  - User prompt (above)
- **Config:**
  - `temperature`: 0.0
  - `response_mime_type`: "application/json"
  - `system_instruction`: System prompt (above)

**Note:** This approach fails because the file exceeds the token limit (~1M tokens), so it falls back to batch processing.

---

## Batch Processing Prompt (Used When Single Request Fails)

**User Prompt Template:**
```
Analyze the following {batch_size} radiology reports and classify each one according to ACR guidelines.

For each report, provide a JSON object with:
- "id": the report ID (exact match)
- "prediction": 0 or 1 (1 = contains indeterminate pulmonary nodule >= 6mm)
- "confidence": 0.0 to 1.0
- "reasoning": brief explanation

Return a JSON array with {batch_size} objects, one per report in the same order.

Reports:
{batch_text}
```

Where `{batch_text}` is formatted as:
```
Report ID: {report_id_1}
Report Text: {report_text_1}

Report ID: {report_id_2}
Report Text: {report_text_2}

... (repeated for each report in the batch)
```

**Example for a batch of 2 reports:**
```
Analyze the following 2 radiology reports and classify each one according to ACR guidelines.

For each report, provide a JSON object with:
- "id": the report ID (exact match)
- "prediction": 0 or 1 (1 = contains indeterminate pulmonary nodule >= 6mm)
- "confidence": 0.0 to 1.0
- "reasoning": brief explanation

Return a JSON array with 2 objects, one per report in the same order.

Reports:
Report ID: 99c61ddad1971e4448fd72777585f61d1ba349c2
Report Text: PATIENT NAME: \NAME[[REDACTED]]: CT ANGIOGRAPHY CHEST W CONTRAST (PE STUD ORDERING PHYSICIAN: \PHYSICIAN[[REDACTED]]

Report ID: 92139db356c9b3a32aa25761971e3a2338e73d37
Report Text: PATIENT NAME: \NAME[[REDACTED]]: XR CHEST (PORTABLE) HISTORY: Chest Pain COMPARISON: No prior exams available for comparison TECHNIQUE: Single view chest FINDINGS: Heart size is normal for technique. Lungs are clear. No large pleural effusion or apical pneumothorax...
```

**API Call:**
- **Model:** `gemini-3.1-pro-preview`
- **Contents:** User prompt with inline report text (not file reference)
- **Config:**
  - `temperature`: 0.0
  - `response_mime_type`: "application/json"
  - `system_instruction`: System prompt (above)

**Batch Size:** Default is 50 reports per batch (to stay within token limits)

---

## Expected Response Format

The LLM should return a JSON array like:

```json
[
  {
    "id": "99c61ddad1971e4448fd72777585f61d1ba349c2",
    "prediction": 0,
    "confidence": 0.95,
    "reasoning": "No pulmonary nodules mentioned in the report."
  },
  {
    "id": "92139db356c9b3a32aa25761971e3a2338e73d37",
    "prediction": 0,
    "confidence": 0.98,
    "reasoning": "Lungs are clear, no nodules detected."
  }
]
```

---

## Configuration Details

- **Temperature:** 0.0 (deterministic, no randomness)
- **Response Format:** JSON (enforced via `response_mime_type`)
- **System Instruction:** Always included with classification criteria
- **File Upload:** Uses `text/plain` MIME type (JSONL files are text files)

---

## Notes

1. **Single Request Approach:** Attempted first but fails due to token limits (~1M tokens max, file is ~75MB with 48K reports)

2. **Batch Processing:** Falls back to processing 50 reports at a time, sending report text inline (not via Files API reference)

3. **Checkpointing:** Progress is saved every 10 batches to allow resuming if interrupted

4. **Error Handling:** If JSON parsing fails, falls back to regex-based parsing of the response text
