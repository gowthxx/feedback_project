import sys
import os
sys.path.append(os.getcwd())

# Import the functions from full_feedback_pipeline.py
from full_feedback_pipeline import classify_feedback

# Test samples
test_feedbacks = [
    "The service is excellent and fast.",
    "I hate the slow internet speed.",
    "Please add more data plans."
]

print("Testing feedback classification:")
for feedback in test_feedbacks:
    category = classify_feedback(feedback)
    print(f"Feedback: '{feedback}' -> Category: {category}")

print("✅ Classification test completed.")
