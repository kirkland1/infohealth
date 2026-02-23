"""Evaluation metrics and utilities"""
import numpy as np
from sklearn.metrics import (
    roc_auc_score, f1_score, precision_score, recall_score,
    confusion_matrix, classification_report
)
from typing import Tuple, Dict


class Evaluator:
    """Evaluation metrics for pulmonary nodule classification"""
    
    @staticmethod
    def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_proba: np.ndarray = None) -> Dict[str, float]:
        """
        Compute evaluation metrics.
        
        Args:
            y_true: True binary labels
            y_pred: Predicted binary labels
            y_proba: Predicted probabilities (for AUROC)
            
        Returns:
            Dictionary of metric names and values
        """
        metrics = {}
        
        # AUROC (primary metric)
        if y_proba is not None:
            try:
                metrics['auroc'] = roc_auc_score(y_true, y_proba)
            except ValueError as e:
                print(f"Warning: Could not compute AUROC: {e}")
                metrics['auroc'] = np.nan
        else:
            metrics['auroc'] = np.nan
        
        # F1, Precision, Recall
        metrics['f1'] = f1_score(y_true, y_pred, zero_division=0)
        metrics['precision'] = precision_score(y_true, y_pred, zero_division=0)
        metrics['recall'] = recall_score(y_true, y_pred, zero_division=0)
        
        # Additional metrics
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        metrics['true_positives'] = int(tp)
        metrics['false_positives'] = int(fp)
        metrics['true_negatives'] = int(tn)
        metrics['false_negatives'] = int(fn)
        metrics['accuracy'] = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0
        
        # Class distribution
        metrics['positive_prevalence'] = np.mean(y_true)
        metrics['predicted_prevalence'] = np.mean(y_pred)
        
        return metrics
    
    @staticmethod
    def print_metrics(metrics: Dict[str, float], dataset_name: str = "Dataset"):
        """
        Print formatted metrics.
        
        Args:
            metrics: Dictionary of metrics
            dataset_name: Name of the dataset being evaluated
        """
        print(f"\n{'='*60}")
        print(f"Evaluation Metrics: {dataset_name}")
        print(f"{'='*60}")
        print(f"AUROC (Primary):        {metrics['auroc']:.4f}")
        print(f"F1 Score:               {metrics['f1']:.4f}")
        print(f"Precision:              {metrics['precision']:.4f}")
        print(f"Recall:                  {metrics['recall']:.4f}")
        print(f"Accuracy:               {metrics['accuracy']:.4f}")
        print(f"\nConfusion Matrix:")
        print(f"  True Positives:       {metrics['true_positives']}")
        print(f"  False Positives:      {metrics['false_positives']}")
        print(f"  True Negatives:       {metrics['true_negatives']}")
        print(f"  False Negatives:      {metrics['false_negatives']}")
        print(f"\nClass Distribution:")
        print(f"  Actual Prevalence:    {metrics['positive_prevalence']:.4f} ({100*metrics['positive_prevalence']:.2f}%)")
        print(f"  Predicted Prevalence: {metrics['predicted_prevalence']:.4f} ({100*metrics['predicted_prevalence']:.2f}%)")
        print(f"{'='*60}\n")
    
    @staticmethod
    def print_classification_report(y_true: np.ndarray, y_pred: np.ndarray):
        """Print detailed classification report"""
        print("\nDetailed Classification Report:")
        print(classification_report(y_true, y_pred, target_names=['Negative (0)', 'Positive (1)']))


if __name__ == "__main__":
    # Test evaluator
    y_true = np.array([0, 0, 0, 1, 1, 0, 0, 0, 0, 1])
    y_pred = np.array([0, 0, 1, 1, 1, 0, 0, 0, 0, 0])
    y_proba = np.array([0.1, 0.2, 0.6, 0.8, 0.9, 0.1, 0.2, 0.1, 0.2, 0.5])
    
    metrics = Evaluator.compute_metrics(y_true, y_pred, y_proba)
    Evaluator.print_metrics(metrics, "Test Set")
