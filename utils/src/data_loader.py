"""Data loading and preprocessing utilities"""
import json
from pathlib import Path
from typing import List, Dict, Tuple
import random


def load_reports(jsonl_path: str) -> List[Dict[str, str]]:
    """
    Load radiology reports from JSONL file.
    
    Args:
        jsonl_path: Path to the reports.jsonl file
        
    Returns:
        List of dictionaries with 'id' and 'text' keys
    """
    reports = []
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                reports.append(json.loads(line))
    return reports


def create_train_val_split(
    reports: List[Dict[str, str]], 
    val_ratio: float = 0.2,
    random_seed: int = 42
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """
    Split reports into training and validation sets.
    
    Args:
        reports: List of report dictionaries
        val_ratio: Ratio of validation set (default 0.2)
        random_seed: Random seed for reproducibility
        
    Returns:
        Tuple of (train_reports, val_reports)
    """
    random.seed(random_seed)
    shuffled = reports.copy()
    random.shuffle(shuffled)
    
    split_idx = int(len(shuffled) * (1 - val_ratio))
    train_reports = shuffled[:split_idx]
    val_reports = shuffled[split_idx:]
    
    return train_reports, val_reports


def save_predictions(predictions: List[Dict], output_path: str):
    """
    Save predictions to JSONL file.
    
    Args:
        predictions: List of dicts with 'id', 'prediction', 'confidence'
        output_path: Path to save predictions.jsonl
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        for pred in predictions:
            f.write(json.dumps(pred) + '\n')


if __name__ == "__main__":
    # Test loading
    reports = load_reports("data/reports.jsonl")
    print(f"Loaded {len(reports)} reports")
    print(f"Sample report: {reports[0]}")
