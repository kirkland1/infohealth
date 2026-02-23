"""Create sample reports for LLM validation"""
import json
import random
from pathlib import Path

def create_validation_samples(num_samples=20, output_file="validation_samples.json"):
    """Create a sample of reports for LLM validation"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load reports and predictions
    reports_path = project_root / "data" / "reports.jsonl"
    predictions_path = project_root / "predictions.jsonl"
    
    print("Loading reports and predictions...")
    reports = []
    with open(reports_path, 'r') as f:
        for line in f:
            if line.strip():
                reports.append(json.loads(line))
    
    predictions = {}
    with open(predictions_path, 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                predictions[pred['id']] = pred
    
    # Separate positive and negative predictions
    positive_reports = []
    negative_reports = []
    
    for report in reports:
        report_id = report['id']
        if report_id in predictions:
            pred = predictions[report_id]
            report_with_pred = {
                'id': report_id,
                'text': report['text'],
                'our_prediction': pred['prediction'],
                'our_confidence': pred['confidence']
            }
            if pred['prediction'] == 1:
                positive_reports.append(report_with_pred)
            else:
                negative_reports.append(report_with_pred)
    
    print(f"Found {len(positive_reports)} positive predictions")
    print(f"Found {len(negative_reports)} negative predictions")
    
    # Sample reports
    random.seed(42)
    num_pos = min(num_samples // 2, len(positive_reports))
    num_neg = num_samples - num_pos
    
    sample_pos = random.sample(positive_reports, num_pos)
    sample_neg = random.sample(negative_reports, num_neg)
    
    samples = sample_pos + sample_neg
    random.shuffle(samples)
    
    # Save samples
    output_path = project_root / output_file
    with open(output_path, 'w') as f:
        json.dump(samples, f, indent=2)
    
    print(f"\n✅ Created {len(samples)} validation samples")
    print(f"   Positive: {num_pos}")
    print(f"   Negative: {num_neg}")
    print(f"   Saved to: {output_path}")
    
    return samples

if __name__ == "__main__":
    create_validation_samples(num_samples=30)
