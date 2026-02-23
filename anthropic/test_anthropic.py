"""Quick test to verify Anthropic API connection"""
import os
import sys
sys.path.insert(0, 'src')

from llm_extractor_multi import create_extractor

def test_anthropic():
    """Test Anthropic API connection"""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not set!")
        print("   Set it with: export ANTHROPIC_API_KEY=your_key")
        return False
    
    print("✅ API key found")
    print(f"   Key starts with: {api_key[:20]}...")
    
    try:
        # Create extractor
        extractor = create_extractor(
            provider="anthropic",
            api_key=api_key,
            model="claude-sonnet-4-20250514"
        )
        print("✅ Anthropic extractor created successfully")
        
        # Test with a simple report
        test_report = {
            "id": "test-001",
            "text": "CT CHEST: There is a 8mm solid pulmonary nodule in the right upper lobe. No calcification. No prior comparison."
        }
        
        print("\n🧪 Testing feature extraction...")
        features = extractor.extract_features_batch([test_report])
        
        if features and len(features) > 0:
            print("✅ Feature extraction successful!")
            print(f"\nExtracted features:")
            import json
            print(json.dumps(features[0], indent=2))
            return True
        else:
            print("❌ No features returned")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("="*60)
    print("Anthropic API Connection Test")
    print("="*60)
    print()
    
    success = test_anthropic()
    
    print()
    print("="*60)
    if success:
        print("✅ All tests passed! Ready to use Anthropic.")
    else:
        print("❌ Tests failed. Please check the errors above.")
    print("="*60)
    
    sys.exit(0 if success else 1)
