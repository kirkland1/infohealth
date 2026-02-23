#!/usr/bin/env python3
"""
Simple script to run Gemini Files API classifier

This script uses Google's Gemini Files API to upload the dataset once
and then reference it in classification requests, which is more efficient
for large files (75MB+ with 48K reports).

Usage:
    export GEMINI_API_KEY=your_api_key
    python3 run_gemini_files_classifier.py

Or:
    python3 run_gemini_files_classifier.py --api-key your_api_key
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from gemini_files_classifier import GeminiFilesClassifier

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Classify radiology reports using Gemini Files API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Using environment variable for API key
  export GEMINI_API_KEY=your_key
  python3 run_gemini_files_classifier.py

  # Specify API key directly
  python3 run_gemini_files_classifier.py --api-key your_key

  # Use a different model
  python3 run_gemini_files_classifier.py --model gemini-1.5-pro

  # Force batch processing mode
  python3 run_gemini_files_classifier.py --use-batch-processing
        """
    )
    
    parser.add_argument("--data-file", type=str, default="../data/reports.jsonl",
                       help="Path to reports.jsonl file (default: ../data/reports.jsonl)")
    parser.add_argument("--output", type=str, default="output/predictions.jsonl",
                       help="Output file for predictions (default: output/predictions.jsonl)")
    parser.add_argument("--model", type=str, default="gemini-2.5-flash-lite",
                       help="Gemini model to use (default: gemini-2.5-flash-lite, no rate limits)")
    parser.add_argument("--api-key", type=str, default=None,
                       help="Gemini API key (or set GEMINI_API_KEY env var)")
    parser.add_argument("--batch-size", type=int, default=50,
                       help="Number of reports per batch (fallback mode only, default: 50)")
    parser.add_argument("--use-batch-processing", action="store_true",
                       help="Force batch processing mode instead of single request")
    parser.add_argument("--checkpoint", type=str, default=None,
                       help="Checkpoint file to resume from (auto-saves to output file)")
    
    args = parser.parse_args()
    
    print("="*70)
    print("Gemini Files API Classifier")
    print("="*70)
    print(f"Data file: {args.data_file}")
    print(f"Output file: {args.output}")
    print(f"Model: {args.model}")
    print(f"Mode: {'Batch processing' if args.use_batch_processing else 'Single request (with fallback)'}")
    print("="*70)
    
    try:
        # Initialize classifier
        print("\n[1/3] Initializing classifier...")
        classifier = GeminiFilesClassifier(api_key=args.api_key, model=args.model)
        print("✅ Classifier initialized")
        
        # Upload dataset
        print(f"\n[2/3] Uploading dataset file...")
        classifier.upload_dataset(args.data_file)
        
        # Classify all reports
        print(f"\n[3/3] Classifying reports...")
        if args.use_batch_processing:
            # Force batch mode
            import json
            reports = []
            with open(args.data_file, 'r') as f:
                for line in f:
                    if line.strip():
                        reports.append(json.loads(line))
            predictions = classifier._classify_with_batches(
                output_file=args.output,
                reports=reports,
                batch_size=args.batch_size,
                checkpoint_file=args.checkpoint or args.output  # Use output file as checkpoint
            )
        else:
            # Try single request first, fallback to batches if needed
            predictions = classifier.classify_all_reports(
                output_file=args.output,
                use_batch_processing=True,  # Enable fallback
                checkpoint_file=args.checkpoint or args.output  # Use output file as checkpoint
            )
        
        print("\n" + "="*70)
        print("✅ Classification complete!")
        print("="*70)
        print(f"Results saved to: {args.output}")
        
        # Final statistics
        positives = sum(1 for p in predictions if p.get('prediction') == 1)
        total = len(predictions)
        print(f"\nFinal Statistics:")
        print(f"  Total reports: {total}")
        print(f"  Positive (1): {positives} ({100*positives/total:.2f}%)")
        print(f"  Negative (0): {total - positives} ({100*(total-positives)/total:.2f}%)")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
