"""Faux modèle déterministe : permet de tester sans GPU ni clé d'API."""

import hashlib

QUESTIONS = (
    "What did you expect this code to return, and what does it return?",
    "Which line runs just before the result becomes wrong?",
    "What values does your loop variable take on the last iteration?",
    "Can you find a small input for which your code fails?",
)


class FakeProvider:
    """Même prompt en entrée, même réponse en sortie."""

    def generate(self, prompt: str) -> str:
        digest = hashlib.sha256(prompt.encode("utf-8")).digest()
        return QUESTIONS[digest[0] % len(QUESTIONS)]
