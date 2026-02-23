#!/usr/bin/env python3
"""
Analyze Gemini predictions for pulmonary nodule classification

This script helps validate and understand the predictions, especially focusing on:
- The expected 4% positive prevalence
- True positive analysis (sampling and review)
- Confidence score distributions
- Pattern analysis
"""

import json
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from typing import Dict, List, Tuple

def load_predictions(predictions_file: str) -> Dict[str, Dict]:
    """Load predictions from JSONL file"""
    predictions = {}
    with open(predictions_file, 'r') as f:
        for line in f:
            if line.strip():
                pred = json.loads(line)
                predictions[pred['id']] = pred
    return predictions

def load_reports(reports_file: str) -> Dict[str, Dict]:
    """Load reports from JSONL file"""
    reports = {}
    with open(reports_file, 'r') as f:
        for line in f:
            if line.strip():
                report = json.loads(line)
                reports[report['id']] = report
    return reports

def analyze_prevalence(predictions: Dict[str, Dict]) -> Dict:
    """Analyze prediction prevalence and compare to expected 4%"""
    total = len(predictions)
    positives = [p for p in predictions.values() if p.get('prediction') == 1]
    negatives = [p for p in predictions.values() if p.get('prediction') == 0]
    
    positive_count = len(positives)
    positive_pct = 100 * positive_count / total if total > 0 else 0
    
    return {
        'total': total,
        'positive_count': positive_count,
        'positive_percentage': positive_pct,
        'negative_count': len(negatives),
        'negative_percentage': 100 - positive_pct,
        'expected_positive_pct': 4.0,
        'difference_from_expected': positive_pct - 4.0
    }

def analyze_confidence_distribution(predictions: Dict[str, Dict]) -> Dict:
    """Analyze confidence score distributions"""
    all_confidences = [p.get('confidence', 0.0) for p in predictions.values()]
    positive_confidences = [p.get('confidence', 0.0) for p in predictions.values() if p.get('prediction') == 1]
    negative_confidences = [p.get('confidence', 0.0) for p in predictions.values() if p.get('prediction') == 0]
    
    def stats(conf_list):
        if not conf_list:
            return {}
        return {
            'mean': np.mean(conf_list),
            'median': np.median(conf_list),
            'std': np.std(conf_list),
            'min': np.min(conf_list),
            'max': np.max(conf_list),
            'q25': np.percentile(conf_list, 25),
            'q75': np.percentile(conf_list, 75)
        }
    
    return {
        'all': stats(all_confidences),
        'positive': stats(positive_confidences),
        'negative': stats(negative_confidences)
    }

def sample_positive_predictions(predictions: Dict[str, Dict], reports: Dict[str, Dict], 
                                num_samples: int = 50, seed: int = 42) -> List[Dict]:
    """Sample positive predictions for manual review"""
    positives = [(id, p) for id, p in predictions.items() if p.get('prediction') == 1]
    
    if len(positives) == 0:
        return []
    
    # Sample randomly
    np.random.seed(seed)
    if len(positives) <= num_samples:
        sampled = positives
    else:
        indices = np.random.choice(len(positives), num_samples, replace=False)
        sampled = [positives[i] for i in indices]
    
    # Add report text
    samples = []
    for report_id, pred in sampled:
        sample = {
            'id': report_id,
            'prediction': pred.get('prediction'),
            'confidence': pred.get('confidence'),
            'reasoning': pred.get('reasoning', 'N/A'),
            'report_text': reports.get(report_id, {}).get('text', 'N/A')
        }
        samples.append(sample)
    
    return samples

def analyze_high_confidence_positives(predictions: Dict[str, Dict], threshold: float = 0.9) -> Dict:
    """Analyze high-confidence positive predictions"""
    high_conf_positives = [
        p for p in predictions.values() 
        if p.get('prediction') == 1 and p.get('confidence', 0.0) >= threshold
    ]
    
    low_conf_positives = [
        p for p in predictions.values() 
        if p.get('prediction') == 1 and p.get('confidence', 0.0) < threshold
    ]
    
    return {
        'high_confidence_count': len(high_conf_positives),
        'low_confidence_count': len(low_conf_positives),
        'high_confidence_pct': 100 * len(high_conf_positives) / len([p for p in predictions.values() if p.get('prediction') == 1]) if any(p.get('prediction') == 1 for p in predictions.values()) else 0
    }

