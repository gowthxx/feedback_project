import pandas as pd
import random

categories = ["Positive", "Negative", "Suggestion"]

positive = [
    "The internet speed is excellent.",
    "Customer service is responsive and kind.",
    "The installation was smooth and quick."
]
negative = [
    "The Wi-Fi disconnects often.",
    "Customer support did not answer my call.",
    "Billing system is confusing and delayed."
]
suggestion = [
    "Please add a student plan option.",
    "Offer more data packs.",
    "Add dark mode to your mobile app."
]

rows = []
for i in range(30000):
    cat = random.choice(categories)
    if cat == "Positive":
        text = random.choice(positive)
    elif cat == "Negative":
        text = random.choice(negative)
    else:
        text = random.choice(suggestion)
    rows.append([i+1, text, cat])

feedback_df = pd.DataFrame(rows, columns=["feedback_id", "feedback_text", "category"])
feedback_df.to_csv("data/feedback_dataset.csv", index=False)

responses = {
    "Positive": "We’re glad you’re happy with our Wi-Fi service!",
    "Negative": "We’re sorry for the inconvenience. Our team is investigating.",
    "Suggestion": "Thank you for the suggestion! We’ll consider it soon."
}
response_df = pd.DataFrame([[cat, responses[cat]] for cat in categories * 10000],
                           columns=["category", "auto_response"])
response_df.to_csv("data/response_dataset.csv", index=False)

print("✅ Datasets created successfully!")
