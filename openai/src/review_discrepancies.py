"""Review and analyze prediction discrepancies"""
import json
from pathlib import Path
from collections import defaultdict

def review_discrepancies(chatgpt_file, num_samples=50):
    """Review discrepancies between our model and ChatGPT"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load predictions
    our_preds = {}
    with open(project_root / "predictions.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                p = json.loads(line)
                our_preds[p['id']] = p
    
    chatgpt_preds = {}
    with open(chatgpt_file, 'r') as f:
        for line in f:
            if line.strip():
                p = json.loads(line)
                chatgpt_preds[p['id']] = p
    
    # Load reports
    reports = {}
    with open(project_root / "data" / "reports.jsonl", 'r') as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                reports[r['id']] = r
    
    # Find discrepancies
    our_pos = {id for id, p in our_preds.items() if p['prediction'] == 1}
    chatgpt_pos = {id for id, p in chatgpt_preds.items() if p['prediction'] == 1}
    
    chatgpt_only = chatgpt_pos - our_pos
    our_only = our_pos - chatgpt_pos
    both_pos = our_pos & chatgpt_pos
    
    print("="*70)
    print("Discrepancy Review")
    print("="*70)
    print(f"\nAgreement: {len(both_pos)} cases both positive")
    print(f"ChatGPT only: {len(chatgpt_only)} cases")
    print(f"Our model only: {len(our_only)} cases")
    
    # Create review files
    print(f"\n📝 Creating review files...")
    
    # ChatGPT-only positives (most important - cases we might be missing)
    chatgpt_only_review = []
    for id in list(chatgpt_only)[:num_samples]:
        if id in reports:
            chatgpt_only_review.append({
                'id': id,
                'text': reports[id]['text'],
                'our_prediction': our_preds[id]['prediction'],
                'our_confidence': our_preds[id]['confidence'],
                'chatgpt_prediction': chatgpt_preds[id]['prediction'],
                'chatgpt_confidence': chatgpt_preds[id].get('confidence', 0.5)
            })
    
    with open(project_root / "chatgpt_only_positives_review.json", 'w') as f:
        json.dump(chatgpt_only_review, f, indent=2)
    
    print(f"✅ Saved {len(chatgpt_only_review)} ChatGPT-only cases to review")
    print(f"   File: chatgpt_only_positives_review.json")
    
    # Our-only positives
    our_only_review = []
    for id in list(our_only)[:num_samples]:
        if id in reports:
            our_only_review.append({
                'id': id,
                'text': reports[id]['text'],
                'our_prediction': our_preds[id]['prediction'],
                'our_confidence': our_preds[id]['confidence'],
                'chatgpt_prediction': chatgpt_preds[id]['prediction'],
                'chatgpt_confidence': chatgpt_preds[id].get('confidence', 0.5)
            })
    
    with open(project_root / "our_only_positives_review.json", 'w') as f:
        json.dump(our_only_review, f, indent=2)
    
    print(f"✅ Saved {len(our_only_review)} our-only cases to review")
    print(f"   File: our_only_positives_review.json")
    
    # Statistics
    print(f"\n📊 Statistics:")
    print(f"  ChatGPT positives: {len(chatgpt_pos)} ({100*len(chatgpt_pos)/len(chatgpt_preds):.2f}%)")
    print(f"  Our positives: {len(our_pos)} ({100*len(our_pos)/len(our_preds):.2f}%)")
    print(f"  Agreement: {len(both_pos)} ({100*len(both_pos)/len(our_pos):.1f}% of our positives)")
    
    print(f"\n💡 Next Steps:")
    print(f"  1. Review chatgpt_only_positives_review.json")
    print(f"     - Are these valid positives we're missing?")
    print(f"     - If yes, our model needs adjustment")
    print(f"  2. Review our_only_positives_review.json")
    print(f"     - Are these valid positives ChatGPT missed?")
    print(f"     - If yes, ChatGPT is missing some cases")
    print(f"  3. Target: Find balance around 2-4% prevalence")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 review_discrepancies.py <chatgpt_predictions.jsonl> [num_samples]")
        sys.exit(1)
    
    chatgpt_file = sys.argv[1]
    num_samples = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    review_discrepancies(chatgpt_file, num_samples)
