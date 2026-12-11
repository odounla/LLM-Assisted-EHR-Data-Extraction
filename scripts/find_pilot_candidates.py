import json
import os

folder = "data/ner_output/whisper"

for file_name in os.listdir(folder):
    with open(f"{folder}/{file_name}", "r", encoding="utf-8") as file:
        ner_data = json.load(file)

    entities = ner_data["entities"]
    

    for entity in entities:
        if entity["label"] != "DISEASE":
            continue
        if entity["hypothetical"]:
            continue

        if entity["uncertain"]:
            print("UNCERTAIN", file_name, entity["text"], entity["turn_index"])

        if entity["historical"]:
            print("HISTORICAL", file_name, entity["text"], entity["turn_index"])