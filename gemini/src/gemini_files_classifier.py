"""Classify radiology reports using Gemini Files API"""
import os
import json
import re
from pathlib import Path
from google import genai
from google.genai import types

class GeminiFilesClassifier:
    """Classify reports using Gemini Files API - upload file once, reference in requests"""
    
    def __init__(self, api_key=None, model="gemini-2.5-flash-lite"):
        """
        Initialize classifier
        
        Args:
            api_key: Gemini API key (or set GEMINI_API_KEY env var)
            model: Gemini model to use
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("API key required. Set GEMINI_API_KEY or GOOGLE_API_KEY environment variable.")
        
        self.client = genai.Client(api_key=self.api_key)
        self.model = model
        self.uploaded_file = None
        
        # Classification prompt based on ACR guidelines
        self.system_prompt = """You are a medical AI assistant specialized in analyzing radiology reports for pulmonary nodules according to ACR (American College of Radiology) guidelines.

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
Reasoning: [Brief explanation of which criteria were met/not met]"""
    
    def upload_dataset(self, file_path):
        """
        Upload the dataset file using Files API
        
        Args:
            file_path: Path to reports.jsonl file
            
        Returns:
            Uploaded file reference
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        print(f"📤 Uploading dataset file: {file_path.name}")
        print(f"   Size: {file_path.stat().st_size / (1024*1024):.2f} MB")
        
        # Use text/plain as default - Gemini doesn't support application/jsonl
        # JSONL files are essentially text files with one JSON object per line
        try:
            uploaded_file = self.client.files.upload(
                file=str(file_path),
                config=types.UploadFileConfig(
                    display_name="radiology_reports_dataset",
                    mime_type="text/plain"  # JSONL files are text files
                )
            )
            
            self.uploaded_file = uploaded_file
            print(f"✅ File uploaded successfully!")
            print(f"   File name: {uploaded_file.name}")
            print(f"   File URI: {uploaded_file.uri if hasattr(uploaded_file, 'uri') else 'N/A'}")
            print(f"   MIME type: text/plain (JSONL format)")
            print(f"   Note: File will be available for 48 hours")
            
            return uploaded_file
            
        except Exception as e:
            print(f"   ❌ Upload failed: {e}")
            raise
    
    def classify_all_reports(self, output_file="predictions.jsonl", use_batch_processing=True, checkpoint_file=None):
        """
        Classify all reports by referencing the uploaded file using Files API
        
        This method uses the Files API approach: upload file once, then reference it
        in generate_content requests. This is more efficient for large files (75MB+).
        
        Args:
            output_file: Path to save predictions
            use_batch_processing: If True, process in chunks (recommended for 48K reports)
            
        Returns:
            List of predictions
        """
        if not self.uploaded_file:
            raise ValueError("No file uploaded. Call upload_dataset() first.")
        
        print(f"\n🔍 Classifying reports using uploaded file (Files API)...")
        print(f"   Model: {self.model}")
        print(f"   File URI: {self.uploaded_file.uri if hasattr(self.uploaded_file, 'uri') else self.uploaded_file.name}")
        
        # Load all reports to get IDs for matching predictions
        # Note: This assumes reports.jsonl is in project root data/ folder
        # Adjust path as needed based on where script is run from
        data_file = Path("data/reports.jsonl")
        if not data_file.exists():
            # Try relative to parent directory
            data_file = Path(__file__).parent.parent.parent / "data" / "reports.jsonl"
        if not data_file.exists():
            raise FileNotFoundError(f"Data file not found: {data_file}")
        
        reports = []
        with open(data_file, 'r') as f:
            for line in f:
                if line.strip():
                    reports.append(json.loads(line))
        
        print(f"   Total reports: {len(reports)}")
        
        # Prompt for classification - reference the uploaded file
        user_prompt = """Analyze all radiology reports in the uploaded file and classify each one according to ACR guidelines.

For each report, provide a JSON object with:
- "id": the report ID (exact match from the file)
- "prediction": 0 or 1 (1 = contains indeterminate pulmonary nodule >= 6mm)
- "confidence": 0.0 to 1.0 (confidence score)
- "reasoning": brief explanation of which criteria were met/not met

Return a JSON array with one object per report, in the same order as they appear in the file.

Important: Process ALL reports in the file. The file contains approximately 48,000 reports in JSONL format (one JSON object per line with "id" and "text" fields)."""
        
        try:
            print(f"\n   Sending request to Gemini with file reference...")
            
            # Use Files API: pass the uploaded file object directly in contents
            # The file object contains the URI that Gemini will use
            response = self.client.models.generate_content(
                model=self.model,
                contents=[
                    self.uploaded_file,  # Reference uploaded file directly
                    user_prompt
                ],
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                    system_instruction=self.system_prompt
                )
            )
            
            print(f"   ✅ Received response from Gemini")
            
            # Parse JSON response
            # Response object has .text property for text content
            response_text = response.text if hasattr(response, 'text') else str(response)
            try:
                # Try parsing as JSON directly
                result = json.loads(response_text)
                
                # Handle different response formats
                if isinstance(result, list):
                    predictions = result
                elif isinstance(result, dict) and "predictions" in result:
                    predictions = result["predictions"]
                elif isinstance(result, dict) and "reports" in result:
                    predictions = result["reports"]
                else:
                    # Single object or unexpected format
                    print(f"   ⚠️  Unexpected response format, attempting to parse...")
                    predictions = self._parse_json_response(response_text, reports)
                
                print(f"   Parsed {len(predictions)} predictions from response")
                
            except json.JSONDecodeError as e:
                print(f"   ⚠️  JSON decode error: {e}")
                print(f"   Attempting alternative parsing...")
                predictions = self._parse_json_response(response_text, reports)
            
            # Ensure we have predictions for all reports
            if len(predictions) != len(reports):
                print(f"   ⚠️  Warning: Got {len(predictions)} predictions for {len(reports)} reports")
                print(f"   Attempting to match predictions to reports...")
                predictions = self._match_predictions_to_reports(predictions, reports)
            
            # Save predictions
            output_path = Path(output_file)
            with open(output_path, 'w') as f:
                for pred in predictions:
                    f.write(json.dumps({
                        'id': pred['id'],
                        'prediction': int(pred.get('prediction', 0)),
                        'confidence': float(pred.get('confidence', 0.0))
                    }) + '\n')
            
            print(f"\n💾 Predictions saved to: {output_path}")
            print(f"   Total predictions: {len(predictions)}")
            
            # Statistics
            positives = sum(1 for p in predictions if p.get('prediction') == 1)
            prevalence = 100 * positives / len(predictions) if predictions else 0
            print(f"\n📊 Statistics:")
            print(f"   Positive: {positives} ({prevalence:.2f}%)")
            print(f"   Negative: {len(predictions) - positives}")
            
            return predictions
            
        except Exception as e:
            print(f"\n❌ Error during classification: {e}")
            print(f"   This might be due to:")
            print(f"   1. File too large for single request (try batch processing)")
            print(f"   2. API rate limits")
            print(f"   3. Model context window limits")
            
            if use_batch_processing:
                print(f"\n   Falling back to batch processing mode...")
                # Use output_file as checkpoint_file if not specified
                checkpoint = checkpoint_file if checkpoint_file else output_file
                return self._classify_with_batches(output_file, reports, checkpoint_file=checkpoint)
            else:
                raise
    
    def _parse_json_response(self, response_text, expected_reports=None):
        """Parse JSON response that may contain predictions in various formats"""
        predictions = []
        
        # Try to extract JSON from markdown code blocks
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            if json_end > json_start:
                response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            if json_end > json_start:
                response_text = response_text[json_start:json_end].strip()
        
        try:
            result = json.loads(response_text)
            if isinstance(result, list):
                predictions = result
            elif isinstance(result, dict):
                if "predictions" in result:
                    predictions = result["predictions"]
                elif "reports" in result:
                    predictions = result["reports"]
                else:
                    # Single prediction object
                    predictions = [result]
        except json.JSONDecodeError:
            # Fallback to regex parsing
            predictions = self._parse_response(response_text, expected_reports)
        
        return predictions
    
    def _match_predictions_to_reports(self, predictions, reports):
        """Match predictions to reports by ID, creating defaults for missing ones"""
        pred_dict = {p['id']: p for p in predictions if 'id' in p}
        matched_predictions = []
        
        for report in reports:
            if report['id'] in pred_dict:
                matched_predictions.append(pred_dict[report['id']])
            else:
                # Create default prediction
                matched_predictions.append({
                    'id': report['id'],
                    'prediction': 0,
                    'confidence': 0.0,
                    'reasoning': 'Not found in response'
                })
        
        return matched_predictions
    
    def _classify_with_batches(self, output_file, reports, batch_size=50, checkpoint_file=None):
        """
        Fallback: Process reports in batches when single request fails
        
        For batch processing, we send reports inline (not via Files API) to avoid
        token limit issues. This is more efficient for batch processing.
        
        Args:
            output_file: Path to save predictions
            reports: List of report dictionaries
            batch_size: Number of reports per batch
            checkpoint_file: Optional checkpoint file to resume from
        """
        print(f"\n   Using batch processing mode ({batch_size} reports per batch)...")
        total_batches = (len(reports) + batch_size - 1) // batch_size
        print(f"   Total batches: {total_batches}")
        print(f"   Note: Processing batches inline (not using Files API for batches)")
        
        # Load checkpoint if exists
        completed_ids = set()
        all_predictions = []
        start_idx = 0
        
        if checkpoint_file and Path(checkpoint_file).exists():
            try:
                # Load from JSONL checkpoint file
                # Only consider predictions with non-zero confidence as "completed"
                # (to avoid treating old/default predictions as completed)
                with open(checkpoint_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            pred = json.loads(line)
                            if 'id' in pred:
                                # Only consider predictions with non-zero confidence as completed
                                # This filters out old/default predictions from previous runs
                                if pred.get('confidence', 0) > 0:
                                    completed_ids.add(pred['id'])
                                    all_predictions.append(pred)
                                else:
                                    # Keep old predictions in list but don't mark as completed
                                    all_predictions.append(pred)
                
                # Find starting index
                for i, report in enumerate(reports):
                    if report['id'] not in completed_ids:
                        start_idx = (i // batch_size) * batch_size
                        break
                else:
                    # All reports are completed
                    start_idx = len(reports)
                
                if completed_ids:
                    print(f"   ✅ Resuming from batch {start_idx // batch_size + 1}/{total_batches} ({len(completed_ids)} already processed with non-zero confidence)")
                    print(f"   ⚠️  Note: Found {len(all_predictions) - len(completed_ids)} old predictions with zero confidence (will be overwritten)")
            except Exception as e:
                print(f"   ⚠️  Could not load checkpoint: {e}")
                all_predictions = []
        
        # Initialize predictions dict at start if we have existing predictions
        if all_predictions:
            self._predictions_dict = {p['id']: p for p in all_predictions}
            # Ensure we have entries for all reports
            for report in reports:
                if report['id'] not in self._predictions_dict:
                    self._predictions_dict[report['id']] = {
                        'id': report['id'],
                        'prediction': 0,
                        'confidence': 0.0
                    }
        else:
            self._predictions_dict = {}
            for report in reports:
                self._predictions_dict[report['id']] = {
                    'id': report['id'],
                    'prediction': 0,
                    'confidence': 0.0
                }
        
        for i in range(start_idx, len(reports), batch_size):
            batch = reports[i:i+batch_size]
            # Calculate batch number (1-indexed) accounting for start_idx
            batch_num = (i // batch_size) + 1
            total_batches = (len(reports) + batch_size - 1) // batch_size
            
            # Skip if all reports in batch are already processed
            batch_ids = {r['id'] for r in batch}
            if batch_ids.issubset(completed_ids):
                print(f"\n   Skipping batch {batch_num}/{total_batches} (already processed)...", end="", flush=True)
                # Add existing predictions for this batch
                for report in batch:
                    existing_pred = next((p for p in all_predictions if p['id'] == report['id']), None)
                    if existing_pred:
                        continue  # Already in all_predictions
                print(f" ✅")
                continue
            
            print(f"\n   Processing batch {batch_num}/{total_batches} ({len(batch)} reports)...", end="", flush=True)
            
            try:
                # For batch processing, send reports inline to avoid token limits
                # Format: Report ID and text for each report
                batch_text = "\n\n".join([
                    f"Report ID: {r['id']}\nReport Text: {r['text']}"
                    for r in batch
                ])
                
                batch_prompt = f"""Analyze the following {len(batch)} radiology reports and classify each one according to ACR guidelines.

For each report, provide a JSON object with:
- "id": the report ID (exact match)
- "prediction": 0 or 1 (1 = contains indeterminate pulmonary nodule >= 6mm)
- "confidence": 0.0 to 1.0
- "reasoning": brief explanation

Return a JSON array with {len(batch)} objects, one per report in the same order.

Reports:
{batch_text}"""
                
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=batch_prompt,  # Send inline, not via Files API
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                        system_instruction=self.system_prompt
                    )
                )
                
                # Parse batch response
                response_text = response.text if hasattr(response, 'text') else str(response)
                try:
                    batch_result = json.loads(response_text)
                    if isinstance(batch_result, list):
                        batch_predictions = batch_result
                    elif isinstance(batch_result, dict) and "predictions" in batch_result:
                        batch_predictions = batch_result["predictions"]
                    else:
                        batch_predictions = self._parse_response(response_text, batch)
                except json.JSONDecodeError:
                    batch_predictions = self._parse_response(response_text, batch)
                
                # Update predictions dict with new batch results
                batch_pred_dict = {p['id']: p for p in batch_predictions if 'id' in p}
                for report in batch:
                    if report['id'] in batch_pred_dict:
                        # Update with new prediction
                        self._predictions_dict[report['id']] = batch_pred_dict[report['id']]
                    # If not in batch_pred_dict, keep existing (or default)
                
                print(f" ✅ ({len(batch_predictions)}/{len(batch)} parsed)")
                
                # Save checkpoint periodically
                if checkpoint_file and (batch_num % 10 == 0 or batch_num == total_batches):
                    # Rebuild all_predictions from dict if it was used
                    if hasattr(self, '_predictions_dict'):
                        all_predictions_to_save = [self._predictions_dict[report['id']] for report in reports]
                    else:
                        all_predictions_to_save = all_predictions
                    
                    output_path = Path(output_file)
                    print(f"\n      💾 Saving checkpoint at batch {batch_num}/{total_batches}...")
                    with open(output_path, 'w') as f:
                        for pred in all_predictions_to_save:
                            f.write(json.dumps({
                                'id': pred['id'],
                                'prediction': int(pred.get('prediction', 0)),
                                'confidence': float(pred.get('confidence', 0.0))
                            }) + '\n')
                    print(f"      ✅ Checkpoint saved to {output_path} ({len(all_predictions_to_save)}/{len(reports)} predictions)")
                
            except Exception as e:
                print(f"      ❌ Error processing batch: {e}")
                # Keep existing predictions for failed batch (don't overwrite)
                # The dict already has defaults, so no action needed
        
        # Rebuild all_predictions from dict if it was used
        if hasattr(self, '_predictions_dict'):
            all_predictions = [self._predictions_dict[report['id']] for report in reports]
            delattr(self, '_predictions_dict')  # Clean up
        
        # Ensure we have predictions for all reports
        if len(all_predictions) != len(reports):
            pred_dict = {p['id']: p for p in all_predictions}
            all_predictions = []
            for report in reports:
                if report['id'] in pred_dict:
                    all_predictions.append(pred_dict[report['id']])
                else:
                    all_predictions.append({
                        'id': report['id'],
                        'prediction': 0,
                        'confidence': 0.0
                    })
        
        # Save all predictions
        output_path = Path(output_file)
        with open(output_path, 'w') as f:
            for pred in all_predictions:
                f.write(json.dumps({
                    'id': pred['id'],
                    'prediction': int(pred.get('prediction', 0)),
                    'confidence': float(pred.get('confidence', 0.0))
                }) + '\n')
        
        print(f"\n💾 Predictions saved to: {output_path}")
        return all_predictions
    
    def _parse_response(self, response_text, expected_reports=None):
        """Parse classification response into structured predictions"""
        predictions = []
        
        # Try to extract report classifications
        # Pattern: Report ID: <id>\nClassification: <0|1>\nConfidence: <float>\nReasoning: <text>
        pattern = r'Report ID:\s*([a-f0-9]+).*?Classification:\s*([01]).*?Confidence:\s*([0-9.]+)'
        
        matches = re.finditer(pattern, response_text, re.DOTALL | re.IGNORECASE)
        
        for match in matches:
            report_id = match.group(1)
            classification = int(match.group(2))
            confidence = float(match.group(3))
            
            predictions.append({
                'id': report_id,
                'prediction': classification,
                'confidence': confidence
            })
        
        # If pattern matching didn't work, try alternative parsing
        if not predictions:
            print("      ⚠️  Pattern matching failed, trying alternative parsing...")
            # Fallback: try to extract from structured format
            lines = response_text.split('\n')
            current_id = None
            current_pred = None
            current_conf = None
            
            for line in lines:
                if 'Report ID' in line or 'report id' in line.lower():
                    id_match = re.search(r'([a-f0-9]{40,})', line)
                    if id_match:
                        current_id = id_match.group(1)
                elif 'Classification' in line or 'classification' in line.lower():
                    class_match = re.search(r'([01])', line)
                    if class_match:
                        current_pred = int(class_match.group(1))
                elif 'Confidence' in line or 'confidence' in line.lower():
                    conf_match = re.search(r'([0-9.]+)', line)
                    if conf_match:
                        current_conf = float(conf_match.group(1))
                
                if current_id and current_pred is not None and current_conf is not None:
                    predictions.append({
                        'id': current_id,
                        'prediction': current_pred,
                        'confidence': current_conf
                    })
                    current_id = None
                    current_pred = None
                    current_conf = None
        
        # If we still don't have predictions and have expected reports, create defaults
        if not predictions and expected_reports:
            print("      ⚠️  Could not parse response, using default predictions")
            for report in expected_reports:
                predictions.append({
                    'id': report['id'],
                    'prediction': 0,
                    'confidence': 0.5
                })
        
        return predictions


def main():
    """Main function to run classification"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Classify radiology reports using Gemini Files API")
    parser.add_argument("--data-file", type=str, default="data/reports.jsonl",
                       help="Path to reports.jsonl file")
    parser.add_argument("--output", type=str, default="predictions.jsonl",
                       help="Output file for predictions")
    parser.add_argument("--model", type=str, default="gemini-2.5-flash-lite",
                       help="Gemini model to use (default: gemini-2.5-flash-lite, no rate limits)")
    parser.add_argument("--api-key", type=str, default=None,
                       help="Gemini API key (or set GEMINI_API_KEY env var)")
    parser.add_argument("--batch-size", type=int, default=50,
                       help="Number of reports to process per request (fallback mode only, default: 50)")
    parser.add_argument("--use-batch-processing", action="store_true",
                       help="Force batch processing mode instead of single request")
    
    args = parser.parse_args()
    
    # Initialize classifier
    classifier = GeminiFilesClassifier(api_key=args.api_key, model=args.model)
    
    # Upload dataset (Files API approach)
    classifier.upload_dataset(args.data_file)
    
    # Classify all reports using Files API
    if args.use_batch_processing:
        # Force batch mode
        reports = []
        with open(args.data_file, 'r') as f:
            for line in f:
                if line.strip():
                    reports.append(json.loads(line))
        predictions = classifier._classify_with_batches(
            output_file=args.output,
            reports=reports,
            batch_size=args.batch_size
        )
    else:
        # Try single request first, fallback to batches if needed
        predictions = classifier.classify_all_reports(
            output_file=args.output,
            use_batch_processing=True  # Enable fallback
        )
    
    print(f"\n✅ Classification complete!")
    print(f"   Results saved to: {args.output}")


if __name__ == "__main__":
    main()
