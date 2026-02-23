"""Format validation samples into a prompt-ready format"""
import json
from pathlib import Path

def format_samples_for_prompt(num_samples=10):
    """Format validation samples into a prompt-ready format"""
    project_root = Path(__file__).parent.parent.parent
    samples_path = project_root / "validation_samples.json"
    
    with open(samples_path, 'r') as f:
        samples = json.load(f)
    
    # Separate positive and negative
    positive = [s for s in samples if s['our_prediction'] == 1]
    negative = [s for s in samples if s['our_prediction'] == 0]
    
    # Sample evenly
    num_pos = min(num_samples // 2, len(positive))
    num_neg = num_samples - num_pos
    
    selected = positive[:num_pos] + negative[:num_neg]
    
    # Format for prompt
    prompt_text = "**Radiology Reports to Classify:**\n\n"
    
    for i, sample in enumerate(selected, 1):
        prompt_text += f"---\n**Report {i}**\n"
        prompt_text += f"Report ID: {sample['id']}\n"
        prompt_text += f"Report Text:\n{sample['text']}\n\n"
        prompt_text += f"*Our model's prediction: {sample['our_prediction']} (confidence: {sample['our_confidence']:.3f})*\n\n"
    
    # Save formatted prompt
    output_path = project_root / "validation_prompt_with_samples.txt"
    with open(output_path, 'w') as f:
        f.write(prompt_text)
    
    print(f"✅ Created formatted prompt with {len(selected)} samples")
    print(f"   Positive: {num_pos}")
    print(f"   Negative: {num_neg}")
    print(f"   Saved to: {output_path}")
    
    return prompt_text

if __name__ == "__main__":
    format_samples_for_prompt(num_samples=15)
