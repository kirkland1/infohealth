"""Main pipeline for pulmonary nodule classification"""
import argparse
import os
import json
from pathlib import Path
import numpy as np

import sys
from pathlib import Path
# Add utils to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "utils" / "src"))

from data_loader import load_reports, create_train_val_split, save_predictions
from llm_extractor import LLMExtractor  # Original OpenAI-only extractor
from ml_classifier import NoduleClassifier
from evaluator import Evaluator

# For multi-provider support, add anthropic to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "anthropic" / "src"))
from llm_extractor_multi import create_extractor  # Multi-provider extractor


def main():
    # Get project root (parent of src directory)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    parser = argparse.ArgumentParser(description="Pulmonary Nodule Classification Pipeline")
    parser.add_argument("--data", type=str, default=str(project_root / "data" / "reports.jsonl"), help="Path to reports.jsonl")
    parser.add_argument("--output", type=str, default=str(project_root / "predictions.jsonl"), help="Output predictions file")
    parser.add_argument("--val-ratio", type=float, default=0.2, help="Validation set ratio")
    parser.add_argument("--model-type", type=str, default="random_forest", 
                       choices=["random_forest", "gradient_boosting", "logistic"],
                       help="ML model type")
    parser.add_argument("--llm-provider", type=str, default="openai", 
                       choices=["openai", "anthropic", "google", "groq"],
                       help="LLM provider: openai, anthropic (Claude), google (Gemini), or groq")
    parser.add_argument("--llm-model", type=str, default="gpt-4o-mini", 
                       help="Model name (e.g., gpt-4o-mini, claude-haiku-4-5-20251001, gemini-1.5-flash, llama-3.1-8b-instant)")
    parser.add_argument("--api-key", type=str, default=None, help="API key (or set provider-specific env var)")
    parser.add_argument("--batch-size", type=int, default=10, help="Batch size for LLM extraction (sequential mode)")
    parser.add_argument("--max-workers", type=int, default=10, help="Number of parallel workers for extraction")
    parser.add_argument("--checkpoint", type=str, default=str(project_root / "features" / "extraction_checkpoint.json"), help="Checkpoint file for resuming extraction")
    parser.add_argument("--no-parallel", action="store_true", help="Disable parallel processing (use sequential)")
    parser.add_argument("--batch-reports", type=int, default=5, help="Number of reports per API call (reduces API calls by Nx, default: 5)")
    parser.add_argument("--extract-only", action="store_true", help="Only extract features, don't train/predict")
    parser.add_argument("--train-only", action="store_true", help="Only train on extracted features")
    parser.add_argument("--features-file", type=str, default=None, help="Load features from JSON file")
    parser.add_argument("--model-file", type=str, default=str(project_root / "models" / "nodule_classifier.pkl"), help="Save/load model file")
    parser.add_argument("--skip-validation", action="store_true", help="Skip validation split evaluation")
    
    args = parser.parse_args()
    
    # Create output directories (relative to project root)
    models_dir = project_root / "models"
    features_dir = project_root / "features"
    models_dir.mkdir(exist_ok=True)
    features_dir.mkdir(exist_ok=True)
    
    print("="*70)
    print("Pulmonary Nodule Classification Pipeline")
    print("="*70)
    
    # Load data
    print(f"\n[1/5] Loading reports from {args.data}...")
    reports = load_reports(args.data)
    print(f"Loaded {len(reports)} reports")
    
    # Create train/val split
    if not args.skip_validation:
        print(f"\n[2/5] Creating train/validation split (val_ratio={args.val_ratio})...")
        train_reports, val_reports = create_train_val_split(reports, val_ratio=args.val_ratio)
        print(f"Train: {len(train_reports)} reports")
        print(f"Validation: {len(val_reports)} reports")
    else:
        train_reports = reports
        val_reports = []
    
    # Extract features with LLM
    if args.features_file and os.path.exists(args.features_file):
        print(f"\n[3/5] Loading features from {args.features_file}...")
        with open(args.features_file, 'r') as f:
            train_features = json.load(f)
        if val_reports:
            # Assume validation features are in a separate file or need extraction
            print("Warning: Validation features not loaded. Will extract if needed.")
            val_features = None
        else:
            val_features = None
    else:
        if args.extract_only or not args.train_only:
            print(f"\n[3/5] Extracting features using {args.llm_provider} ({args.llm_model})...")
            print(f"      Using batch size: {args.batch_reports} reports per API call (reduces API calls by {args.batch_reports}x)")
            
            # Use multi-provider extractor if not OpenAI, otherwise use original for backward compatibility
            if args.llm_provider == "openai":
                extractor = LLMExtractor(api_key=args.api_key, model=args.llm_model, max_workers=args.max_workers, batch_size=args.batch_reports)
            else:
                extractor = create_extractor(
                    provider=args.llm_provider,
                    api_key=args.api_key,
                    model=args.llm_model,
                    max_workers=args.max_workers,
                    batch_size=args.batch_reports
                )
            
            print("Extracting features from training set...")
            train_checkpoint = str(Path(args.checkpoint).with_name(Path(args.checkpoint).stem + "_train.json"))
            train_features = extractor.extract_batch(
                train_reports, 
                batch_size=args.batch_size,
                use_parallel=not args.no_parallel,
                checkpoint_file=train_checkpoint
            )
            
            # Save training features
            features_path = features_dir / "train_features.json"
            with open(features_path, 'w') as f:
                json.dump(train_features, f, indent=2)
            print(f"Saved training features to {features_path}")
            
            if val_reports:
                print("Extracting features from validation set...")
                val_checkpoint = str(Path(args.checkpoint).with_name(Path(args.checkpoint).stem + "_val.json"))
                val_features = extractor.extract_batch(
                    val_reports, 
                    batch_size=args.batch_size,
                    use_parallel=not args.no_parallel,
                    checkpoint_file=val_checkpoint
                )
                val_features_path = features_dir / "val_features.json"
                with open(val_features_path, 'w') as f:
                    json.dump(val_features, f, indent=2)
                print(f"Saved validation features to {val_features_path}")
            else:
                val_features = None
            
            if args.extract_only:
                print("\nFeature extraction complete. Exiting.")
                return
        else:
            print("\n[3/5] Skipping feature extraction (--train-only mode)")
            train_features = None
            val_features = None
    
    # Train ML classifier
    classifier = None
    if args.train_only or not args.extract_only:
        print(f"\n[4/5] Training {args.model_type} classifier...")
        classifier = NoduleClassifier(model_type=args.model_type)
        
        if train_features:
            classifier.fit(train_features)
            classifier.save(args.model_file)
            
            # Evaluate on validation set if available
            if val_features and not args.skip_validation:
                print("\n[5/5] Evaluating on validation set...")
                val_predictions, val_confidence = classifier.predict(val_features)
                
                # Generate labels for validation set using rules
                from ml_classifier import NoduleClassifier as NC
                temp_classifier = NC(model_type=args.model_type)
                val_labels = temp_classifier._apply_classification_rules(
                    temp_classifier._features_to_dataframe(val_features)
                )
                
                # Compute metrics
                evaluator = Evaluator()
                metrics = evaluator.compute_metrics(val_labels, val_predictions, val_confidence)
                evaluator.print_metrics(metrics, "Validation Set")
                evaluator.print_classification_report(val_labels, val_predictions)
        else:
            print("Error: No training features available. Run feature extraction first.")
            return
    
    # Generate predictions for all reports
    if not args.extract_only and not args.train_only:
        print(f"\n[6/6] Generating predictions for all reports...")
        
        # Load or initialize classifier if needed
        if classifier is None or not classifier.is_fitted:
            if os.path.exists(args.model_file):
                classifier.load(args.model_file)
            else:
                print(f"Error: Model file {args.model_file} not found. Train model first.")
                return
        
        # Extract features for all reports if not already done
        # Check if we have a separate file for all features
        all_features_path = features_dir / "all_features.json"
        if all_features_path.exists():
            print(f"Loading all features from {all_features_path}...")
            with open(all_features_path, 'r') as f:
                all_features = json.load(f)
        elif args.features_file and os.path.exists(args.features_file) and len(train_features) == len(reports):
            # If features_file contains all reports
            print(f"Using features from {args.features_file} for all reports...")
            with open(args.features_file, 'r') as f:
                all_features = json.load(f)
        else:
            print("Extracting features for all reports...")
            if args.llm_provider == "openai":
                extractor = LLMExtractor(api_key=args.api_key, model=args.llm_model, max_workers=args.max_workers, batch_size=args.batch_reports)
            else:
                extractor = create_extractor(
                    provider=args.llm_provider,
                    api_key=args.api_key,
                    model=args.llm_model,
                    max_workers=args.max_workers,
                    batch_size=args.batch_reports
                )
            all_checkpoint = args.checkpoint.replace(".json", "_all.json")
            all_features = extractor.extract_batch(
                reports, 
                batch_size=args.batch_size,
                use_parallel=not args.no_parallel,
                checkpoint_file=all_checkpoint
            )
            
            # Save all features
            with open(all_features_path, 'w') as f:
                json.dump(all_features, f, indent=2)
            print(f"Saved all features to {all_features_path}")
        
        # Ensure features match reports
        if len(all_features) != len(reports):
            print(f"Warning: Feature count ({len(all_features)}) doesn't match report count ({len(reports)})")
            print("Extracting features for all reports...")
            extractor = LLMExtractor(api_key=args.api_key, model=args.llm_model)
            all_features = extractor.extract_batch(reports, batch_size=args.batch_size)
            with open(all_features_path, 'w') as f:
                json.dump(all_features, f, indent=2)
        
        # Predict
        predictions_array, confidence_array = classifier.predict(all_features)
        
        # Create predictions list
        predictions = []
        for i, report in enumerate(reports):
            predictions.append({
                "id": report['id'],
                "prediction": int(predictions_array[i]),
                "confidence": float(confidence_array[i])
            })
        
        # Save predictions
        save_predictions(predictions, args.output)
        print(f"\nPredictions saved to {args.output}")
        print(f"Total predictions: {len(predictions)}")
        print(f"Positive predictions: {np.sum(predictions_array)} ({100*np.mean(predictions_array):.2f}%)")
    
    print("\n" + "="*70)
    print("Pipeline complete!")
    print("="*70)


if __name__ == "__main__":
    main()
