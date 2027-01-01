from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


analyzer = AnalyzerEngine()

anonymizer = AnonymizerEngine()

text = """
John Smith requested a refund of $500.
His email is john@example.com.
He lives in Amsterdam.
"""

results = analyzer.analyze(
    text=text,
    language="en",
    entities=[
        "PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "LOCATION"
    ]
)


sanitized = anonymizer.anonymize(
    text=text,
    analyzer_results=results,
    operators={
        "PERSON": OperatorConfig(
            "replace",
            {"new_value": "[PERSON]"}
        ),
        "EMAIL_ADDRESS": OperatorConfig(
            "replace",
            {"new_value": "[EMAIL]"}
        ),
        "PHONE_NUMBER": OperatorConfig(
            "replace",
            {"new_value": "[PHONE]"}
        ),
        "LOCATION": OperatorConfig(
            "replace",
            {"new_value": "[LOCATION]"}
        ),
        "DEFAULT": OperatorConfig(
            "replace",
            {"new_value": "[REDACTED]"}
        )
    }
)

print("Sanitized text:")

print(sanitized.text)
