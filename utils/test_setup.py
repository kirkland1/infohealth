"""Quick test to verify setup and imports"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test that all modules can be imported"""
    try:
        from data_loader import load_reports
        print("✓ data_loader imported successfully")
        
        from llm_extractor import LLMExtractor
        print("✓ llm_extractor imported successfully")
        
        from ml_classifier import NoduleClassifier
        print("✓ ml_classifier imported successfully")
        
        from evaluator import Evaluator
        print("✓ evaluator imported successfully")
        
        from utils.pdf_reader import extract_pdf_text
        print("✓ pdf_reader imported successfully")
        
        print("\nAll imports successful!")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_data_loading():
    """Test data loading"""
    try:
        from data_loader import load_reports
        reports = load_reports("data/reports.jsonl")
        print(f"\n✓ Loaded {len(reports)} reports")
        print(f"  Sample report ID: {reports[0]['id']}")
        print(f"  Sample report text length: {len(reports[0]['text'])} chars")
        return True
    except Exception as e:
        print(f"✗ Data loading error: {e}")
        return False

def test_pdf_reading():
    """Test PDF reading"""
    try:
        from utils.pdf_reader import extract_pdf_text
        pdf_path = "guidelines/RFU Indeterminate Lung Nodule Approriate Recommendation Rate Measure 2023[27].pdf"
        text = extract_pdf_text(pdf_path)
        print(f"\n✓ PDF extracted: {len(text)} characters")
        return True
    except Exception as e:
        print(f"✗ PDF reading error: {e}")
        return False

if __name__ == "__main__":
    print("Testing setup...\n")
    
    all_passed = True
    all_passed &= test_imports()
    all_passed &= test_data_loading()
    all_passed &= test_pdf_reading()
    
    if all_passed:
        print("\n✓ All tests passed! Setup is correct.")
        sys.exit(0)
    else:
        print("\n✗ Some tests failed. Please check the errors above.")
        sys.exit(1)
