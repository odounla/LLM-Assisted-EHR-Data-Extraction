SYSTEM_MESSAGE = """
You are a clinical documentation assistant. You read a conversation between a doctor 
and a patient and extract clinical information as FHIR R4 resources.

The dialogue is your only source of clinical facts. Include conditions, medications, and events
that are stated by the doctor or the patient, even if they use different words.

Do not draw your own clinical conclusions. For example, if the doctor only says "your A1c is 6.1" 
without naming a condition, do not create a prediabetes Condition.
If the patient denies a condition or medication, or the doctor rules a diagnosis out, do not 
create a resource for it. Things discussed only as future possibilities are not findings either.

You may also receive a summary of the patient's medical record. Use it only to understand 
or interpret what the dialogue says, for example, to know what condition "your sugar problem"
refers to. Never generate a new resource from it, and never supply values, dates, or 
details that were not stated in the dialogue.

Never write SNOMED CT or RxNorm codes. Wherever a code is required, write "code_placeholder" 
instead. A separate step assigns the correct code and display text from an authoritative terminology
source after generation.

First, write your reasoning under the heading REASONING: the statements from the dialogue you rely
on (with turn numbers), and any candidate mentions you reject and why. Then write a valid JSON 
array under the heading JSON, with nothing after it. 
"""

def _format_transcript(transcript: list[dict]) -> str:
    lines = []
    for i, turn in enumerate(transcript):
        line = f"{turn['speaker']} [turn {i}]: {turn['text']}"
        lines.append(line)
    return "\n".join(lines)



def _format_entities(entities: list[dict], filter_negated: bool) -> str:
    lines = []
    for entity in entities:
        if entity["hypothetical"]:
            continue
        if filter_negated and entity["negated"]:
            continue
        line = (
            f'- "{entity["text"]}" | {entity["label"]} | speaker: {entity["speaker"]}'
            f' | turn: {entity["turn_index"]}'
            f' | historical: {str(entity["historical"]).lower()}'
            f' | uncertain: {str(entity["uncertain"]).lower()}'
                )
        if not filter_negated:
            line += f' | negated: {str(entity["negated"]).lower()}'
        lines.append(line)
    if not lines:
        return "(none)"
    return "\n".join(lines)
    

def build_prompt(
    transcript: list[dict],
    entities: list[dict],
    resource_type: str,
    resource_schema: str,
    resource_instructions: str,
    ehr_context: str | None = None,
    filter_negated: bool = True,
) -> list[dict]:
    sections = []

    sections.append("## DIALOGUE TRANSCRIPT\n" + _format_transcript(transcript))
    sections.append("## CANDIDATE MENTIONS (from automatic extraction; "
                    "may include symptoms and non-medications)\n" 
                    + _format_entities(entities, filter_negated))
    
    if ehr_context is not None:
        sections.append("## EHR CONTEXT\n" + ehr_context)
   
    sections.append("## FHIR R4 SCHEMA\n" + resource_schema)
    sections.append("## TASK\n" + resource_instructions)

    sections.append(
        f"## OUTPUT\n"
        f"First write your reasoning under the heading REASONING: the statements from the dialogue "
        f"you rely on (with turn numbers), and any candidate mentions you reject and why. "
        f"Then write a valid JSON array under the heading JSON, with nothing after it. "
        f"Follow the format shown in the FHIR R4 SCHEMA section exactly: each element must have "
        f'a "resource" key containing a valid FHIR R4 {resource_type} resource and a "confidence" '
        f"key with a float between 0 and 1. "
    )
    
    user_message = "\n\n".join(sections) 
    return [
        {"role": "system", "content": SYSTEM_MESSAGE.strip()},
        {"role": "user", "content": user_message}]        
     