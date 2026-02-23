#!/bin/bash
# Script to start Gemini classification from scratch

echo "Starting fresh classification run..."
echo ""

# Backup existing predictions if they exist
if [ -f "predictions.jsonl" ]; then
    BACKUP_FILE="predictions.jsonl.backup.$(date +%Y%m%d_%H%M%S)"
    mv predictions.jsonl "$BACKUP_FILE"
    echo "✅ Backed up existing predictions to: $BACKUP_FILE"
else
    echo "✅ No existing predictions file found"
fi

echo ""
echo "Starting classification..."
echo ""

# Run the classifier
python3 run_gemini_files_classifier.py
