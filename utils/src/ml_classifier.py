"""ML classifier for pulmonary nodule classification"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
import joblib
import os


class NoduleClassifier:
    """Machine learning classifier for pulmonary nodule classification"""
    
    def __init__(self, model_type: str = "random_forest"):
        """
        Initialize the classifier.
        
        Args:
            model_type: Type of model to use ("random_forest", "gradient_boosting", or "logistic")
        """
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = None
        self.is_fitted = False
        
    def _create_model(self):
        """Create the ML model based on model_type"""
        if self.model_type == "random_forest":
            return RandomForestClassifier(
                n_estimators=200,
                max_depth=15,
                min_samples_split=5,
                min_samples_leaf=2,
                class_weight='balanced',  # Handle class imbalance
                random_state=42,
                n_jobs=-1
            )
        elif self.model_type == "gradient_boosting":
            return GradientBoostingClassifier(
                n_estimators=200,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        elif self.model_type == "logistic":
            return LogisticRegression(
                max_iter=1000,
                class_weight='balanced',
                random_state=42
            )
        else:
            raise ValueError(f"Unknown model_type: {self.model_type}")
    
    def _features_to_dataframe(self, features_list: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        Convert list of feature dictionaries to DataFrame.
        
        Args:
            features_list: List of feature dicts from LLM extractor
            
        Returns:
            DataFrame with features as columns
        """
        # Remove 'id' if present (not a feature)
        feature_dicts = []
        ids = []
        for feat in features_list:
            if 'id' in feat:
                ids.append(feat.pop('id'))
            feature_dicts.append(feat)
        
        df = pd.DataFrame(feature_dicts)
        
        # Handle missing values and convert types
        # Boolean columns
        bool_cols = [
            'nodule_present', 'size_6mm_or_larger', 'stability_mentioned',
            'stable_2yr_solid', 'stable_5yr_ggn', 'macroscopic_fat',
            'perifissural_triangular', 'known_malignancy', 'lung_rads_mentioned',
            'cpt_71271', 'multiple_nodules'
        ]
        for col in bool_cols:
            if col in df.columns:
                df[col] = df[col].fillna(False).astype(int)
        
        # Numeric columns
        numeric_cols = ['max_size_mm', 'avg_size_mm', 'perifissural_size']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        # Categorical columns - one-hot encode
        # If we have stored feature names (from training), use them to ensure consistency
        categorical_cols = ['nodule_type', 'calcification_type']
        for col in categorical_cols:
            if col in df.columns:
                df[col] = df[col].fillna('none')
                
                # If we have stored feature names, ensure we create the same columns
                if hasattr(self, 'feature_names') and self.feature_names is not None:
                    # Find expected dummy columns for this categorical
                    expected_dummy_cols = [c for c in self.feature_names if c.startswith(f"{col}_")]
                    if expected_dummy_cols:
                        # Create dummies with all expected columns
                        dummies = pd.get_dummies(df[col], prefix=col)
                        # Add missing columns (set to 0)
                        for expected_col in expected_dummy_cols:
                            if expected_col not in dummies.columns:
                                dummies[expected_col] = 0
                        # Only keep expected columns
                        dummies = dummies[expected_dummy_cols]
                    else:
                        dummies = pd.get_dummies(df[col], prefix=col)
                else:
                    # During training, create dummies normally
                    dummies = pd.get_dummies(df[col], prefix=col)
                
                df = pd.concat([df.drop(columns=[col]), dummies], axis=1)
        
        # Store feature names only if not already set (during training)
        if not hasattr(self, 'feature_names') or self.feature_names is None:
            self.feature_names = df.columns.tolist()
        
        return df
    
    def _apply_classification_rules(self, features_df: pd.DataFrame) -> np.ndarray:
        """
        Apply ACR classification rules to create labels.
        This is used for training data generation.
        
        A report is positive (1) if:
        1. Pulmonary nodule present
        2. >= 6mm average diameter
        3. Not stable (solid/part-solid: no 2yr stability; GGN: no 5yr stability)
        4. Not clearly benign (no calcification, no fat, not perifissural < 1cm)
        5. Not in context of known malignancy
        6. Not lung cancer screening (no Lung-RADS/CPT 71271)
        
        Args:
            features_df: DataFrame with extracted features
            
        Returns:
            Array of binary labels (1 = positive, 0 = negative)
        """
        labels = np.zeros(len(features_df), dtype=int)
        
        # Rule 1: Nodule must be present
        if 'nodule_present' in features_df.columns:
            has_nodule = features_df['nodule_present'] == 1
        else:
            has_nodule = np.zeros(len(features_df), dtype=bool)
        
        # Rule 2: Size >= 6mm
        size_ok = False
        if 'size_6mm_or_larger' in features_df.columns:
            size_ok = features_df['size_6mm_or_larger'] == 1
        elif 'avg_size_mm' in features_df.columns:
            size_ok = features_df['avg_size_mm'] >= 6.0
        elif 'max_size_mm' in features_df.columns:
            size_ok = features_df['max_size_mm'] >= 6.0
        
        # Rule 3: Not stable
        not_stable = True
        if 'stable_2yr_solid' in features_df.columns:
            not_stable = not_stable & (features_df['stable_2yr_solid'] != 1)
        if 'stable_5yr_ggn' in features_df.columns:
            not_stable = not_stable & (features_df['stable_5yr_ggn'] != 1)
        
        # Rule 4: Not clearly benign
        not_benign = True
        # Check calcification
        calc_cols = [c for c in features_df.columns if 'calcification_type' in c]
        if calc_cols:
            # If complete/central/ring calcification mentioned, exclude
            benign_calc = ['complete', 'central', 'ring']
            for col in calc_cols:
                if any(bc in col.lower() for bc in benign_calc):
                    not_benign = not_benign & (features_df[col] != 1)
        
        # Check macroscopic fat
        if 'macroscopic_fat' in features_df.columns:
            not_benign = not_benign & (features_df['macroscopic_fat'] != 1)
        
        # Check perifissural/triangular < 1cm
        if 'perifissural_triangular' in features_df.columns:
            perifissural = features_df['perifissural_triangular'] == 1
            if 'perifissural_size' in features_df.columns:
                perifissural_small = (perifissural) & (features_df['perifissural_size'] < 10)
            else:
                perifissural_small = perifissural
            not_benign = not_benign & (~perifissural_small)
        
        # Rule 5: Not in context of known malignancy
        no_malignancy = True
        if 'known_malignancy' in features_df.columns:
            no_malignancy = features_df['known_malignancy'] != 1
        
        # Rule 6: Not lung cancer screening
        not_screening = True
        if 'lung_rads_mentioned' in features_df.columns:
            not_screening = not_screening & (features_df['lung_rads_mentioned'] != 1)
        if 'cpt_71271' in features_df.columns:
            not_screening = not_screening & (features_df['cpt_71271'] != 1)
        
        # Combine all rules
        labels = (
            has_nodule.astype(int) &
            size_ok.astype(int) &
            not_stable.astype(int) &
            not_benign.astype(int) &
            no_malignancy.astype(int) &
            not_screening.astype(int)
        ).astype(int)
        
        return labels.values
    
    def fit(self, features_list: List[Dict[str, Any]], labels: np.ndarray = None):
        """
        Train the classifier on extracted features.
        
        Args:
            features_list: List of feature dictionaries from LLM extractor
            labels: Optional labels. If None, will generate labels using rules.
        """
        df = self._features_to_dataframe(features_list)
        
        # Generate labels if not provided
        if labels is None:
            labels = self._apply_classification_rules(df)
            print(f"Generated labels: {np.sum(labels)} positive out of {len(labels)} ({100*np.sum(labels)/len(labels):.2f}%)")
        
        # Create and train model
        self.model = self._create_model()
        
        # Scale features for logistic regression
        if self.model_type == "logistic":
            X_scaled = self.scaler.fit_transform(df.values)
            self.model.fit(X_scaled, labels)
        else:
            self.model.fit(df.values, labels)
        
        self.is_fitted = True
        print(f"Model trained: {self.model_type}")
    
    def predict(self, features_list: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict labels and confidence scores.
        
        Args:
            features_list: List of feature dictionaries
            
        Returns:
            Tuple of (predictions, confidence_scores)
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        df = self._features_to_dataframe(features_list)
        
        # Ensure exact same columns as training (in same order)
        # Add missing columns with zeros
        missing_cols = set(self.feature_names) - set(df.columns)
        for col in missing_cols:
            df[col] = 0
        
        # Remove extra columns that weren't in training
        extra_cols = set(df.columns) - set(self.feature_names)
        if extra_cols:
            print(f"⚠️  Warning: Dropping {len(extra_cols)} extra columns not seen in training: {list(extra_cols)[:5]}")
            df = df.drop(columns=list(extra_cols))
        
        # Reorder to match training feature order exactly
        df = df[self.feature_names]
        
        # Verify feature count matches
        if len(df.columns) != len(self.feature_names):
            raise ValueError(f"Feature count mismatch: expected {len(self.feature_names)}, got {len(df.columns)}")
        
        if self.model_type == "logistic":
            X_scaled = self.scaler.transform(df.values)
            predictions = self.model.predict(X_scaled)
            # Get probability of positive class
            if hasattr(self.model, 'predict_proba'):
                confidence = self.model.predict_proba(X_scaled)[:, 1]
            else:
                confidence = predictions.astype(float)
        else:
            predictions = self.model.predict(df.values)
            if hasattr(self.model, 'predict_proba'):
                confidence = self.model.predict_proba(df.values)[:, 1]
            else:
                confidence = predictions.astype(float)
        
        return predictions, confidence
    
    def save(self, filepath: str):
        """Save the trained model"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before saving")
        
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'model_type': self.model_type
        }, filepath)
        print(f"Model saved to {filepath}")
    
    def load(self, filepath: str):
        """Load a trained model"""
        data = joblib.load(filepath)
        self.model = data['model']
        self.scaler = data['scaler']
        self.feature_names = data['feature_names']
        self.model_type = data['model_type']
        self.is_fitted = True
        print(f"Model loaded from {filepath}")


if __name__ == "__main__":
    # Test classifier
    import json
    test_features = [
        {
            "nodule_present": True,
            "nodule_type": "solid",
            "max_size_mm": 8.0,
            "size_6mm_or_larger": True,
            "stability_mentioned": False,
            "calcification_type": "none",
            "macroscopic_fat": False,
            "known_malignancy": False,
            "lung_rads_mentioned": False,
            "cpt_71271": False
        }
    ]
    
    classifier = NoduleClassifier(model_type="random_forest")
    classifier.fit(test_features * 10)  # Need multiple samples
    preds, conf = classifier.predict(test_features)
    print(f"Prediction: {preds[0]}, Confidence: {conf[0]:.3f}")
