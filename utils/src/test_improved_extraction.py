"""Test the improved LLM extraction on sample cases"""
import json
import sys
from pathlib import Path
from llm_extractor import LLMExtractor

def test_extraction_on_samples(num_samples=10):
    """Test improved extraction on sample cases from ChatGPT-only positives"""
    project_root = Path(__file__).parent.parent.parent
    
    # Load sample cases
    print("Loading sample cases...")
    with open(project_root / "chatgpt_only_positives_review.json", 'r') as f:
        all_cases = json.load(f)
    
    sample_cases = all_cases[:num_samples]
    print(f"Testing on {len(sample_cases)} sample cases\n")
    
    # Initialize extractor
    print("Initializing LLM extractor...")
    try:
        extractor = LLMExtractor()
    except Exception as e:
        print(f"❌ Error initializing extractor: {e}")
        print("Make sure OPENAI_API_KEY is set in your environment.")
        return
    
    # Test each case
    results = []
    print("="*80)
    print("Testing Improved Extraction")
    print("="*80)
    
    for i, case in enumerate(sample_cases, 1):
        print(f"\n[{i}/{len(sample_cases)}] Case ID: {case['id']}")
        print("-" * 80)
        
        # Show what ChatGPT found
        print(f"ChatGPT Prediction: {case['chatgpt_prediction']} (confidence: {case['chatgpt_confidence']})")
        print(f"ChatGPT Reasoning: {case['chatgpt_reasoning']}")
        
        # Show what our model predicted (before)
        print(f"Our Model (before): {case['our_prediction']} (confidence: {case['our_confidence']})")
        
        # Extract with improved prompt
        print("\nExtracting features with improved prompt...")
        try:
            features = extractor.extract_features(case['text'])
            
            # Display key features
            print(f"\n✅ Extracted Features:")
            print(f"   nodule_present: {features.get('nodule_present')}")
            print(f"   nodule_type: {features.get('nodule_type')}")
            print(f"   max_size_mm: {features.get('max_size_mm')}")
            print(f"   size_6mm_or_larger: {features.get('size_6mm_or_larger')}")
            print(f"   stability_mentioned: {features.get('stability_mentioned')}")
            print(f"   stable_2yr_solid: {features.get('stable_2yr_solid')}")
            print(f"   known_malignancy: {features.get('known_malignancy')}")
            
            # Check if we found what we should have found
            improvement = False
            if features.get('nodule_present') and not case.get('our_features', {}).get('nodule_present'):
                improvement = True
                print(f"\n🎯 IMPROVEMENT: Now detecting nodule (was NULL before)")
            
            if features.get('max_size_mm') and not case.get('our_features', {}).get('max_size_mm'):
                improvement = True
                print(f"🎯 IMPROVEMENT: Now extracting size (was NULL before)")
            
            if features.get('size_6mm_or_larger') and not case.get('our_features', {}).get('size_6mm_or_larger'):
                improvement = True
                print(f"🎯 IMPROVEMENT: Now detecting size >=6mm (was NULL before)")
            
            results.append({
                'id': case['id'],
                'chatgpt_prediction': case['chatgpt_prediction'],
                'our_prediction_before': case['our_prediction'],
                'features_before': case.get('our_features', {}),
                'features_after': features,
                'improvement': improvement
            })
            
        except Exception as e:
            print(f"❌ Error extracting features: {e}")
            results.append({
                'id': case['id'],
                'error': str(e)
            })
    
    # Summary
    print("\n" + "="*80)
    print("Summary")
    print("="*80)
    
    successful = [r for r in results if 'error' not in r]
    improved = [r for r in successful if r.get('improvement', False)]
    
    print(f"\nTotal cases tested: {len(results)}")
    print(f"Successful extractions: {len(successful)}")
    print(f"Cases with improvements: {len(improved)} ({100*len(improved)/len(successful):.1f}%)")
    
    # Detailed improvement analysis
    if improved:
        print(f"\n📊 Improvement Details:")
        nodule_detected = sum(1 for r in improved if r['features_after'].get('nodule_present'))
        size_extracted = sum(1 for r in improved if r['features_after'].get('max_size_mm'))
        size_6mm_detected = sum(1 for r in improved if r['features_after'].get('size_6mm_or_larger'))
        
        print(f"   Nodules detected: {nodule_detected}/{len(improved)}")
        print(f"   Sizes extracted: {size_extracted}/{len(improved)}")
        print(f"   Size >=6mm detected: {size_6mm_detected}/{len(improved)}")
    
    # Save results
    results_file = project_root / "extraction_test_results.json"
    with open(results_file, 'w') as f:
        json.dump({
            'summary': {
                'total_tested': len(results),
                'successful': len(successful),
                'improved': len(improved),
                'improvement_rate': 100*len(improved)/len(successful) if successful else 0
            },
            'results': results
        }, f, indent=2)
    
    print(f"\n✅ Results saved to: {results_file}")
    
    # Show sample report text for first improved case
    if improved:
        print(f"\n📄 Sample Case (First Improvement):")
        first_improved = improved[0]
        case = next(c for c in sample_cases if c['id'] == first_improved['id'])
        print(f"Report text (first 500 chars):")
        print(case['text'][:500] + "...")
    
    return results

if __name__ == "__main__":
    num_samples = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    print(f"Testing improved extraction on {num_samples} sample cases...")
    print("(This will make API calls to OpenAI - make sure you have credits available)\n")
    
    test_extraction_on_samples(num_samples)
