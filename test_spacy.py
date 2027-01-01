import spacy


nlp = spacy.load("en_core_web_lg")


text = """
John Smith works at Acorn Technologies.
He travelled from London to Amsterdam
on Monday to discuss a payment of $500.
"""

document = nlp(text)

for entity in document.ents:
    print(
        "Text:", entity.text,
        "| Type:", entity.label_,
        "| Start:", entity.start_char,
        "| End:", entity.end_char
    )