def print_analysis_report(predictions: Dict[str, Dict], reports: Dict[str, Dict] = None):
    """Print comprehensive analysis report"""
    print("="*70)
    print("Gemini Predictions Analysis Report")
    print("="*70)
    
    # Prevalence Analysis
    print("\n📊 Prevalence Analysis")
    print("-" * 70)
    prev_stats = analyze_prevalence(predictions)
    print(f"Total Reports:           {prev_stats['total']:,}")
    print(f"Positive Predictions:    {prev_stats['positive_count']:,} ({prev_stats['positive_percentage']:.2f}%)")
    print(f"Negative Predictions:    {prev_stats['negative_count']:,} ({prev_stats['negative_percentage']:.2f}%)")
    print(f"\nExpected Positive Rate:   {prev_stats['expected_positive_pct']:.2f}%")
    print(f"Difference from Expected: {prev_stats['difference_from_expected']:+.2f}%")
    
    if abs(prev_stats['difference_from_expected']) > 2:
        print(f"\n⚠️  Warning: Predicted prevalence ({prev_stats['positive_percentage']:.2f}%)")
        print(f"   differs significantly from expected ({prev_stats['expected_positive_pct']:.2f}%)")
    else:
        print(f"\n✅ Predicted prevalence aligns well with expected rate")
    
    # Confidence Analysis
    print("\n📈 Confidence Score Analysis")
    print("-" * 70)
    conf_stats = analyze_confidence_distribution(predictions)
    
    print("\nAll Predictions:")
    if conf_stats['all']:
        print(f"  Mean:   {conf_stats['all']['mean']:.3f}")
        print(f"  Median: {conf_stats['all']['median']:.3f}")
        print(f"  Std:    {conf_stats['all']['std']:.3f}")
        print(f"  Range:  [{conf_stats['all']['min']:.3f}, {conf_stats['all']['max']:.3f}]")
    
    print("\nPositive Predictions:")
    if conf_stats['positive']:
        print(f"  Mean:   {conf_stats['positive']['mean']:.3f}")
        print(f"  Median: {conf_stats['positive']['median']:.3f}")
        print(f"  Std:    {conf_stats['positive']['std']:.3f}")
        print(f"  Range:  [{conf_stats['positive']['min']:.3f}, {conf_stats['positive']['max']:.3f}]")
        print(f"  Q25-Q75: [{conf_stats['positive']['q25']:.3f}, {conf_stats['positive']['q75']:.3f}]")
    else:
        print("  No positive predictions found")
    
    print("\nNegative Predictions:")
    if conf_stats['negative']:
        print(f"  Mean:   {conf_stats['negative']['mean']:.3f}")
        print(f"  Median: {conf_stats['negative']['median']:.3f}")
        print(f"  Std:    {conf_stats['negative']['std']:.3f}")
    
    # High Confidence Analysis
    print("\n🎯 High Confidence Positive Analysis")
    print("-" * 70)
    high_conf = analyze_high_confidence_positives(predictions, threshold=0.9)
    print(f"High Confidence (>=0.9): {high_conf['high_confidence_count']} ({high_conf['high_confidence_pct']:.1f}% of positives)")
    print(f"Low Confidence (<0.9):   {high_conf['low_confidence_count']}")
    
    # Sample Positive Predictions for Review
    if reports:
        print("\n🔍 Sampling Positive Predictions for Manual Review")
        print("-" * 70)
        samples = sample_positive_predictions(predictions, reports, num_samples=20)
        print(f"Sampled {len(samples)} positive predictions for review")
        print(f"\nSample IDs (first 10):")
        for i, sample in enumerate(samples[:10], 1):
            print(f"  {i}. ID: {sample['id'][:16]}... | Confidence: {sample['confidence']:.3f}")
        
        # Save samples for review
        samples_file = Path("positive_samples_for_review.json")
        with open(samples_file, 'w') as f:
            json.dump(samples, f, indent=2)
        print(f"\n💾 Full samples saved to: {samples_file}")
        print(f"   Review these to validate true positives")
    
    print("\n" + "="*70)
    print("Analysis Complete")
    print("="*70)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Analyze Gemini predictions for pulmonary nodule classification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic analysis
  python3 analyze_gemini_predictions.py

  # With report text for sampling
  python3 analyze_gemini_predictions.py --reports data/reports.jsonl

  # Custom sample size
  python3 analyze_gemini_predictions.py --reports data/reports.jsonl --samples 50
        """
    )
    
    parser.add_argument("--predictions", type=str, default="output/predictions.jsonl",
                       help="Path to predictions.jsonl file (default: output/predictions.jsonl)")
    parser.add_argument("--reports", type=str, default="../data/reports.jsonl",
                       help="Path to reports.jsonl file (default: ../data/reports.jsonl)")
    parser.add_argument("--samples", type=int, default=20,
                       help="Number of positive samples to extract for review (default: 20)")
    parser.add_argument("--output", type=str, default="positive_samples_for_review.json",
                       help="Output file for sampled positives (default: positive_samples_for_review.json)")
    
    args = parser.parse_args()
    
    # Load predictions
    print(f"Loading predictions from {args.predictions}...")
    predictions = load_predictions(args.predictions)
    print(f"✅ Loaded {len(predictions):,} predictions")
    
    # Load reports if provided
    reports = None
    if args.reports:
        print(f"Loading reports from {args.reports}...")
        reports = load_reports(args.reports)
        print(f"✅ Loaded {len(reports):,} reports")
    
    # Run analysis
    print_analysis_report(predictions, reports)
    
    # Save detailed samples if reports provided
    if reports:
        samples = sample_positive_predictions(predictions, reports, num_samples=args.samples)
        with open(args.output, 'w') as f:
            json.dump(samples, f, indent=2)
        print(f"\n💾 Detailed samples saved to: {args.output}")

if __name__ == "__main__":
    main()
