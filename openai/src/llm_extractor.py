"""LLM-based feature extraction using OpenAI API"""
import json
import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock


class LLMExtractor:
    """Extract structured features from radiology reports using OpenAI"""
    
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini", max_workers: int = 10, batch_size: int = 5):
        """
        Initialize the LLM extractor.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: OpenAI model to use (default: gpt-4o-mini for cost efficiency)
            max_workers: Maximum number of parallel API calls (default: 10)
            batch_size: Number of reports to process per API call (default: 5, reduces API calls by 5x)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not provided. Set OPENAI_API_KEY env var or pass api_key parameter.")
        
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        self.max_workers = max_workers
        self.batch_size = batch_size  # Reports per API call
        self.lock = Lock()  # For thread-safe progress tracking
        
        # System prompt based on ACR guidelines - Enhanced for better nodule detection
        self.system_prompt = """You are a medical AI assistant specialized in analyzing radiology reports for pulmonary nodules.

Your task is to extract structured information about pulmonary nodules from radiology reports according to ACR guidelines.

**IMPORTANT**: Be thorough and extract ALL mentions of pulmonary nodules, even if they are small (<6mm) or have benign features. The goal is complete extraction - classification happens later.

**What counts as a pulmonary nodule:**
- Explicit mentions: "nodule", "pulmonary nodule", "lung nodule", "pulmonary nodularity"
- Related terms: "mass" (if in lung parenchyma), "opacity" (if nodular), "lesion" (if nodular), "nodular density", "nodular opacity"
- Exclude: lymph nodes, mediastinal masses, pleural masses (unless clearly pulmonary), breast nodules, thyroid nodules

**Size extraction:**
- Extract sizes in ANY format: "10 mm", "10mm", "0.3 cm", "3mm", "sub-5 mm", "<5 mm", "less than 5 mm", "greater than 8 mm"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size mentioned if multiple sizes are given
- If size range given (e.g., "2-3 mm"), use the maximum value
- If "sub-X mm" or "<X mm", use X-1 (e.g., "sub-5 mm" = 4 mm)
- If ">X mm" or "greater than X mm", use X+1 (e.g., ">8 mm" = 9 mm)

**Stability detection:**
- Look for: "stable", "unchanged", "no change", "no interval change", "stable over X years", "unchanged compared to prior"
- "Stable" alone may mean short-term stability - only mark stable_2yr_solid/stable_5yr_ggn if explicitly stated as 2+ years (solid) or 5+ years (GGN)
- If comparison study mentioned but no explicit stability statement, set stability_mentioned=true but stable_2yr_solid/stable_5yr_ggn=false

**Malignancy context:**
- Look for: "malignancy", "cancer", "neoplasm", "metastasis", "metastatic", "oncology", "chemotherapy", "radiation", "treatment"
- Also check clinical history section for malignancy mentions
- If malignancy is mentioned anywhere in the report, set known_malignancy=true

For each report, extract the following features:

1. **nodule_present**: Boolean - Does the report mention ANY pulmonary nodule(s)? Be thorough - extract even small nodules.
2. **nodule_type**: String - Type of nodule(s): "solid", "part-solid", "ground-glass" (or "ggn"), "mixed", "unspecified", or "none"
   - If type not specified but nodule mentioned, use "unspecified"
3. **max_size_mm**: Float - Maximum nodule size in mm (convert from cm if needed, use largest if multiple sizes)
4. **avg_size_mm**: Float - Average nodule size in mm (if explicitly stated, otherwise null)
5. **size_6mm_or_larger**: Boolean - Is there ANY nodule >= 6mm? (use max_size_mm >= 6.0)
6. **stability_mentioned**: Boolean - Is stability/comparison mentioned at all?
7. **stable_2yr_solid**: Boolean - For solid/part-solid: explicitly stable for 2+ years?
8. **stable_5yr_ggn**: Boolean - For ground-glass: explicitly stable for 5+ years?
9. **calcification_type**: String - "complete", "central", "ring", "partial", "none", or "not_mentioned"
10. **macroscopic_fat**: Boolean - Is macroscopic fat mentioned?
11. **perifissural_triangular**: Boolean - Is nodule described as perifissural or triangular?
12. **perifissural_size**: Float - Size of perifissural/triangular nodule in mm (or None)
13. **known_malignancy**: Boolean - Is there mention of known malignancy or active lung cancer treatment?
14. **lung_rads_mentioned**: Boolean - Is "Lung-RADS" or "LungRADS" mentioned?
15. **cpt_71271**: Boolean - Is CPT code 71271 (lung cancer screening) mentioned?
16. **multiple_nodules**: Boolean - Are multiple nodules mentioned?

