"""Multi-provider LLM-based feature extraction"""
import json
import os
from typing import List, Dict, Any, Optional
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from collections import deque


class BaseLLMExtractor:
    """Base class for LLM extractors"""
    
    def __init__(self, max_workers: int = 10, batch_size: int = 5):
        self.max_workers = max_workers
        self.batch_size = batch_size
        self.lock = Lock()
        # Token rate limiting: track token usage over time windows
        self.token_usage = deque()  # (timestamp, tokens)
        self.max_tokens_per_minute = 30000  # Default Anthropic limit
        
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
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features from multiple reports - to be implemented by subclasses"""
        raise NotImplementedError
    
    def extract_batch(self, reports: List[Dict[str, str]], batch_size: int = 10, delay: float = 0.1,
                     use_parallel: bool = True, checkpoint_file: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Extract features from multiple reports with parallel processing and checkpoint support.
        Compatible with original LLMExtractor interface.
        """
        import json
        import os
        
        total = len(reports)
        start_time = time.time()
        
        # Load checkpoint if exists
        completed_ids = set()
        if checkpoint_file and os.path.exists(checkpoint_file):
            try:
                with open(checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                    completed_ids = {item['id'] for item in checkpoint_data if 'id' in item}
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
        """Extract features using parallel processing with batching and token rate limiting"""
        import json
        import os
        
        features_dict = {}
        completed_count = [0]
        last_token_check = [time.time()]
        
        # Group reports into batches
        batches = []
        for i in range(0, len(reports_to_process), self.batch_size):
            batch_indices_reports = reports_to_process[i:i + self.batch_size]
            batches.append(batch_indices_reports)
        
        def process_batch(batch_data):
            batch_indices_reports = batch_data
            batch_reports = [r for _, r in batch_indices_reports]
            batch_indices = [idx for idx, _ in batch_indices_reports]
            
            # Estimate tokens (rough: ~4 chars per token, add overhead for prompts)
            estimated_tokens = sum(len(r['text']) for r in batch_reports) // 4 + 500  # Add prompt overhead
            
            # Token rate limiting: check if we need to wait
            with self.lock:
                now = time.time()
                # Remove token usage older than 1 minute
                while self.token_usage and self.token_usage[0][0] < now - 60:
                    self.token_usage.popleft()
                
                # Calculate current token usage in last minute
                current_tokens = sum(tokens for _, tokens in self.token_usage)
                
                # If we'd exceed limit, wait
                if current_tokens + estimated_tokens > self.max_tokens_per_minute:
                    wait_time = 60 - (now - (self.token_usage[0][0] if self.token_usage else now))
                    if wait_time > 0:
                        print(f"⏳ Token rate limit: waiting {wait_time:.1f}s (used {current_tokens}/{self.max_tokens_per_minute} tokens/min)...")
                        time.sleep(wait_time)
                        # Recalculate after wait
                        now = time.time()
                        while self.token_usage and self.token_usage[0][0] < now - 60:
                            self.token_usage.popleft()
                
                # Record token usage
                self.token_usage.append((now, estimated_tokens))
            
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
                    current_tokens = sum(tokens for _, tokens in self.token_usage)
                    print(f"[{completed_count[0]}/{total}] ({rate:.1f} rec/sec, ETA: {eta/60:.1f} min, ~{api_calls_saved} API calls saved, {current_tokens}/{self.max_tokens_per_minute} tokens/min) - Batch of {len(batch_reports)}")
                
                # Save checkpoint periodically
                if checkpoint_file and completed_count[0] % 100 == 0:
                    all_features = [features_dict.get(i, self._default_features()) for i in range(total)]
                    for i in range(total):
                        if i not in features_dict:
                            all_features[i] = self._default_features()
                            all_features[i]['id'] = reports[i]['id']
                    with open(checkpoint_file, 'w') as f:
                        json.dump(all_features, f, indent=2)
                
                return batch_indices, features_list
            except Exception as e:
                error_str = str(e)
                # If token rate limit error, reduce token usage tracking
                if "429" in error_str and "token" in error_str.lower():
                    with self.lock:
                        # Remove recent token usage to allow retry
                        if self.token_usage:
                            self.token_usage.pop()
                print(f"Batch failed: {e}")
                return batch_indices, [self._default_features() for _ in batch_reports]
        
        # Reduce workers if token limit is low
        # For 50k tokens/min with ~1000 tokens per batch of 5 reports, we can do ~50 batches/min
        # With conservative estimate, use fewer workers to avoid hitting limits
        tokens_per_batch = self.batch_size * 200  # Rough estimate: 200 tokens per report
        batches_per_minute = self.max_tokens_per_minute // tokens_per_batch
        effective_workers = min(self.max_workers, max(1, batches_per_minute // 2))  # Use half to be safe
        if effective_workers < self.max_workers:
            print(f"⚠️  Reducing workers to {effective_workers} to respect token rate limit ({self.max_tokens_per_minute} tokens/min)")
        
        with ThreadPoolExecutor(max_workers=effective_workers) as executor:
            futures = {executor.submit(process_batch, batch): batch for batch in batches}
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    print(f"Failed to process batch: {e}")
        
        # Final checkpoint save
        if checkpoint_file:
            all_features = [features_dict.get(i, self._default_features()) for i in range(total)]
            for i in range(total):
                if i not in features_dict:
                    all_features[i] = self._default_features()
                    all_features[i]['id'] = reports[i]['id']
            with open(checkpoint_file, 'w') as f:
                json.dump(all_features, f, indent=2)
        
        return [features_dict.get(i, self._default_features()) for i in range(total)]
    
    def _extract_batch_sequential(self, reports: List[Dict[str, str]], reports_to_process: List[tuple],
                                 total: int, start_time: float, batch_size: int, delay: float,
                                 checkpoint_file: Optional[str]) -> List[Dict[str, Any]]:
        """Extract features sequentially (fallback mode)"""
        import json
        import os
        
        features_list = []
        
        for i, (idx, report) in enumerate(reports_to_process):
            if i > 0 and i % batch_size == 0:
                time.sleep(delay)
            
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed if elapsed > 0 else 0
            eta = (len(reports_to_process) - i - 1) / rate if rate > 0 else 0
            print(f"Extracting [{i+1}/{len(reports_to_process)}] ({rate:.1f} rec/sec, ETA: {eta/60:.1f} min): {report['id'][:8]}...")
            
            # Process single report (wrap in batch)
            try:
                features = self.extract_features_batch([report])[0]
            except:
                features = self._default_features()
            features['id'] = report['id']
            features_list.append((idx, features))
        
        features_dict = {idx: feat for idx, feat in features_list}
        return [features_dict.get(i, self._default_features()) for i in range(total)]


class OpenAIExtractor(BaseLLMExtractor):
    """OpenAI GPT extractor"""
    
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini", max_workers: int = 10, batch_size: int = 5):
        super().__init__(max_workers, batch_size)
        from openai import OpenAI
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not provided. Set OPENAI_API_KEY env var.")
        
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using OpenAI API"""
        if not reports_batch:
            return []
        
        reports_text = "\n\n---REPORT SEPARATOR---\n\n".join(
            [f"REPORT_ID: {r['id']}\n{r['text']}" for r in reports_batch]
        )
        
        user_prompt = f"""Extract features from these {len(reports_batch)} radiology reports.
Each report is separated by "---REPORT SEPARATOR---".

**Instructions for each report:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

{reports_text}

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

Return ONLY a valid JSON array with {len(reports_batch)} elements."""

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
                    timeout=60.0
                )
                
                content = response.choices[0].message.content
                result = json.loads(content)
                
                # Handle different response formats
                if isinstance(result, list):
                    features_list = result
                elif isinstance(result, dict) and "reports" in result:
                    features_list = result["reports"]
                elif isinstance(result, dict):
                    features_list = [result.get(str(i), self._default_features()) for i in range(len(reports_batch))]
                else:
                    features_list = [self._default_features()] * len(reports_batch)
                
                if len(features_list) != len(reports_batch):
                    while len(features_list) < len(reports_batch):
                        features_list.append(self._default_features())
                    features_list = features_list[:len(reports_batch)]
                
                for i, (report, features) in enumerate(zip(reports_batch, features_list)):
                    features['id'] = report['id']
                
                return features_list
                
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "rate_limit" in error_str.lower():
                    if "per day" in error_str.lower() or "RPD" in error_str:
                        print(f"\n⚠️  DAILY RATE LIMIT REACHED for OpenAI.")
                        raise
                if attempt < max_retries - 1:
                    time.sleep(min(2 ** attempt, 10))
                    continue
                print(f"Error: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]


class AnthropicExtractor(BaseLLMExtractor):
    """Anthropic Claude extractor - Uses batch API for efficient processing"""
    
    def __init__(self, api_key: str = None, model: str = "claude-haiku-4-5-20251001", max_workers: int = 10, batch_size: int = 5, use_batch_api: bool = False):
        """
        Initialize Anthropic Claude extractor.
        
        Valid model names (2025):
        - claude-haiku-4-5-20251001 (recommended, 50k tokens/min, fastest)
        - claude-sonnet-4-20250514 (30k tokens/min)
        - claude-sonnet-4 (may also work)
        - claude-3-5-sonnet-latest
        - claude-3-opus-20240229 (most capable)
        """
        super().__init__(max_workers, batch_size)
        try:
            import anthropic
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("Anthropic API key not provided. Set ANTHROPIC_API_KEY env var.")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = model
        self.use_batch_api = use_batch_api
        # Claude Haiku Active: 50,000 input tokens/minute (better than Sonnet's 30k)
        self.max_tokens_per_minute = 50000 if "haiku" in model.lower() else 30000
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using Anthropic Claude API - uses batch API if enabled"""
        if not reports_batch:
            return []
        
        if self.use_batch_api:
            return self._extract_with_batch_api(reports_batch, max_retries)
        else:
            return self._extract_with_standard_api(reports_batch, max_retries)
    
    def _extract_with_batch_api(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using Anthropic's batch API (more efficient)"""
        # Create batch requests - one per report
        batch_requests = []
        for i, report in enumerate(reports_batch):
            user_prompt = f"""Extract features from this radiology report:

**Instructions:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

{report['text']}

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
            
            batch_requests.append({
                "custom_id": report['id'],
                "params": {
                    "model": self.model,
                    "max_tokens": 2048,
                    "temperature": 0.0,
                    "system": self.system_prompt + "\n\nIMPORTANT: Return ONLY valid JSON with the exact structure specified.",
                    "messages": [
                        {"role": "user", "content": user_prompt}
                    ]
                }
            })
        
        for attempt in range(max_retries):
            try:
                # Submit batch request
                message_batch = self.client.messages.batches.create(requests=batch_requests)
                
                # Poll for completion (batch API is async)
                batch_id = message_batch.id
                max_poll_time = 600  # 10 minutes max wait (batches can take time)
                poll_start = time.time()
                
                while time.time() - poll_start < max_poll_time:
                    batch_status = self.client.messages.batches.retrieve(batch_id)
                    
                    # Check processing_status (not status)
                    if batch_status.processing_status == "ended":
                        # Batch completed - download results from results_url
                        if not batch_status.results_url:
                            raise Exception("Batch ended but no results URL available")
                        
                        # Download results JSONL file
                        import urllib.request
                        with urllib.request.urlopen(batch_status.results_url) as response:
                            results_data = response.read().decode('utf-8')
                        
                        # Parse JSONL results
                        results_dict = {}
                        for line in results_data.strip().split('\n'):
                            if line:
                                result = json.loads(line)
                                custom_id = result.get('custom_id')
                                
                                if 'error' in result:
                                    print(f"⚠️  Error for report {custom_id}: {result['error']}")
                                    features = self._default_features()
                                    features['id'] = custom_id
                                    results_dict[custom_id] = features
                                else:
                                    # Extract content from response
                                    response_data = result.get('response', {})
                                    content_list = response_data.get('content', [])
                                    
                                    if content_list and len(content_list) > 0:
                                        content = content_list[0].get('text', '')
                                        
                                        # Extract JSON from response
                                        if "```json" in content:
                                            content = content.split("```json")[1].split("```")[0].strip()
                                        elif "```" in content:
                                            content = content.split("```")[1].split("```")[0].strip()
                                        
                                        try:
                                            features = json.loads(content)
                                            features['id'] = custom_id
                                            results_dict[custom_id] = features
                                        except json.JSONDecodeError as e:
                                            print(f"⚠️  JSON decode error for {custom_id}: {e}")
                                            features = self._default_features()
                                            features['id'] = custom_id
                                            results_dict[custom_id] = features
                                    else:
                                        features = self._default_features()
                                        features['id'] = custom_id
                                        results_dict[custom_id] = features
                        
                        # Ensure we have results for all reports (in order)
                        ordered_features = []
                        for report in reports_batch:
                            if report['id'] in results_dict:
                                ordered_features.append(results_dict[report['id']])
                            else:
                                features = self._default_features()
                                features['id'] = report['id']
                                ordered_features.append(features)
                        
                        return ordered_features
                    
                    elif batch_status.processing_status == "canceling":
                        raise Exception("Batch processing was canceled")
                    
                    # Still processing (in_progress), wait a bit
                    time.sleep(5)  # Check every 5 seconds
                
                raise Exception("Batch processing timed out after 10 minutes")
                
            except Exception as e:
                error_str = str(e)
                # If batch API fails, fall back to standard API
                if attempt == 0 and self.use_batch_api:
                    print(f"⚠️  Batch API failed ({error_str[:100]}), falling back to standard API...")
                    return self._extract_with_standard_api(reports_batch, max_retries)
                
                # Check for 404 (model not found) errors
                if "404" in error_str or "not_found" in error_str.lower():
                    print(f"\n❌ Model not found: {self.model}")
                    print(f"   Error: {error_str}")
                    print(f"\n   Valid Anthropic models:")
                    print(f"   - claude-haiku-4-5-20251001 (recommended, 50k tokens/min)")
                    print(f"   - claude-sonnet-4-20250514")
                    print(f"   - claude-3-5-sonnet-20241022")
                    raise ValueError(f"Model {self.model} not found. Use a valid Anthropic model name.")
                
                # Check for token rate limit errors
                if "429" in error_str or "rate_limit" in error_str.lower():
                    if "token" in error_str.lower() or "50,000" in error_str or "30,000" in error_str:
                        wait_time = min(60 + (attempt * 10), 120)
                        print(f"⚠️  Token rate limit hit. Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                        if attempt < max_retries - 1:
                            continue
                        else:
                            print(f"❌ Token rate limit exceeded after {max_retries} attempts.")
                            raise
                    else:
                        wait_time = min(2 ** attempt, 10)
                        time.sleep(wait_time)
                        if attempt < max_retries - 1:
                            continue
                
                if attempt < max_retries - 1:
                    time.sleep(min(2 ** attempt, 10))
                    continue
                print(f"Error: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]
    
    def _extract_with_standard_api(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using standard API (fallback)"""
        # Process reports individually or in groups
        # This is the original implementation
        reports_text = "\n\n---REPORT SEPARATOR---\n\n".join(
            [f"REPORT_ID: {r['id']}\n{r['text']}" for r in reports_batch]
        )
        
        user_prompt = f"""Extract features from these {len(reports_batch)} radiology reports.
Each report is separated by "---REPORT SEPARATOR---".

**Instructions for each report:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

{reports_text}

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

Return ONLY a valid JSON array with {len(reports_batch)} elements."""

        for attempt in range(max_retries):
            try:
                message = self.client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    temperature=0.0,
                    system=self.system_prompt + "\n\nIMPORTANT: Return a JSON array with one object per report, in the same order as provided.",
                    messages=[{"role": "user", "content": user_prompt}]
                )
                
                content = message.content[0].text
                # Extract JSON from response (may have markdown code blocks)
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                result = json.loads(content)
                
                if isinstance(result, list):
                    features_list = result
                elif isinstance(result, dict) and "reports" in result:
                    features_list = result["reports"]
                elif isinstance(result, dict):
                    features_list = [result.get(str(i), self._default_features()) for i in range(len(reports_batch))]
                else:
                    features_list = [self._default_features()] * len(reports_batch)
                
                if len(features_list) != len(reports_batch):
                    while len(features_list) < len(reports_batch):
                        features_list.append(self._default_features())
                    features_list = features_list[:len(reports_batch)]
                
                for i, (report, features) in enumerate(zip(reports_batch, features_list)):
                    features['id'] = report['id']
                
                return features_list
                
            except Exception as e:
                error_str = str(e)
                if "404" in error_str or "not_found" in error_str.lower():
                    print(f"\n❌ Model not found: {self.model}")
                    raise ValueError(f"Model {self.model} not found.")
                
                if attempt < max_retries - 1:
                    time.sleep(min(2 ** attempt, 10))
                    continue
                print(f"Error: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]


class GoogleGeminiExtractor(BaseLLMExtractor):
    """Google Gemini extractor - Free tier available, good rate limits"""
    
    def __init__(self, api_key: str = None, model: str = "gemini-3-flash-preview", max_workers: int = 10, batch_size: int = 5):
        super().__init__(max_workers, batch_size)
        try:
            from google import genai
        except ImportError:
            raise ImportError("google-genai package not installed. Run: pip install google-genai")
        
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Google API key not provided. Set GOOGLE_API_KEY or GEMINI_API_KEY env var.")
        
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = model
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using Google Gemini API"""
        if not reports_batch:
            return []
        
        reports_text = "\n\n---REPORT SEPARATOR---\n\n".join(
            [f"REPORT_ID: {r['id']}\n{r['text']}" for r in reports_batch]
        )
        
        prompt = f"""{self.system_prompt}

Extract features from these {len(reports_batch)} radiology reports.
Each report is separated by "---REPORT SEPARATOR---".

**Instructions for each report:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

{reports_text}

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
                # Use the new google-genai API format
                from google.genai import types
                
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                    )
                )
                
                content = response.text
                result = json.loads(content)
                
                if isinstance(result, list):
                    features_list = result
                elif isinstance(result, dict) and "reports" in result:
                    features_list = result["reports"]
                elif isinstance(result, dict):
                    features_list = [result.get(str(i), self._default_features()) for i in range(len(reports_batch))]
                else:
                    features_list = [self._default_features()] * len(reports_batch)
                
                if len(features_list) != len(reports_batch):
                    while len(features_list) < len(reports_batch):
                        features_list.append(self._default_features())
                    features_list = features_list[:len(reports_batch)]
                
                for i, (report, features) in enumerate(zip(reports_batch, features_list)):
                    features['id'] = report['id']
                
                return features_list
                
            except Exception as e:
                error_str = str(e)
                
                # Handle Gemini rate limits (429 errors)
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    # Try to extract retry delay from error message
                    import re
                    retry_match = re.search(r'retryDelay.*?(\d+(?:\.\d+)?)s', error_str, re.IGNORECASE)
                    if retry_match:
                        wait_time = float(retry_match.group(1)) + 2  # Add 2s buffer
                        print(f"⚠️  Rate limit exceeded. Waiting {wait_time:.1f}s (as suggested by API)...")
                        time.sleep(wait_time)
                    else:
                        # Default wait based on attempt
                        wait_time = min(60 + (attempt * 10), 120)  # 60s, 70s, 80s...
                        print(f"⚠️  Rate limit exceeded. Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                    
                    if attempt < max_retries - 1:
                        continue
                    else:
                        print(f"❌ Rate limit exceeded after {max_retries} attempts.")
                        print(f"   For Gemini free tier: limit is 5 requests/minute")
                        print(f"   Try: --max-workers 1 --no-parallel --batch-reports 3 (sequential processing)")
                        return [self._default_features() for _ in reports_batch]
                
                if attempt < max_retries - 1:
                    time.sleep(min(2 ** attempt, 10))
                    continue
                print(f"Error: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]


class GroqExtractor(BaseLLMExtractor):
    """Groq extractor - Very fast, good rate limits, supports open models"""
    
    def __init__(self, api_key: str = None, model: str = "llama-3.1-8b-instant", max_workers: int = 10, batch_size: int = 5):
        super().__init__(max_workers, batch_size)
        try:
            from groq import Groq
        except ImportError:
            raise ImportError("groq package not installed. Run: pip install groq")
        
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("Groq API key not provided. Set GROQ_API_KEY env var.")
        
        self.client = Groq(api_key=self.api_key)
        self.model = model
    
    def extract_features_batch(self, reports_batch: List[Dict[str, str]], max_retries: int = 3) -> List[Dict[str, Any]]:
        """Extract features using Groq API"""
        if not reports_batch:
            return []
        
        reports_text = "\n\n---REPORT SEPARATOR---\n\n".join(
            [f"REPORT_ID: {r['id']}\n{r['text']}" for r in reports_batch]
        )
        
        user_prompt = f"""Extract features from these {len(reports_batch)} radiology reports.
Each report is separated by "---REPORT SEPARATOR---".

**Instructions for each report:**
- Be thorough: Extract ALL pulmonary nodules mentioned, even if small (<6mm)
- Check both FINDINGS and IMPRESSION sections
- Look for variations: "nodule", "mass" (if pulmonary), "opacity" (if nodular), "lesion", "nodular density"
- Convert all sizes to mm (1 cm = 10 mm)
- Extract the LARGEST size if multiple sizes are mentioned
- Check clinical history for malignancy context

{reports_text}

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

Return ONLY a valid JSON array with {len(reports_batch)} elements."""

        for attempt in range(max_retries):
            try:
                chat_completion = self.client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": self.system_prompt + "\n\nIMPORTANT: Return a JSON array with one object per report, in the same order as provided."},
                        {"role": "user", "content": user_prompt}
                    ],
                    model=self.model,
                    temperature=0.0,
                    response_format={"type": "json_object"}
                )
                
                content = chat_completion.choices[0].message.content
                result = json.loads(content)
                
                if isinstance(result, list):
                    features_list = result
                elif isinstance(result, dict) and "reports" in result:
                    features_list = result["reports"]
                elif isinstance(result, dict):
                    features_list = [result.get(str(i), self._default_features()) for i in range(len(reports_batch))]
                else:
                    features_list = [self._default_features()] * len(reports_batch)
                
                if len(features_list) != len(reports_batch):
                    while len(features_list) < len(reports_batch):
                        features_list.append(self._default_features())
                    features_list = features_list[:len(reports_batch)]
                
                for i, (report, features) in enumerate(zip(reports_batch, features_list)):
                    features['id'] = report['id']
                
                return features_list
                
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(min(2 ** attempt, 10))
                    continue
                print(f"Error: {e}")
                return [self._default_features() for _ in reports_batch]
        
        return [self._default_features() for _ in reports_batch]


# Factory function to create extractor based on provider
def create_extractor(provider: str = "openai", **kwargs) -> BaseLLMExtractor:
    """
    Create an LLM extractor based on provider name.
    
    Args:
        provider: Provider name - "openai", "anthropic", "google", "groq"
        **kwargs: Additional arguments passed to extractor constructor
        
    Returns:
        LLM extractor instance
    """
    provider = provider.lower()
    
    if provider == "openai":
        return OpenAIExtractor(**kwargs)
    elif provider == "anthropic" or provider == "claude":
        # Batch API disabled by default (has auth/rate limit issues)
        # Use standard API with batching instead (more reliable)
        if "use_batch_api" not in kwargs:
            kwargs["use_batch_api"] = False
        return AnthropicExtractor(**kwargs)
    elif provider == "google" or provider == "gemini":
        return GoogleGeminiExtractor(**kwargs)
    elif provider == "groq":
        return GroqExtractor(**kwargs)
    else:
        raise ValueError(f"Unknown provider: {provider}. Choose from: openai, anthropic, google, groq")
