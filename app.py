import json
import re
from typing import Literal

from sklearn.feature_extraction.text import TfidfVectorizer

from common import Field, Input, approve_record, db, save, service
from model import suggest

app = service(
    "SalesMind",
    "Review a sales call",
    "Use fictional transcripts only. Inspect extracted evidence and the draft follow-up before saving to the local CRM. No email is sent.",
    "#975227",
    "Prepare follow-up",
    dict(
        customer="DEMO-31",
        transcript="I want a quote for theft and glass. My budget is 600 per year. That's too expensive. Can you email me?",
    ),
)


class Call(Input):
    customer: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    transcript: str = Field(min_length=4, max_length=12000)


class Plan(Input):
    intent: Literal["quote", "renew", "claim", "cancel", "clarify"]
    evidence: str = Field(min_length=4, max_length=500)
    follow_up: str = Field(min_length=5, max_length=900)


class Review(Input):
    draft_id: str


def history(customer):
    with db() as c:
        rows = c.execute(
            "SELECT body FROM records WHERE approved=1 AND json_extract(body,'$.customer')=? ORDER BY rowid DESC LIMIT 100",
            (customer,),
        ).fetchall()
    return [json.loads(r[0]) for r in rows]


def memory(q):
    rows = history(q.customer)
    if not rows:
        return []
    docs = [q.transcript] + [r["transcript"] for r in rows]
    import os

    if os.getenv("MEMORY_MODEL"):
        from sentence_transformers import SentenceTransformer

        x = SentenceTransformer(os.environ["MEMORY_MODEL"]).encode(
            docs, normalize_embeddings=True
        )
        sims = x[1:] @ x[0]
    else:
        x = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit_transform(docs)
        sims = (x[1:] @ x[0].T).toarray().ravel()
    return [rows[i]["follow_up"] for i in (-sims).argsort()[:2] if sims[i] > 0.12]


keywords = {
    "claim": r"claim|damage|accident",
    "cancel": r"cancel\w*|terminate",
    "renew": r"renew\w*|extend",
    "quote": r"quote|pricing|price|estimate|buy",
}


def analyze(q):
    text = q.transcript
    prior = memory(q)
    hits = {
        k: m.group()
        for k, v in keywords.items()
        if (m := re.search(r"\b(?:" + v + r")\b", text, re.IGNORECASE))
    }
    intent = next(iter(hits)) if len(hits) == 1 else "clarify"
    if re.search(r"\b(not|never|don't|avoid)\b", text, re.IGNORECASE):
        intent = "clarify"
    topics = sorted(
        set(
            re.findall(
                r"\b(theft|glass|collision|fire|roadside|liability)\b", text.lower()
            )
        )
    )
    amount = re.search(
        r"\b(?:budget|limit|up to|maximum)\s*(?:is|of|:)?\s*(?:TND|USD|EUR|\$)?\s*(\d+(?:[.,]\d+)?)",
        text,
        re.IGNORECASE,
    )
    objection = bool(
        re.search("expensive|too much|over budget|cannot afford", text, re.IGNORECASE)
    )
    action = {
        "quote": "Could you confirm the required coverage and annual budget?",
        "renew": "Could you confirm the renewal date and any changes?",
        "claim": "Please contact the claims team for a review of the incident.",
        "cancel": "Please confirm your cancellation request with an advisor.",
        "clarify": "Could you clarify the help you need?",
    }
    result = dict(
        customer=q.customer,
        intent=intent,
        evidence=hits,
        topics_mentioned=topics,
        budget_mentioned=amount.group(1) if amount else None,
        advisor_guidance="Compare costs and exclusions before offering alternatives."
        if objection
        else "Verify customer needs and applicable terms.",
        prior_notes=prior,
        follow_up="Thank you for speaking with us. " + action[intent],
        mode="local",
    )
    draft = suggest(
        "Classify the current call. Copy one exact supporting quote. Draft a short reply without commitments, prices or claims of coverage.",
        dict(transcript=text, previous=prior),
        Plan,
    )
    if draft and draft.evidence in text:
        result.update(
            intent=draft.intent,
            evidence=draft.evidence,
            follow_up=draft.follow_up,
            mode="LLM draft",
        )
    return result


@app.post("/run")
def run(q: Call):
    result = analyze(q)
    return dict(**result, draft_id=save(dict(**result, transcript=q.transcript)))


@app.post("/approve")
def approve(r: Review):
    record = approve_record(r.draft_id)
    return dict(
        status="Saved to local CRM",
        customer=record["customer"],
        follow_up=record["follow_up"],
    )


@app.get("/crm/{customer}")
def crm(customer: str):
    return history(customer)
