from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer
)


analyzer = AnalyzerEngine()

customer_pattern = Pattern(
    name="customer_id_pattern",
    regex=r"\bCUST-\d{6}\b",
    score=0.95
)

customer_recognizer = PatternRecognizer(
    supported_entity="CUSTOMER_ID",
    patterns=[
        customer_pattern
    ]
)

analyzer.registry.add_recognizer(
    customer_recognizer
)

text = """
Customer CUST-104829 requested
a refund for a failed transaction.
"""

results = analyzer.analyze(
    text=text,
    language="en",
    entities=["CUSTOMER_ID"]
)

for result in results:
    print(
        "Entity:", result.entity_type,
        "Score:", result.score,
        "Value:", text[result.start:result.end]
    )
