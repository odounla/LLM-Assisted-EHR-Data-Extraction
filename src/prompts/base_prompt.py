def _format_transcript(transcript: list[dict]) -> str:
    lines = []
    for i, turn in enumerate(transcript):
        line = f"{turn['speaker']} [turn {i}]: {turn['text']}"
        lines.append(line)
    return "\n".join(lines)



def _format_entities(entities: list[dict], filter_negated: bool) -> str:
    lines = []
    # 1. loop over the entities
    #    2. if filter_negated is True AND this entity is negated, skip it
    if filter_negated:
        entities = [e for e in entities if not e["negated"]]

    if not entities:
        return "(none)"
    #    3. build the line
    
    for e in entities:
        line = (
            f'- "{e["text"]}" | {e["label"]} | speaker: {e["speaker"]}'
            f' | turn: {e["turn_index"]} | historical: {str(e["historical"]).lower()}'
        )
        if not filter_negated:
            line += f' | negated: {str(e["negated"]).lower()}'
    #    4. add it to the list
        lines.append(line)
    

    # 5. return the lines joined with line breaks
    return "\n".join(lines)