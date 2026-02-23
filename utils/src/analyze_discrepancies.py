"""Analyze discrepancies between our model and ChatGPT predictions"""
import json
from pathlib import Path
from collections import defaultdict

def analyze_discrepancies(chatgpt_predictions_file=None):
    """
    Analyze discrepancies between our predictions and ChatGPT's.
    
    If chatgpt_predictions_file is provided, load it and do detailed comparison.
    Otherwise, provide analysis based on summary statistics.
    """
    project_root = Path(__file__).parent.parent.parent
    
    # Load our predictions
    our_predictions = {}
    with open(project_root / "predictions.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                our_predictions[pred['id']] = pred
    
    our_positives = {id: p for id, p in our_predictions.items() if p['prediction'] == 1}
    
    print("="*70)
    print("Discrepancy Analysis")
    print("="*70)
    
    print(f"\nOur Model:")
    print(f"  Positive: {len(our_positives)} (0.96%)")
    
    print(f"\nChatGPT:")
    print(f"  Positive: 3,687 (7.6%)")
    
    print(f"\n📊 Gap Analysis:")
    print(f"  ChatGPT found {3687 - len(our_positives)} more positives")
    print(f"  That's {3687/len(our_positives):.1f}x more than our model")
    
    if chatgpt_predictions_file and Path(chatgpt_predictions_file).exists():
        # Load ChatGPT predictions
        chatgpt_predictions = {}
        with open(chatgpt_predictions_file, 'r') as f:
            for line in f:
                if line.strip():
                    pred = json.loads(line)
                    chatgpt_predictions[pred['id']] = pred
        
        chatgpt_positives = {id: p for id, p in chatgpt_predictions.items() if p['prediction'] == 1}
        
        # Find discrepancies
        chatgpt_only = set(chatgpt_positives.keys()) - set(our_positives.keys())
        our_only = set(our_positives.keys()) - set(chatgpt_positives.keys())
        both_positive = set(our_positives.keys()) & set(chatgpt_positives.keys())
        
        print(f"\n🔍 Detailed Comparison:")
        print(f"  Both positive: {len(both_positive)}")
        print(f"  ChatGPT only: {len(chatgpt_only)}")
        print(f"  Our model only: {len(our_only)}")
        
        # Analyze ChatGPT-only positives
        if chatgpt_only:
            print(f"\n📋 ChatGPT-Only Positives (cases we missed):")
            print(f"  Count: {len(chatgpt_only)}")
            sample_ids = list(chatgpt_only)[:10]
            print(f"  Sample IDs: {sample_ids[:5]}")
            
            # Save for review
            review_file = project_root / "chatgpt_only_positives.json"
            review_data = []
            reports = {}
            with open(project_root / "data" / "reports.jsonl", 'r') as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        reports[r['id']] = r
            
            for id in list(chatgpt_only)[:100]:  # First 100 for review
                if id in reports:
                    review_data.append({
                        'id': id,
                        'text': reports[id]['text'],
                        'chatgpt_prediction': chatgpt_predictions[id]['prediction'],
                        'chatgpt_confidence': chatgpt_predictions[id].get('confidence', 0.5),
                        'our_prediction': our_predictions[id]['prediction'],
                        'our_confidence': our_predictions[id]['confidence']
                    })
            
            with open(review_file, 'w') as f:
                json.dump(review_data, f, indent=2)
            
            print(f"  ✅ Saved {len(review_data)} cases to {review_file} for review")
        
        # Analyze our-only positives
        if our_only:
            print(f"\n📋 Our Model-Only Positives (cases ChatGPT missed):")
            print(f"  Count: {len(our_only)}")
            print(f"  These might be false positives or ChatGPT missed them")
    
    else:
        print(f"\n💡 To get detailed comparison:")
        print(f"  1. Ask ChatGPT to export predictions.jsonl")
        print(f"  2. Run: python3 analyze_discrepancies.py <chatgpt_predictions.jsonl>")
        print(f"\n   Or manually review cases where ChatGPT says positive:")
        print(f"  - Focus on the {3687 - len(our_positives)} cases ChatGPT found")
        print(f"  - Check if they're valid positives we're missing")
    
    print(f"\n🎯 Recommendations:")
    print(f"  1. Review ChatGPT's positive cases - are they valid?")
    print(f"  2. If valid, our model needs to be less conservative")
    print(f"  3. If invalid, ChatGPT is overcounting (keep our approach)")
    print(f"  4. Target: 2-4% positive rate (between our 0.96% and ChatGPT's 7.6%)")

if __name__ == "__main__":
    import sys
    chatgpt_file = sys.argv[1] if len(sys.argv) > 1 else None
    analyze_discrepancies(chatgpt_file)