**Examples of what to extract:**
- "There is a 10 mm nodule" → nodule_present=true, max_size_mm=10.0, size_6mm_or_larger=true
- "0.3 cm nodule" → nodule_present=true, max_size_mm=3.0, size_6mm_or_larger=false
- "Stable 7 mm pulmonary nodule" → nodule_present=true, max_size_mm=7.0, size_6mm_or_larger=true, stability_mentioned=true, stable_2yr_solid=true (if "stable" implies 2+ years)
- "Sub-5 mm nodule" → nodule_present=true, max_size_mm=4.0, size_6mm_or_larger=false
- "New ill-defined hazy nodular density measuring 9 mm" → nodule_present=true, max_size_mm=9.0, size_6mm_or_larger=true, nodule_type="ground-glass" or "unspecified"

Return ONLY valid JSON with these exact keys. Use null for missing/not mentioned values. Be thorough - it's better to extract a nodule that might later be excluded than to miss it entirely."""

    def extract_features(self, report_text: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        Extract structured features from a single report.
        
        Args:
            report_text: The radiology report text
            max_retries: Maximum number of retry attempts on failure
            
        Returns:
            Dictionary of extracted features
        """
        user_prompt = f"""Extract features from this radiology report:

{report_text}

**Instructions:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

Return ONLY valid JSON with the following structure:
{{
    "nodule_present": boolean or null,
    "nodule_type": string or null,
    "max_size_mm": number or null,
    "avg_size_mm": number or null,
    "size_6mm_or_larger": boolean or null,
    "stability_mentioned": boolean or null,
    "stable_2yr_solid": boolean or null,
    "stable_5yr_ggn": boolean or null,
    "calcification_type": string or null,
    "macroscopic_fat": boolean or null,
    "perifissural_triangular": boolean or null,
    "perifissural_size": number or null,
    "known_malignancy": boolean or null,
    "lung_rads_mentioned": boolean or null,
    "cpt_71271": boolean or null,
    "multiple_nodules": boolean or null
}}"""

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.0,  # Deterministic extraction
                    response_format={"type": "json_object"},
                    timeout=30.0  # 30 second timeout
                )
                
                content = response.choices[0].message.content
                features = json.loads(content)
                return features
                
            except json.JSONDecodeError as e:
                if attempt < max_retries - 1:
                    time.sleep(0.5 * (attempt + 1))  # Exponential backoff
                    continue
                print(f"JSON decode error after {max_retries} attempts: {e}")
                return self._default_features()
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = min(2 ** attempt, 10)  # Exponential backoff, max 10s
                    time.sleep(wait_time)
                    continue
                print(f"Error extracting features after {max_retries} attempts: {e}")
                return self._default_features()
        
        return self._default_features()
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """
        Extract features from multiple reports in a single API call.
        This dramatically reduces the number of API calls needed.
        
        Args:
            reports_batch: List of report dicts with 'id' and 'text' (typically 3-10 reports)
            max_retries: Maximum number of retry attempts on failure
            
        Returns:
            List of feature dictionaries (one per report)
        """
        if not reports_batch:
            return []
        
        # Create a prompt that processes all reports at once
        reports_text = "\n\n---REPORT SEPARATOR---\n\n".join(
            [f"REPORT_ID: {r['id']}\n{r['text']}" for r in reports_batch]
        )
        
        user_prompt = f"""Extract features from these {len(reports_batch)} radiology reports.
Each report is separated by "---REPORT SEPARATOR---".

{reports_text}

**Instructions for each report:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

Return a JSON array where each element corresponds to one report (in the same order).
Each element should have this structure:
{{
    "nodule_present": boolean or null,
    "nodule_type": string or null,
    "max_size_mm": number or null,
    "avg_size_mm": number or null,
    "size_6mm_or_larger": boolean or null,
    "stability_mentioned": boolean or null,
    "stable_2yr_solid": boolean or null,
    "stable_5yr_ggn": boolean or null,
    "calcification_type": string or null,
    "macroscopic_fat": boolean or null,
    "perifissural_triangular": boolean or null,
    "perifissural_size": number or null,
    "known_malignancy": boolean or null,
    "lung_rads_mentioned": boolean or null,
    "cpt_71271": boolean or null,
    "multiple_nodules": boolean or null
}}

Return ONLY a valid JSON array with {len(reports_batch)} elements. Process each report carefully."""

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt + "\n\nIMPORTANT: Return a JSON array with one object per report, in the same order as provided."},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.0,
                    response_format={"type": "json_object"},
                    timeout=60.0  # Longer timeout for batch processing
                )
                
                content = response.choices[0].message.content
                result = json.loads(content)
                
                # Handle different response formats
                if isinstance(result, list):
                    features_list = result
                elif isinstance(result, dict) and "reports" in result:
                    features_list = result["reports"]
                elif isinstance(result, dict) and len(result) == len(reports_batch):
                    # If it's a dict with numeric keys, convert to list
                    features_list = [result.get(str(i), self._default_features()) for i in range(len(reports_batch))]
                else:
                    # Fallback: try to extract array from response
                    features_list = [self._default_features()] * len(reports_batch)
                
                # Ensure we have the right number of results
                if len(features_list) != len(reports_batch):
                    print(f"Warning: Expected {len(reports_batch)} results, got {len(features_list)}. Padding with defaults.")
                    while len(features_list) < len(reports_batch):
                        features_list.append(self._default_features())
                    features_list = features_list[:len(reports_batch)]
                
                # Add report IDs
                for i, (report, features) in enumerate(zip(reports_batch, features_list)):
                    features['id'] = report['id']
                
                return features_list
                
            except json.JSONDecodeError as e:
                if attempt < max_retries - 1:
                    wait_time = min(2 ** attempt, 10)
                    time.sleep(wait_time)
                    continue
                print(f"JSON decode error after {max_retries} attempts: {e}")
                return [self._default_features() for _ in reports_batch]
            except Exception as e:
                error_str = str(e)
                # Check for rate limit errors
                if "429" in error_str or "rate_limit" in error_str.lower():
                    if "per day" in error_str.lower() or "RPD" in error_str:
                        print(f"\n⚠️  DAILY RATE LIMIT REACHED. You've hit your daily API limit.")
                        print(f"   Processed: {sum(1 for r in reports_batch if r.get('id'))} reports")
                        print(f"   Solution: Wait until your limit resets (usually midnight UTC) or upgrade your plan.")
                        print(f"   The checkpoint file will allow you to resume when the limit resets.\n")
                        raise  # Re-raise to stop processing
                    else:
                        # Per-minute rate limit - wait and retry
                        wait_time = min(60 * (attempt + 1), 300)  # Wait up to 5 minutes
                        print(f"Rate limit hit, waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                        continue
                
                if attempt < max_retries - 1:
                    wait_time = min(2 ** attempt, 10)
                    time.sleep(wait_time)
                    continue
                print(f"Error extracting batch features after {max_retries} attempts: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]
    
    def extract_batch(self, reports: List[Dict[str, str]], batch_size: int = 10, delay: float = 0.1, 
                     use_parallel: bool = True, checkpoint_file: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Extract features from multiple reports with parallel processing and rate limiting.
        
        Args:
            reports: List of report dicts with 'id' and 'text'
            batch_size: Number of reports to process before a pause (for sequential mode)
            delay: Delay in seconds between batches (for sequential mode)
            use_parallel: Use parallel processing (default: True, much faster)
            checkpoint_file: Optional file path to save progress periodically
            
        Returns:
            List of feature dictionaries (one per report), in same order as input
        """
        total = len(reports)
        start_time = time.time()
        
        # Load checkpoint if exists
        completed_ids = set()
        if checkpoint_file and os.path.exists(checkpoint_file):
            try:
                with open(checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                    completed_ids = {item['id'] for item in checkpoint_data}
                    print(f"Loaded checkpoint: {len(completed_ids)}/{total} already processed")
            except Exception as e:
                print(f"Warning: Could not load checkpoint: {e}")
        
        # Filter out already completed reports
        if completed_ids:
            reports_to_process = [(i, r) for i, r in enumerate(reports) if r['id'] not in completed_ids]
            print(f"Resuming: {len(reports_to_process)}/{total} remaining")
        else:
            reports_to_process = list(enumerate(reports))
        
        if not reports_to_process:
            # All done, load from checkpoint
            if checkpoint_file and os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'r') as f:
                    return json.load(f)
            return []
        
        if use_parallel:
            return self._extract_batch_parallel(reports, reports_to_process, total, start_time, checkpoint_file)
        else:
            return self._extract_batch_sequential(reports, reports_to_process, total, start_time, batch_size, delay, checkpoint_file)
    
    def _extract_batch_parallel(self, reports: List[Dict[str, str]], reports_to_process: List[tuple], 
                                total: int, start_time: float, checkpoint_file: Optional[str]) -> List[Dict[str, Any]]:
        """Extract features using parallel processing with batching"""
        features_dict = {}  # Use dict to maintain order
        completed_count = [0]  # Use list for thread-safe counter
        
        # Group reports into batches
        batches = []
        for i in range(0, len(reports_to_process), self.batch_size):
            batch_indices_reports = reports_to_process[i:i + self.batch_size]
            batches.append(batch_indices_reports)
        
        def process_batch(batch_data):
            batch_indices_reports = batch_data
            batch_reports = [r for _, r in batch_indices_reports]
            batch_indices = [idx for idx, _ in batch_indices_reports]
            
            try:
                features_list = self.extract_features_batch(batch_reports)
                
                with self.lock:
                    for idx, features in zip(batch_indices, features_list):
                        features_dict[idx] = features
                        completed_count[0] += 1
                    
                    elapsed = time.time() - start_time
                    rate = completed_count[0] / elapsed if elapsed > 0 else 0
                    eta = (total - completed_count[0]) / rate if rate > 0 else 0
                    api_calls_saved = completed_count[0] - (completed_count[0] // self.batch_size)
                    print(f"[{completed_count[0]}/{total}] ({rate:.1f} rec/sec, ETA: {eta/60:.1f} min, ~{api_calls_saved} API calls saved) - Batch of {len(batch_reports)}")
                
                return batch_indices, features_list
            except Exception as e:
                # If batch fails, process individually as fallback
                print(f"Batch failed, processing individually: {e}")
                for idx, report in batch_indices_reports:
                    try:
                        features = self.extract_features(report['text'])
                        features['id'] = report['id']
                        with self.lock:
                            features_dict[idx] = features
                            completed_count[0] += 1
                    except Exception as e2:
                        print(f"Error processing {report['id'][:8]}: {e2}")
                        features = self._default_features()
                        features['id'] = report['id']
                        with self.lock:
                            features_dict[idx] = features
                            completed_count[0] += 1
                return batch_indices, []
        
        # Process batches in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(process_batch, batch): batch for batch in batches}
            
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    batch_data = futures[future]
                    print(f"Failed to process batch: {e}")
        
        # Save checkpoint periodically
        if checkpoint_file:
            all_features = [features_dict.get(i, self._default_features()) for i in range(total)]
            # Fill in missing with defaults
            for i in range(total):
                if i not in features_dict:
                    all_features[i] = self._default_features()
                    all_features[i]['id'] = reports[i]['id']
            
            with open(checkpoint_file, 'w') as f:
                json.dump(all_features, f, indent=2)
        
        # Return in original order
        return [features_dict.get(i, self._default_features()) for i in range(total)]
    
    def _extract_batch_sequential(self, reports: List[Dict[str, str]], reports_to_process: List[tuple],
                                  total: int, start_time: float, batch_size: int, delay: float,
                                  checkpoint_file: Optional[str]) -> List[Dict[str, Any]]:
        """Extract features sequentially (fallback mode)"""
        features_list = []
        
        for i, (idx, report) in enumerate(reports_to_process):
            if i > 0 and i % batch_size == 0:
                time.sleep(delay)  # Rate limiting
            
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed if elapsed > 0 else 0
            eta = (len(reports_to_process) - i - 1) / rate if rate > 0 else 0
            print(f"Extracting [{i+1}/{len(reports_to_process)}] ({rate:.1f} rec/sec, ETA: {eta/60:.1f} min): {report['id'][:8]}...")
            
            features = self.extract_features(report['text'])
            features['id'] = report['id']
            features_list.append((idx, features))
            
            # Save checkpoint periodically
            if checkpoint_file and (i + 1) % 100 == 0:
                # Merge with existing features
                all_features = {}
                if os.path.exists(checkpoint_file):
                    try:
                        with open(checkpoint_file, 'r') as f:
                            existing = json.load(f)
                            all_features = {j: f for j, f in enumerate(existing)}
                    except:
                        pass
                
                for idx, feat in features_list:
                    all_features[idx] = feat
                
                with open(checkpoint_file, 'w') as f:
                    json.dump([all_features.get(i, self._default_features()) for i in range(total)], f, indent=2)
        
        # Build final list in original order
        features_dict = {idx: feat for idx, feat in features_list}
        return [features_dict.get(i, self._default_features()) for i in range(total)]
    
    def _default_features(self) -> Dict[str, Any]:
        """Return default feature dictionary for error cases"""
        return {
            "nodule_present": None,
            "nodule_type": None,
            "max_size_mm": None,
            "avg_size_mm": None,
            "size_6mm_or_larger": None,
            "stability_mentioned": None,
            "stable_2yr_solid": None,
            "stable_5yr_ggn": None,
            "calcification_type": None,
            "macroscopic_fat": None,
            "perifissural_triangular": None,
            "perifissural_size": None,
            "known_malignancy": None,
            "lung_rads_mentioned": None,
            "cpt_71271": None,
            "multiple_nodules": None
        }


if __name__ == "__main__":
    # Test extraction
    import os
    extractor = LLMExtractor()
    test_report = {
        "id": "test",
        "text": "CT CHEST: There is a 8mm solid pulmonary nodule in the right upper lobe. No calcification. No prior comparison."
    }
    features = extractor.extract_features(test_report['text'])
    print(json.dumps(features, indent=2))
