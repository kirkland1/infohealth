"""Compare our predictions with ChatGPT's predictions"""
import json
from pathlib import Path
from collections import defaultdict

def compare_predictions():
    """Compare our model predictions with ChatGPT's predictions"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load reports to get IDs in order
    print("Loading reports...")
    reports = []
    with open(project_root / "data" / "reports.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                reports.append(json.loads(line))
    
    print(f"Loaded {len(reports)} reports")
    
    # Load our predictions
    print("Loading our predictions...")
    our_predictions = {}
    with open(project_root / "predictions.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                our_predictions[pred['id']] = pred
    
    # Load ChatGPT predictions (they're in order but missing IDs)
    print("Loading ChatGPT predictions...")
    with open(project_root / "chatgpt_output" / "pulmonary_nodule_classification.json", 'r') as f:
        chatgpt_data = json.load(f)
    
    print(f"ChatGPT predictions: {len(chatgpt_data)}")
    
    # Map ChatGPT predictions to report IDs by index
    chatgpt_predictions = {}
    for i, chatgpt_pred in enumerate(chatgpt_data):
        if i < len(reports):
            report_id = reports[i]['id']
            chatgpt_predictions[report_id] = {
                'prediction': chatgpt_pred['classification'],
                'confidence': chatgpt_pred['confidence'],
                'reasoning': chatgpt_pred.get('reasoning', '')
            }
    
    print("="*70)
    print("Prediction Comparison")
    print("="*70)
    
    # Statistics
    our_positives = {id: p for id, p in our_predictions.items() if p['prediction'] == 1}
    chatgpt_positives = {id: p for id, p in chatgpt_predictions.items() if p['prediction'] == 1}
    
    print(f"\nOur Model:")
    print(f"  Positive: {len(our_positives)} ({100*len(our_positives)/len(our_predictions):.2f}%)")
    print(f"  Negative: {len(our_predictions) - len(our_positives)}")
    
    print(f"\nChatGPT:")
    print(f"  Positive: {len(chatgpt_positives)} ({100*len(chatgpt_positives)/len(chatgpt_predictions):.2f}%)")
    print(f"  Negative: {len(chatgpt_predictions) - len(chatgpt_positives)}")
    
    # Find discrepancies
    both_positive = set(our_positives.keys()) & set(chatgpt_positives.keys())
    chatgpt_only = set(chatgpt_positives.keys()) - set(our_positives.keys())
    our_only = set(our_positives.keys()) - set(chatgpt_positives.keys())
    
    print(f"\n📊 Agreement Analysis:")
    print(f"  Both positive: {len(both_positive)} ({100*len(both_positive)/len(our_positives):.1f}% of our positives)")
    print(f"  ChatGPT only: {len(chatgpt_only)} (cases ChatGPT found but we didn't)")
    print(f"  Our model only: {len(our_only)} (cases we found but ChatGPT didn't)")
    
    # Analyze ChatGPT-only positives
    print(f"\n🔍 Analyzing ChatGPT-only positives...")
    
    # Sample for review
    import random
    random.seed(42)
    sample_chatgpt_only = list(chatgpt_only)[:100]
    
    # Create report ID to text mapping
    reports_dict = {r['id']: r for r in reports}
    
    review_data = []
    for report_id in sample_chatgpt_only:
        if report_id in reports_dict and report_id in our_predictions:
            review_data.append({
                'id': report_id,
                'text': reports_dict[report_id]['text'],
                'our_prediction': our_predictions[report_id]['prediction'],
                'our_confidence': our_predictions[report_id]['confidence'],
                'chatgpt_prediction': chatgpt_predictions[report_id]['prediction'],
                'chatgpt_confidence': chatgpt_predictions[report_id]['confidence'],
                'chatgpt_reasoning': chatgpt_predictions[report_id]['reasoning']
            })
    
    # Save review file
    review_file = project_root / "chatgpt_only_positives_review.json"
    with open(review_file, 'w') as f:
        json.dump(review_data, f, indent=2)
    
    print(f"✅ Saved {len(review_data)} ChatGPT-only cases for review")
    print(f"   File: {review_file}")
    
    # Analyze reasoning patterns
    print(f"\n📋 ChatGPT Reasoning Patterns (for positives):")
    reasoning_counts = defaultdict(int)
    for id in list(chatgpt_positives.keys())[:1000]:  # Sample first 1000
        reasoning = chatgpt_predictions[id]['reasoning']
        # Extract key phrases
        if "nodule" in reasoning.lower() and "6" in reasoning:
            reasoning_counts["nodule_6mm"] += 1
        if "stability" in reasoning.lower():
            reasoning_counts["stability_mentioned"] += 1
        if "malignancy" in reasoning.lower():
            reasoning_counts["malignancy_context"] += 1
    
    for pattern, count in sorted(reasoning_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  {pattern}: {count}")
    
    # Create comparison summary
    summary = {
        'our_model': {
            'total': len(our_predictions),
            'positive': len(our_positives),
            'prevalence': 100*len(our_positives)/len(our_predictions)
        },
        'chatgpt': {
            'total': len(chatgpt_predictions),
            'positive': len(chatgpt_positives),
            'prevalence': 100*len(chatgpt_positives)/len(chatgpt_predictions)
        },
        'agreement': {
            'both_positive': len(both_positive),
            'chatgpt_only': len(chatgpt_only),
            'our_only': len(our_only),
            'agreement_rate': 100*(len(both_positive) + (len(our_predictions) - len(chatgpt_only) - len(our_only))) / len(our_predictions)
        }
    }
    
    summary_file = project_root / "prediction_comparison_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n✅ Saved comparison summary to {summary_file}")
    
    print(f"\n💡 Key Insights:")
    print(f"  1. ChatGPT found {len(chatgpt_only)} cases we missed")
    print(f"  2. We found {len(our_only)} cases ChatGPT missed")
    print(f"  3. Agreement on positives: {len(both_positive)}/{len(our_positives)} ({100*len(both_positive)/len(our_positives):.1f}%)")
    print(f"  4. Review chatgpt_only_positives_review.json to see what we're missing")
    
    return summary

if __name__ == "__main__":
    compare_predictions()
