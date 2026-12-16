import json
import os
import random
import tempfile

from app import Call, analyze
from sklearn.metrics import f1_score

rng = random.Random(9816)
patterns = {
    "quote": [
        "I need pricing",
        "Quote please",
        "What would this cost?",
        "Can I buy a plan?",
    ],
    "claim": [
        "Report damage",
        "There was an accident",
        "I need to file a claim",
        "My car was stolen",
    ],
    "renew": [
        "Extend the plan",
        "Renewal please",
        "I want to renew",
        "Keep my policy next year",
    ],
    "cancel": [
        "Please cancel",
        "Terminate my policy",
        "I need cancellation",
        "End my policy",
    ],
    "clarify": ["Don't cancel", "Quote or renewal?", "Help please", "Not a claim"],
}
y = []
pred = []
matches = 0
with tempfile.TemporaryDirectory() as tmp:
    os.environ["STORE"] = tmp + "/eval.sqlite"
    for i in range(2000):
        goal = rng.choice(list(patterns))
        amount = rng.randint(300, 1500)
        msg = (
            rng.choice(patterns[goal])
            + ". "
            + rng.choice(["My budget is ", "I can pay ", "Up to ", "Limit: "])
            + str(amount)
        )
        result = analyze(Call(customer="test", transcript=msg))
        y.append(goal)
        pred.append(result["intent"])
        matches += result["budget_mentioned"] == str(amount)
print(
    json.dumps(
        dict(
            mock_calls=len(y),
            unique_intent_templates=20,
            macro_f1=f1_score(y, pred, average="macro"),
            budget_accuracy=matches / len(y),
        ),
        indent=2,
    )
)
