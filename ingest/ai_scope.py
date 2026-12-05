"""Conservative source-text screen for OpenAlex ingestion.

This is a lexical eligibility screen, not a semantic assessment. Never use
AI-written summaries, interest scores, or broad subject labels as evidence.
"""
import re

# Explicit AI terms; bare "AI" and "intelligence" are ambiguous in other fields.
TERMS = (r"artificial[ –—-]+intelligence|generative[ –—-]+ai|large[ –—-]+language[ –—-]+models?"
         r"|machine[ –—-]+learning|deep[ –—-]+learning|neural[ –—-]+networks?"
         r"|chatgpt|gpt[ –—-]?[3456]|llms?|deepfakes?"
         r"|ai[ –—-]+(systems?|models?|tools?|agents?|tutors?|tutoring|literacy|ethics|governance|"
         r"cognitive|offloading|supported|generated|assisted|powered|driven|learning|education)"
         r"|(human|conversational|responsible|explainable|trustworthy)[ –—-]+ai")
PATTERN = r"\b(" + TERMS + r")\b"


def has_ai_evidence(title, abstract=None):
    return bool(re.search(PATTERN, (title or '') + ' ' + (abstract or ''), re.I))


def record_has_ai_evidence(record):
    index = record.get('abstract_inverted_index') or {}
    words = sorted((position, word) for word, positions in index.items() for position in positions)
    abstract = ' '.join(word for _, word in words)
    return has_ai_evidence(record.get('display_name'), abstract)
