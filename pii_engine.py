import logging

from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer
)
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from pseudonyms import PseudonymStore


logger = logging.getLogger(
    "intentwarden.pii"
)

class PIIEngine:

    def __init__(
        self,
        store: PseudonymStore
    ):
        self.store = store
        self.analyzer = AnalyzerEngine()
        self.entities = [
            "PERSON",
            "EMAIL_ADDRESS",
            "PHONE_NUMBER",
            "LOCATION",
            "CUSTOMER_ID"
        ]

        self.register_recognizers()

    
    def register_recognizers(self):
        pattern = Pattern(
            name="customer_id",
            regex=r"\bCUST-\d{6}\b",
            score=0.95
        )

        recognizer = PatternRecognizer(
            supported_entity="CUSTOMER_ID",
            patterns=[pattern]
        )

        self.analyzer.registry.add_recognizer(
            recognizer
        )

    def sanitize(self, text: str) -> str:
        if not isinstance(text, str):
            raise ValueError("INVALID_TEXT")

        results = self.analyzer.analyze(
            text=text,
            language="en",
            entities=self.entities,
            score_threshold=0.5
        )

        results = sorted(
            results,
            key=lambda item: item.start
        )

        parts = []
        previous_end = 0

        for result in results:
            start = result.start
            end = result.end

            # Reject invalid or overlapping spans
            if not (
                previous_end <= start < end <= len(text)
            ):

                raise ValueError(
                    "AMBIGUOUS_PII_SPAN"
                )

            # Preserve non-sensitive text
            parts.append(
                text[previous_end:start]
            )

            entity_type = result.entity_type
            original_value = text[start:end]

            if entity_type in {
                "PERSON",
                "CUSTOMER_ID"
            }:
                alias = self.store.alias(
                    entity_type,
                    original_value
                )

                replacement = f"[{alias}]"

            else:
                replacement = f"[{entity_type}]"

            parts.append(replacement)
            previous_end = end

        # Preserve remaining text
        parts.append(
            text[previous_end:]
        )

        logger.info(
            "PII_SANITIZED count=%d",
            len(results)
        )

        return "".join(parts)
