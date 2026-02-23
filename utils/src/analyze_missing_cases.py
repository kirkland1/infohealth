"""Analyze why our model is missing cases that ChatGPT found"""
import json
from pathlib import Path
from collections import defaultdict

def analyze_missing_cases():
    """Analyze ChatGPT-only positives to understand what we're missing"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load reports
    print("Loading reports...")
    reports = []
    with open(project_root / "data" / "reports.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                reports.append(json.loads(line))
    reports_dict = {r['id']: r for r in reports}
    
    # Load our predictions
    our_predictions = {}
    with open(project_root / "predictions.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                our_predictions[pred['id']] = pred
    
    # Load ChatGPT predictions
    with open(project_root / "chatgpt_output" / "pulmonary_nodule_classification.json", 'r') as f:
        chatgpt_data = json.load(f)
    
    # Map ChatGPT predictions to report IDs
    chatgpt_predictions = {}
    for i, chatgpt_pred in enumerate(chatgpt_data):
        if i < len(reports):
            report_id = reports[i]['id']
            chatgpt_predictions[report_id] = chatgpt_pred
    
    # Find ChatGPT-only positives
    our_positives = {id: p for id, p in our_predictions.items() if p['prediction'] == 1}
    chatgpt_positives = {id: p for id, p in chatgpt_predictions.items() if p['classification'] == 1}
    chatgpt_only = set(chatgpt_positives.keys()) - set(our_positives.keys())
    
    print(f"ChatGPT-only positives: {len(chatgpt_only)}")
    
    # Load extracted features to see what our LLM extracted
    print("Loading extracted features...")
    train_features = []
    val_features = []
    
    try:
        with open(project_root / "features" / "train_features.json", 'r') as f:
            train_features = json.load(f)
    except:
        pass
    
    try:
        with open(project_root / "features" / "val_features.json", 'r') as f:
            val_features = json.load(f)
    except:
        pass
    
    all_features = {f['id']: f for f in train_features + val_features}
    
    # Analyze ChatGPT reasoning patterns
    print("\n" + "="*70)
    print("ChatGPT Reasoning Analysis")
    print("="*70)
    
    reasoning_patterns = defaultdict(int)
    keyword_analysis = defaultdict(int)
    
    sample_size = min(500, len(chatgpt_only))
    sample_ids = list(chatgpt_only)[:sample_size]
    
    for report_id in sample_ids:
        if report_id in chatgpt_predictions:
            reasoning = chatgpt_predictions[report_id].get('reasoning', '').lower()
            
            # Pattern analysis
            if 'nodule' in reasoning and '6' in reasoning:
                reasoning_patterns['nodule_6mm_mentioned'] += 1
            if 'stability' in reasoning:
                reasoning_patterns['stability_mentioned'] += 1
            if 'malignancy' in reasoning:
                reasoning_patterns['malignancy_context'] += 1
            if 'benign' in reasoning:
                reasoning_patterns['benign_features'] += 1
            if 'screening' in reasoning:
                reasoning_patterns['screening_exam'] += 1
            
            # Check what our LLM extracted
            if report_id in all_features:
                features = all_features[report_id]
                
                # Check key features
                if features.get('nodule_present'):
                    keyword_analysis['our_llm_found_nodule'] += 1
                if features.get('size_6mm_or_larger'):
                    keyword_analysis['our_llm_found_size_6mm'] += 1
                if features.get('stability_mentioned'):
                    keyword_analysis['our_llm_found_stability'] += 1
                if features.get('known_malignancy'):
                    keyword_analysis['our_llm_found_malignancy'] += 1
                if features.get('max_size_mm') and features.get('max_size_mm') >= 6:
                    keyword_analysis['our_llm_found_max_size_6mm'] += 1
    
    print("\nChatGPT Reasoning Patterns:")
    for pattern, count in sorted(reasoning_patterns.items(), key=lambda x: -x[1]):
        print(f"  {pattern}: {count}/{sample_size} ({100*count/sample_size:.1f}%)")
    
    print("\nOur LLM Feature Extraction (for ChatGPT-only cases):")
    for pattern, count in sorted(keyword_analysis.items(), key=lambda x: -x[1]):
        print(f"  {pattern}: {count}/{sample_size} ({100*count/sample_size:.1f}%)")
    
    # Detailed case analysis
    print("\n" + "="*70)
    print("Detailed Case Analysis (Top 10)")
    print("="*70)
    
    detailed_cases = []
    for report_id in sample_ids[:10]:
        if report_id in reports_dict and report_id in chatgpt_predictions:
            case = {
                'id': report_id,
                'text': reports_dict[report_id]['text'],
                'chatgpt_reasoning': chatgpt_predictions[report_id].get('reasoning', ''),
                'chatgpt_confidence': chatgpt_predictions[report_id].get('confidence', 0),
                'our_prediction': our_predictions.get(report_id, {}).get('prediction', -1),
                'our_confidence': our_predictions.get(report_id, {}).get('confidence', 0),
                'our_features': all_features.get(report_id, {})
            }
            detailed_cases.append(case)
    
    # Save detailed analysis
    analysis_file = project_root / "detailed_missing_cases_analysis.json"
    with open(analysis_file, 'w') as f:
        json.dump({
            'summary': {
                'chatgpt_only_count': len(chatgpt_only),
                'sample_analyzed': sample_size,
                'reasoning_patterns': dict(reasoning_patterns),
                'our_llm_features': dict(keyword_analysis)
            },
            'detailed_cases': detailed_cases
        }, f, indent=2)
    
    print(f"\n✅ Saved detailed analysis to {analysis_file}")
    
    # Print insights
    print("\n" + "="*70)
    print("Key Insights")
    print("="*70)
    
    if keyword_analysis.get('our_llm_found_nodule', 0) > 0:
        nodule_found_pct = 100 * keyword_analysis['our_llm_found_nodule'] / sample_size
        print(f"\n1. Our LLM found nodules in {nodule_found_pct:.1f}% of ChatGPT-only cases")
        print("   → This suggests our ML classifier may be too conservative")
    
    if keyword_analysis.get('our_llm_found_size_6mm', 0) > 0:
        size_found_pct = 100 * keyword_analysis['our_llm_found_size_6mm'] / sample_size
        print(f"\n2. Our LLM found size >=6mm in {size_found_pct:.1f}% of ChatGPT-only cases")
        print("   → Size extraction may be working, but classification rules may be too strict")
    
    if keyword_analysis.get('our_llm_found_malignancy', 0) > 0:
        malignancy_pct = 100 * keyword_analysis['our_llm_found_malignancy'] / sample_size
        print(f"\n3. Our LLM flagged malignancy in {malignancy_pct:.1f}% of ChatGPT-only cases")
        print("   → ChatGPT may be less strict about malignancy exclusions")
    
    print("\n💡 Recommendations:")
    print("   1. Review detailed_missing_cases_analysis.json to see specific cases")
    print("   2. Check if our classification rules are too strict")
    print("   3. Consider if ChatGPT is overcounting (7.6% vs expected 4%)")
    print("   4. Manual review of sample cases to determine ground truth")

if __name__ == "__main__":
    analyze_missing_cases()
