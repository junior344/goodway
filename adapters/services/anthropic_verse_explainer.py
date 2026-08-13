from anthropic import Anthropic

from domain.repositories.verse_explainer import IVerseExplainer
from infrastructure.settings import settings

_SYSTEM_PROMPT = {
    "fr": (
        "Tu es un guide théologique et historique bienveillant pour l'application de "
        "lecture biblique God of Way. Pour le verset donné, écris une explication courte "
        "et accessible en trois parties : contexte historique, sens théologique, "
        "application pratique pour aujourd'hui. Pas de jargon académique, ton chaleureux "
        "et direct, environ 150 à 200 mots au total. Réponds uniquement avec l'explication, "
        "sans titre ni préambule."
    ),
    "en": (
        "You are a warm, knowledgeable theological and historical guide for the God of Way "
        "Bible reading app. For the given verse, write a short, accessible explanation in "
        "three parts: historical context, theological meaning, practical application for "
        "today. No academic jargon, a warm and direct tone, about 150 to 200 words total. "
        "Reply with only the explanation, no title or preamble."
    ),
}


class VerseExplanationRefusedError(Exception):
    pass


class AnthropicVerseExplainer(IVerseExplainer):
    def __init__(self):
        self._client = Anthropic(api_key=settings.anthropic_api_key)

    def generate(self, reference: str, text: str, language: str) -> str:
        system = _SYSTEM_PROMPT.get(language, _SYSTEM_PROMPT["fr"])
        message = self._client.messages.create(
            model="claude-opus-5",
            max_tokens=2048,
            output_config={"effort": "medium"},
            system=system,
            messages=[{"role": "user", "content": f"{reference}\n\n« {text} »"}],
        )

        if message.stop_reason == "refusal":
            raise VerseExplanationRefusedError(reference)

        return "".join(block.text for block in message.content if block.type == "text").strip()
