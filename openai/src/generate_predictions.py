"""Generate predictions.jsonl from trained model and features"""
import json
import sys
from pathlib import Path
import numpy as np

# Add utils to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "utils" / "src"))

from ml_classifier import NoduleClassifier
from data_loader import load_reports, save_predictions

def main():
    # Paths - adjust for new structure
    project_root = Path(__file__).parent.parent.parent
    train_features_path = project_root / "features" / "train_features.json"
    val_features_path = project_root / "features" / "val_features.json"
    model_path = project_root / "models" / "nodule_classifier.pkl"
    reports_path = project_root / "data" / "reports.jsonl"
    output_path = project_root / "predictions.jsonl"
    
    print("="*70)
    print("Generating Predictions")
    print("="*70)
    
    # Load reports
    print(f"\n[1/4] Loading reports from {reports_path}...")
    reports = load_reports(str(reports_path))
    print(f"Loaded {len(reports)} reports")
    
    # Load features
    print(f"\n[2/4] Loading features...")
    with open(train_features_path, 'r') as f:
        train_features = json.load(f)
    print(f"Loaded {len(train_features)} training features")
    
    with open(val_features_path, 'r') as f:
        val_features = json.load(f)
    print(f"Loaded {len(val_features)} validation features")
    
    # Combine features (they should cover all reports)
    all_features = train_features + val_features
    print(f"Total features: {len(all_features)}")
    
    # Create a mapping from report ID to features
    features_dict = {f['id']: f for f in all_features}
    
    # Ensure we have features for all reports (in order)
    ordered_features = []
    missing_ids = []
    for report in reports:
        if report['id'] in features_dict:
            ordered_features.append(features_dict[report['id']])
        else:
            missing_ids.append(report['id'])
            # Create default features for missing reports
            default_feat = {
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
                "multiple_nodules": None,
                "id": report['id']
            }
            ordered_features.append(default_feat)
    
    if missing_ids:
        print(f"⚠️  Warning: {len(missing_ids)} reports missing features (using defaults)")
    
    # Load model
    print(f"\n[3/4] Loading trained model from {model_path}...")
    classifier = NoduleClassifier()
    classifier.load(str(model_path))
    print("Model loaded successfully")
    
    # Generate predictions
    print(f"\n[4/4] Generating predictions...")
    predictions_array, confidence_array = classifier.predict(ordered_features)
    
    # Create predictions list
    predictions = []
    for i, report in enumerate(reports):
        predictions.append({
            "id": report['id'],
            "prediction": int(predictions_array[i]),
            "confidence": float(confidence_array[i])
        })
    
    # Save predictions
    save_predictions(predictions, str(output_path))
    print(f"\n✅ Predictions saved to {output_path}")
    print(f"   Total predictions: {len(predictions)}")
    print(f"   Positive predictions: {np.sum(predictions_array)} ({100*np.mean(predictions_array):.2f}%)")
    print(f"   Negative predictions: {len(predictions) - np.sum(predictions_array)} ({100*(1-np.mean(predictions_array)):.2f}%)")
    
    # Show some statistics
    print(f"\n📊 Prediction Statistics:")
    print(f"   Mean confidence: {np.mean(confidence_array):.3f}")
    print(f"   Min confidence: {np.min(confidence_array):.3f}")
    print(f"   Max confidence: {np.max(confidence_array):.3f}")
    
    print("\n" + "="*70)
    print("✅ Complete! Predictions saved to predictions.jsonl")
    print("="*70)

if __name__ == "__main__":
    main()
