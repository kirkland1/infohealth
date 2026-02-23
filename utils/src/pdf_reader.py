"""Utility to extract text from PDF guidelines"""
import pypdf
from pathlib import Path


def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text content from a PDF file.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Extracted text content as a string
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    text_content = []
    with open(pdf_path, 'rb') as file:
        pdf_reader = pypdf.PdfReader(file)
        for page_num, page in enumerate(pdf_reader.pages):
            text = page.extract_text()
            text_content.append(f"--- Page {page_num + 1} ---\n{text}\n")
    
    return "\n".join(text_content)


if __name__ == "__main__":
    # Test extraction
    pdf_path = "guidelines/RFU Indeterminate Lung Nodule Approriate Recommendation Rate Measure 2023[27].pdf"
    text = extract_pdf_text(pdf_path)
    print(f"Extracted {len(text)} characters from PDF")
    print("\nFirst 1000 characters:")
    print(text[:1000])
