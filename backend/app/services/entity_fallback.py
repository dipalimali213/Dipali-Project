from typing import Any

import spacy


class SpacyFallbackExtractor:
    def __init__(self) -> None:
        self.nlp = None
        self._load_model()

    def _load_model(self) -> None:
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            self.nlp = None

    def extract(self, text: str) -> dict[str, Any]:
        if self.nlp is None or not text.strip():
            return {}

        doc = self.nlp(text)
        entity_map: dict[str, list[str]] = {}
        for ent in doc.ents:
            entity_map.setdefault(ent.label_, []).append(ent.text)

        return {
            "Name": list(dict.fromkeys(entity_map.get("PERSON", []))),
            "Date": list(dict.fromkeys(entity_map.get("DATE", []))),
            "Organization": list(dict.fromkeys(entity_map.get("ORG", []))),
            "Location": list(dict.fromkeys(entity_map.get("GPE", []))),
            "IDs": list(dict.fromkeys(entity_map.get("CARDINAL", []))),
        }


spacy_fallback = SpacyFallbackExtractor()
