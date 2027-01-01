import logging

from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer
)
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


logger = logging.getLogger(
    "intentwarden.pii"
)

class PIIEngine:

    def __init__(self):
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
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

        if not results:
            return text

        operators = {
            entity: OperatorConfig(
                "replace",
                {"new_value": f"[{entity}]"}
            )
            for entity in self.entities
        }

        operators["DEFAULT"] = OperatorConfig(
            "replace",
            {"new_value": "[REDACTED]"}
        )

        sanitized = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators=operators
        )

        logger.info(
            "PII_REDACTED count=%d entities=%s",
            len(results),
            sorted({
                result.entity_type
                for result in results
            })
        )

        return sanitized.text
