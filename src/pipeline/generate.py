import json
from pathlib import Path
from src.prompts.base_prompt import build_prompt
from src.prompts.condition import CONDITION_SCHEMA, CONDITION_INSTRUCTIONS
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

def call_model(messages: list[dict], model: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )
    return response.choices[0].message.content



def generate_one(encounter_id: str, model: str) -> str:
    # 1. load the transcript turns and the entities (copy from print_prompt.py)
    # 2. build the messages with build_prompt (same call as print_prompt.py)
    file_name = f"{encounter_id}.json"
    with open(f"data/transcripts_wordlevel/{file_name}", "r", encoding="utf-8") as file:
        transcript_data = json.load(file)

    turns = transcript_data["turns"]
        

    with open(f"data/ner_output/whisper/{file_name}", "r", encoding="utf-8") as file:
        ner_data = json.load(file)

    entities = ner_data["entities"]


    messages = build_prompt(
        transcript=turns,
        entities=entities,
        resource_type="Condition",
        resource_schema=CONDITION_SCHEMA,
        resource_instructions=CONDITION_INSTRUCTIONS,
        )
    # 3. call the model
    raw = call_model(messages, model)
    # 4. save the raw answer to data/generations/<model>/audio_only/<encounter_id>.txt
    safe_model = model.replace(":", "-")
    out_dir = Path("data/generations") / safe_model / "audio_only"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{encounter_id}.txt").write_text(raw, encoding="utf-8")
    # 5. return the raw answer
    return raw


def parse_output(raw: str) -> dict:
    lines = raw.splitlines()

    # 1. find the index of the JSON heading line
    heading_index = None  
    for index, line in enumerate(lines):
        if line.strip("# ") == "JSON":
            heading_index = index
            break
    if heading_index is None:
        return {"ok": False, "error": "no JSON heading"}
    json_text = "\n".join(lines[heading_index + 1:])
    json_text = json_text.replace("```json", "").replace("```", "").strip()
    try:
        parsed = json.loads(json_text)
    except json.JSONDecodeError:
        return {"ok": False, "error": "invalid JSON"}

    if not isinstance(parsed, list):
        return {"ok": False, "error": "wrong shape"}

    for item in parsed:
        if not isinstance(item, dict) or "resource" not in item or "confidence" not in item:
            return {"ok": False, "error": "wrong shape"}
        
    return {"ok": True, "data": parsed}
   


if __name__ == "__main__":
    raw = Path("data/generations/llama3.2-3b/audio_only/Abel832_Lubowitz58_63f00385-5bdc-66fb-5b6d-174facc56175.txt").read_text(encoding="utf-8")
    result = parse_output(raw)
    print(result["ok"])
    print(len(result.get("data", [])))