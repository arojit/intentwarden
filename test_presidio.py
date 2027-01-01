from presidio_analyzer import AnalyzerEngine


analyzer = AnalyzerEngine()

text = """
John Smith contacted customer support
regarding a failed transaction of $500.
His registered email is john@example.com.
His contact number is +1-202-555-0142.
He currently lives in Amsterdam.
"""

# results = analyzer.analyze(
#     text=text,
#     language="en",
#     entities=[
#         "PERSON",
#         "EMAIL_ADDRESS",
#         "PHONE_NUMBER",
#         "LOCATION"
#     ]
# )


# for result in results:
#     print("Entity:", result.entity_type)
#     print("Confidence:", result.score)
#     print("Start:", result.start)
#     print("End:", result.end)
#     print(
#         "Detected value:",
#         text[result.start:result.end]
#     )
#     print()
thresholds = [
    0.3,
    0.5,
    0.7,
    0.9
]


for threshold in thresholds:

    results = analyzer.analyze(

        text=text,

        language="en",

        entities=[
            "PERSON",
            "EMAIL_ADDRESS",
            "PHONE_NUMBER",
            "LOCATION"
        ],

        score_threshold=threshold
    )

    print("\nThreshold:", threshold)

    for result in results:

        print(
            result.entity_type,
            result.score
        )
