import re
from functools import lru_cache

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression

DUPLICATE_THRESHOLD = 0.65  # higher = stricter duplicate matching

# Avoids a known crash on macOS when FAISS and PyTorch run together
faiss.omp_set_num_threads(1)

CATEGORY_EXAMPLES = {
    "Water": [
        "No water supply in our area", "Water pipe is leaking on the street",
        "Dirty water coming from the tap", "Very low water pressure since morning",
        "The water tanker has not arrived", "Pipeline burst and drinking water is wasted",
        "Taps are dry in our colony", "Tap water smells bad",
    ],
    "Roads": [
        "Huge pothole on the main road", "The road is broken and damaged",
        "Road digging work left incomplete", "Speed breaker is damaged",
        "Vehicles are slipping on the uneven road", "Footpath tiles are broken",
        "The street has not been repaired for months", "Accidents happen due to bad road",
    ],
    "Electricity": [
        "Power cut in our locality", "Street light is not working",
        "Transformer is sparking", "Live wire hanging from the pole",
        "Voltage fluctuation is damaging appliances", "No electricity since last night",
        "Electric pole is about to fall", "Frequent load shedding every evening",
    ],
    "Sanitation": [
        "Garbage has not been collected", "Drain is blocked and overflowing",
        "Sewage water on the road", "Bad smell from the waste dump",
        "Dustbins are full", "Mosquitoes breeding in the open drain",
        "Public toilet is very dirty", "Dead animal lying near the market",
    ],
}

URGENT_WORDS = ["fire", "accident", "accidents", "danger", "dangerous", "shock", "live wire", "sparking",
                "burst", "flood", "overflowing", "injured", "hospital", "emergency", "urgent"]
PROBLEM_WORDS = ["no", "not", "broken", "leak", "leaking", "damaged", "blocked", "dirty", "cut",
                 "pothole", "full", "bad"]
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
           "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


def embed(texts):
    vectors = get_model().encode(list(texts), normalize_embeddings=True)
    return np.asarray(vectors, dtype="float32")


@lru_cache(maxsize=1)
def get_classifier():
    texts, labels = [], []
    for label, examples in CATEGORY_EXAMPLES.items():
        texts += examples
        labels += [label] * len(examples)
    classifier = LogisticRegression(alpha=0.1, max_iter=1000)
    classifier.fit(embed(texts), labels)
    return classifier


def classify(text):
    return str(get_classifier().predict(embed([text]))[0])


def has_word(text, words):
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def days_mentioned(text):
    match = re.search(r"\b(\d+|" + "|".join(NUMBERS) + r")\s+(day|week|month)s?\b", text)
    if not match:
        return 0
    count = NUMBERS.get(match[1]) or int(match[1])
    return count * {"day": 1, "week": 7, "month": 30}[match[2]]


def urgency(text):
    text = text.lower()
    days = days_mentioned(text)
    if has_word(text, URGENT_WORDS) or days >= 3:
        return "High"
    if days >= 1 or has_word(text, PROBLEM_WORDS):
        return "Medium"
    return "Low"


def find_duplicate(text, candidates):
    """candidates: list of dicts with 'id' and 'text'. Returns (id, score) or (None, 0)."""
    if not candidates:
        return None, 0.0
    vectors = embed([row["text"] for row in candidates])
    index = faiss.IndexFlatIP(vectors.shape[1])  # inner product = cosine similarity
    index.add(vectors)
    scores, positions = index.search(embed([text]), 1)
    score = float(scores[0][0])
    if score >= DUPLICATE_THRESHOLD:
        return candidates[int(positions[0][0])]["id"], score
    return None, score
