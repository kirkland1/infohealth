"""Compare our model predictions with ChatGPT's predictions"""
import json
from pathlib import Path
from collections import defaultdict

def analyze_discrepancy():
    """Analyze the discrepancy between our model and ChatGPT"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load our predictions
    our_predictions = {}
    with open(project_root / "predictions.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                our_predictions[pred['id']] = pred
    
    print("="*70)
    print("Prediction Comparison Analysis")
    print("="*70)
    
    print(f"\nOur Model:")
    print(f"  Total predictions: {len(our_predictions)}")
    our_positives = sum(1 for p in our_predictions.values() if p['prediction'] == 1)
    print(f"  Positive: {our_positives} ({100*our_positives/len(our_predictions):.2f}%)")
    print(f"  Negative: {len(our_predictions) - our_positives} ({100*(len(our_predictions)-our_positives)/len(our_predictions):.2f}%)")
    
    print(f"\nChatGPT (from your results):")
    print(f"  Total predictions: 48,531")
    chatgpt_positives = 3687
    print(f"  Positive: {chatgpt_positives} (7.6%)")
    print(f"  Negative: 44,844 (92.4%)")
    
    print(f"\n📊 Discrepancy Analysis:")
    print(f"  Difference: {chatgpt_positives - our_positives} more positives in ChatGPT")
    print(f"  Ratio: ChatGPT found {chatgpt_positives/our_positives:.1f}x more positives")
    
    # Analyze our positive predictions
    print(f"\n📈 Our Model Positive Predictions Analysis:")
    our_pos_list = [p for p in our_predictions.values() if p['prediction'] == 1]
    confidences = [p['confidence'] for p in our_pos_list]
    
    if confidences:
        print(f"  Mean confidence: {sum(confidences)/len(confidences):.3f}")
        print(f"  Min confidence: {min(confidences):.3f}")
        print(f"  Max confidence: {max(confidences):.3f}")
        print(f"  High confidence (>0.5): {sum(1 for c in confidences if c > 0.5)}")
        print(f"  Low confidence (<=0.5): {sum(1 for c in confidences if c <= 0.5)}")
    
    # Sample some positive cases for review
    print(f"\n🔍 Sample Positive Cases (for manual review):")
    import random
    random.seed(42)
    sample_pos = random.sample(our_pos_list, min(5, len(our_pos_list)))
    
    for i, pred in enumerate(sample_pos, 1):
        print(f"\n  Case {i}:")
        print(f"    ID: {pred['id']}")
        print(f"    Confidence: {pred['confidence']:.3f}")
    
    print(f"\n💡 Recommendations:")
    print(f"  1. Review ChatGPT's 3,687 positives - are they correct?")
    print(f"  2. Check if our model is too conservative (missing true positives)")
    print(f"  3. Compare specific cases where ChatGPT says positive but we say negative")
    print(f"  4. Expected prevalence is ~4% - ChatGPT's 7.6% might be overcounting")
    print(f"  5. Our 0.96% might be undercounting - need to find the right balance")
    
    # Create comparison file
    print(f"\n📝 Creating comparison file...")
    comparison_data = {
        'our_model': {
            'total': len(our_predictions),
            'positive': our_positives,
            'negative': len(our_predictions) - our_positives,
            'prevalence': 100*our_positives/len(our_predictions)
        },
        'chatgpt': {
            'total': 48531,
            'positive': 3687,
            'negative': 44844,
            'prevalence': 7.6
        },
        'expected': {
            'prevalence': 4.0
        },
        'discrepancy': {
            'difference': chatgpt_positives - our_positives,
            'ratio': chatgpt_positives/our_positives if our_positives > 0 else 0
        }
    }
    
    with open(project_root / "prediction_comparison.json", 'w') as f:
        json.dump(comparison_data, f, indent=2)
    
    print(f"✅ Saved comparison to prediction_comparison.json")
    
    return comparison_data

if __name__ == "__main__":
    analyze_discrepancy()
