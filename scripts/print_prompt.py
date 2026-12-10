import json
from src.prompts.base_prompt import build_prompt
from src.prompts.condition import CONDITION_SCHEMA, CONDITION_INSTRUCTIONS
file_name = "Abel832_Lubowitz58_63f00385-5bdc-66fb-5b6d-174facc56175.json"
with open(f"data/transcripts_wordlevel/{file_name}", "r", encoding="utf-8") as file:
    transcript_data = json.load(file)

turns = transcript_data["turns"]
print(len(turns))

with open(f"data/ner_output/whisper/{file_name}", "r", encoding="utf-8") as file:
    ner_data = json.load(file)

entities = ner_data["entities"]
print(len(entities))


messages = build_prompt(
    transcript=turns,
    entities=entities,
    resource_type="Condition",
    resource_schema=CONDITION_SCHEMA,
    resource_instructions=CONDITION_INSTRUCTIONS,
)
print(messages[1]["content"])
