# M3 Pipeline — Full Spec

**Date:** 2026-11-13 (revision 2; first version 2026-10-29)
**Status:** NER complete and validated for both sources on the 620-encounter corpus. Prompt specs for Condition and MedicationStatement revised. Next: generation pilot (Condition only, transcript only, 5 encounters).

---

## What changed in this revision

| Area | Before | Now |
|---|---|---|
| Corpus | 641 encounters | 620 encounters, one per patient, each with its Synthea record |
| Speaker labels | `SPEAKER_00`/`SPEAKER_01`, roles resolved in `fhir_pipeline.py` | `DOCTOR`/`PATIENT` everywhere; roles assigned in `align.py` |
| NER labels | CONDITION, MEDICATION, PROCEDURE | DISEASE, CHEMICAL, LAB, VITAL as the code outputs them; no PROCEDURE entities |
| NER processing | "Concatenate all turns" | One turn at a time |
| Condition codes | UMLS API | Synthea-derived table first, UMLS as fallback |
| Lookup fallback | Best-ranked match always accepted | Accepted only above a similarity threshold |
| Scoring reference | Whole Synthea record | What the dialogue states |
| Prompt output | "JSON only" while asking for step-by-step thinking | Reasoning section, then JSON |
| Condition prompt | One Condition per entity | Diagnoses only; symptoms excluded |
| Paths | `data/pipeline/ner_output/` | `data/ner_output/` |

---

## Open decisions

These need a decision before the full run. The recommended option is applied in the rest of this spec.

| # | Decision | Recommended | Who decides |
|---|---|---|---|
| 1 | How the scoring reference is built | Automatic matching of record items against the gold dialogue for all encounters, plus a hand-annotated sample of 50 to measure its accuracy | Advisor |
| 2 | Is the NER entity list a checklist or a limit? | Checklist: the model may add an item stated in the transcript that NER missed | Own decision; report it |
| 3 | Reasoning output | The model writes its reasoning first, then the JSON | Own decision |
| 4 | Which models are reported | GPT-4o and Llama 3 70B. The dialogue-generation model is not reported as the only model, because it wrote the dialogues | Advisor |
| 5 | Size of the paid run | Measure cost on the 5-encounter pilot. If 620 does not fit the budget, use a fixed 250-encounter subset | Own decision after the pilot |
| 6 | Clinician checks | See "Pending clinician check" | Clinician |

---

## Open issues — resolved

| # | Issue | Resolution |
|---|---|---|
| 1 | Code assignment | The LLM outputs names only. `umls_lookup.py` assigns codes after generation. Conditions: Synthea table, then UMLS. Medications: RxNorm. A match below the similarity threshold is left empty and flagged. |
| 2 | Three conditions | `audio_only`, `multimodal`, `gold_transcript` (table below) |
| 3 | historical → inactive | Default to `active`. Use `note` for "history of" language, verbatim only. `remission` maps to FHIR `remission`. **Clinician check required.** |
| 4 | Negation filtering scope | Filter before the LLM for all resources except medications. Document in the Evaluation chapter. FHIR `refuted` is not used; documented scope decision. |
| 5 | Speaker labels | Keep `DOCTOR`/`PATIENT`. M2 and the gold scripts already use them. |
| 6 | 642 vs 641 files | The extra file was a leftover TTS test file; excluded. |
| 7 | Encounters without a record | 21 dialogues had no file-matched Synthea bundle (6 duplicate patients, 9 renamed bundles, 6 missing). All set aside in `data/_excluded/orphans/`. |

## Pending clinician check (ask all in one conversation)

1. `historical=true` → `clinicalStatus="active"`: is this the right default for chronic endocrinology conditions?
2. "used to take [medication]" → `status="completed"`: is `completed` correct, or `stopped`?
3. Condition `category`: `encounter-diagnosis` for everything, or `problem-list-item` for chronic conditions already on the chart?
4. Symptoms (pain, fatigue, dizziness): confirm they should not become Condition resources.

---

## Confirmed decisions

- **Corpus:** 620 encounters, one per patient. Each has a dialogue (`.txt`), audio (`.mp3`), word-level transcript, NER output for both sources, and a Synthea bundle with the same file name.
- **NER:** Hybrid (rules + scispaCy + medspaCy), then the LLM for FHIR structuring.
- **NER runs twice:** on Whisper transcripts (`data/ner_output/whisper/`, shared by `audio_only` and `multimodal`) and on gold dialogue scripts (`data/ner_output/gold/`, used only by `gold_transcript`).
- **NER is per turn:** each turn is processed separately, so every entity keeps its speaker and turn, and a negation cannot cross into the next speaker's turn.
- **Code and display assignment:** after generation, by lookup. The LLM never generates codes or display text, and no code table is written by hand.
- **Models:** GPT-4o (primary) and Llama 3 70B through Together.ai (open-weight baseline), run in parallel.
- **Three conditions:** `audio_only`, `multimodal`, `gold_transcript`.
- **EHR context rule (all resource prompts):** EHR context confirms or adds detail to items already mentioned in the encounter. It is never a source of new FHIR resources.
- **Prompts:** one prompt per resource type (5 per encounter), each with a reasoning section followed by JSON.
- **Negation filtering:** filter before the LLM for all resource types except medications.
- **Speaker labels:** `DOCTOR`/`PATIENT` throughout. In M2, `align.py` assigns roles by content (the doctor says "you/your" more, the patient says "I/my/me" more). Gold scripts carry their true labels. The difference between the two is part of what `gold_transcript` measures.
- **Reproducibility:** temperature 0; exact model identifier recorded per run; every raw response saved with its prompt, model name and timestamp; prompts versioned in the repository.

---

## Three conditions

| Condition | Input | What it measures |
|---|---|---|
| `audio_only` | Whisper transcript + entities from `ner_output/whisper/` | The real pipeline from speech |
| `multimodal` | Whisper transcript + entities from `ner_output/whisper/` + Synthea record context | Value added by the prior record |
| `gold_transcript` | Gold dialogue script + entities from `ner_output/gold/` | Cost of the audio stage: speech recognition, diarization and role assignment together |

**Why gold_transcript, not text_only:**
`text_only` cannot capture anything from the current visit, so its score on new facts is near zero by design. `gold_transcript` vs `audio_only` isolates the audio stage.

**Naming note:** In the thesis, describe `audio_only` as "the transcript from audio". The funding award uses the names audio-only / text-only / audio+text; use those names in reports to the department.

**Measured so far (NER level, Whisper vs gold, 620 encounters):** entity recall 97.3%, precision 97.3% (exact text match), speaker agreement on matched entities 99.3%. Most mismatches are drug names spelled differently by Whisper.

---

## Evaluation reference

The Synthea record is a superset of the dialogue. In one test encounter the record context lists 17 conditions and the dialogue discusses about 4. Scoring against the whole record would count every unmentioned item as an omission.

**Reference for an encounter = the record items that the dialogue states.**

| Situation | Counted as |
|---|---|
| Stated in the dialogue, output by the model | Correct |
| Stated in the dialogue, not output | Omission |
| Not stated, not in the record, output | Fabrication |
| In the record only, output (`multimodal`) | Copied from the record (violates the EHR context rule) |

Building the reference: see open decision 1.

---

## File structure

```
src/
├── corpus/                      ← M1, complete
├── pipeline/
│   ├── transcribe.py            ← exists (Whisper large-v3 via MLX, word timestamps)
│   ├── diarize.py               ← exists (pyannote 3.1, two speakers)
│   ├── align.py                 ← exists (word-level alignment, roles by content)
│   ├── audio_pipeline.py        ← exists, complete (M2)
│   ├── ner_pipeline.py          ← exists (entity extraction; values and doses still to add)
│   ├── umls_lookup.py           ← NEW (post-LLM code + display assignment)
│   ├── fhir_pipeline.py         ← NEW (LLM orchestration)
│   ├── fhir_validator.py        ← NEW
│   └── pipeline_runner.py       ← NEW
│
└── prompts/
    ├── __init__.py
    ├── base_prompt.py           ← NEW
    ├── condition.py             ← SPEC COMPLETE (revised)
    ├── medication_statement.py  ← SPEC COMPLETE (revised)
    ├── observation.py           ← next
    ├── care_plan.py
    └── procedure.py

scripts/
├── run_ner_gold.py              ← exists (NER on the gold scripts)
├── build_snomed_table.py        ← exists (condition codes from Synthea bundles)
├── repair_transcript_spacing.py ← one-time repair, kept as a record
└── repair_speaker_labels.py     ← one-time repair, kept as a record

config/
└── snomed_conditions.json       ← 253 conditions with SNOMED codes, from the Synthea records

data/
├── corpus/                      ← 620 .txt + 620 .mp3
├── transcripts_wordlevel/       ← 620 transcripts (M2 output)
├── ner_output/
│   ├── whisper/                 ← shared by audio_only and multimodal
│   └── gold/                    ← used only by gold_transcript
├── _excluded/                   ← test file and 21 encounters without a record
└── pipeline/
    ├── audio_only/
    │   ├── raw_responses/       ← every model response, with prompt and model name
    │   ├── fhir_gpt4o/
    │   ├── fhir_llama/
    │   ├── fhir_validated/
    │   └── disagreements/
    ├── multimodal/              ← same subfolders
    ├── gold_transcript/         ← same subfolders
    └── ablation/
        └── condition_diffs/     ← audio_only vs gold_transcript (audio-stage effect)
                                    audio_only vs multimodal (record context effect)
```

**What feeds M4 from M3:**

| Signal | Source |
|---|---|
| Model disagreement | `{condition}/disagreements/` across all three conditions |
| Audio-stage error propagation | `ablation/condition_diffs/` — audio_only vs gold_transcript |
| Record context value | `ablation/condition_diffs/` — audio_only vs multimodal |
| Reference mismatch | `fhir_validated/` vs the dialogue-stated reference (not the whole record) |

---

## Build order

1. `ner_pipeline.py` — entity extraction ← **done**; value, unit, dose and frequency extraction still to add
2. Generation pilot — Condition only, `audio_only`, 5 encounters ← **next**; also measures cost per encounter
3. `prompts/base_prompt.py` — context injection
4. `prompts/condition.py` — Condition resource
5. `prompts/medication_statement.py` — MedicationStatement
6. `prompts/observation.py` — next spec (needs lab values from NER)
7. `prompts/care_plan.py`
8. `prompts/procedure.py`
9. `fhir_pipeline.py` — parallel LLM orchestration
10. `umls_lookup.py` — post-LLM code + display assignment
11. `fhir_validator.py` — HAPI + terminology validation
12. `pipeline_runner.py` — batch orchestrator with skip/resume

**Pre-build action:** Set up a UMLS UTS account (free) before building `umls_lookup.py`. RxNorm through the RxNav API is open; no account needed.

**Cost note:** 5 prompts × 620 encounters × 3 conditions × 2 models = 18,600 calls, and each call includes the transcript. The funding was sized for 250 encounters. Measure on the pilot before any full run.

---

## `src/pipeline/ner_pipeline.py` — IMPLEMENTED (values and doses pending)

### Purpose
Extract clinical entities from transcripts. Runs on Whisper transcripts (output shared by `audio_only` and `multimodal`) and on gold dialogue scripts (output used only by `gold_transcript`).

### How it is run
```python
# Whisper transcripts
NERPipeline().process_all("data/transcripts_wordlevel", "data/ner_output/whisper", "whisper")

# Gold scripts: scripts/run_ner_gold.py parses DOCTOR:/PATIENT: lines into turns,
# then calls process_encounter(turns, encounter_id, "gold")
```
`process_all(input_dir, output_dir, source, force=False)` skips existing output unless `force=True` and reports processed, skipped and failed.

### Dependencies
```
scispacy
en_ner_bc5cdr_md      ← DISEASE and CHEMICAL
medspacy              ← ConText: negation, uncertainty, historical, hypothetical
```
`en_ner_bc5cdr_md` does not cover labs or vitals; that is why the custom `EntityRuler` exists. Runs in `.venv-nlp`, separate from the M2 environment.

### Input
```json
{
  "encounter_id": "Abel832_Lubowitz58_...",
  "turns": [
    {"speaker": "DOCTOR", "text": "Your hemoglobin A1c came back at 5.85%."},
    {"speaker": "PATIENT", "text": "I have not been taking the metformin."}
  ]
}
```
`turn_index` is the position of the turn in the list, starting at 0.

### Output
`data/ner_output/whisper/{encounter_id}.json` or `data/ner_output/gold/{encounter_id}.json`
```json
{
  "encounter_id": "Abel832_Lubowitz58_...",
  "source": "whisper",
  "entities": [
    {
      "text": "hemoglobin A1c", "label": "LAB",
      "speaker": "DOCTOR", "turn_index": 4,
      "negated": false, "uncertain": false, "historical": false, "hypothetical": false
    }
  ]
}
```
To add: `value` (number) and `unit` on LAB and VITAL; `drug_dose` and `drug_frequency` on CHEMICAL.

### Entity schema

| Label | Maps to resource | Attributes now | To add |
|---|---|---|---|
| `DISEASE` | Condition | text, speaker, turn_index, negated, uncertain, historical, hypothetical | — |
| `CHEMICAL` | MedicationStatement | same | drug_dose, drug_frequency |
| `LAB` | Observation | same | value (number), unit |
| `VITAL` | Observation | same | value (number), unit |

There are no PROCEDURE entities: neither the model nor the rules detect procedures. `procedure.py` will work from the transcript alone (decide when that prompt is specified).

### Processing steps

**Step 1 — Model setup (once at init)**
- Load `en_ner_bc5cdr_md`
- Add an `EntityRuler` before the NER component, so rule labels take priority
- Add the medspaCy `context` component last, so it sees every entity

**Step 2 — EntityRuler patterns (case-insensitive)**

Labs: `HbA1c, A1c, hemoglobin A1c, glucose, TSH, free T4, creatinine, eGFR, LDL, HDL, triglycerides`

Vitals: `blood pressure, weight, BMI, heart rate`

**Step 3 — Per-turn processing**
- Normalize `pre-diabetes` / `pre diabetes` to `prediabetes` before the pipeline runs (the tokenizer splits on the hyphen)
- Run each turn's text through: EntityRuler → NER → ConText
- Record `speaker` and `turn_index` on each entity
- Map `is_negated`, `is_uncertain`, `is_historical`, `is_hypothetical`

**Step 4 — Post-processing (to add)**
- LAB/VITAL: extract the number and unit that follow the entity (`%`, `mg/dL`, `mmol/L`, `mmHg`, `lbs`, `kg`); cast the value to `float`
- CHEMICAL: extract dose and frequency from the following tokens
- Deduplicate on `(text, label, turn_index)`
- Filter `len(text) < 3`

**Step 5 — Output**
- Write JSON to the output directory; skip if it exists

### Known behavior (handle in the prompts, not in NER)
- Symptoms are labeled DISEASE ("pain" 1,228 times, "fatigue", "dizziness", "cough")
- Not every CHEMICAL is a medication ("alcohol"; "iron" and "B12" as lab tests)
- Synonyms appear as separate entities ("a1c" / "hemoglobin a1c"; "tylenol" / "acetaminophen")
- "weight" is over-matched as a VITAL
- ASR misspellings pass through ("clavulinate", "cefalexin", "lisinoprol")
- Unexplained: the Whisper output has about 110 more "prediabetes" entities than the gold output

### Acceptance criteria

| Criterion | Status |
|---|---|
| Negation: "No history of anemia" → `anemia`, `negated=true` | Met |
| Lab detected: "hemoglobin A1c" → `label=LAB` | Met |
| Speaker and turn recorded on every entity | Met |
| Skip/resume: output exists → skipped | Met |
| Lab value: "A1c came back at 5.85%" → `value=5.85` (number), `unit="%"` | Not yet implemented |
| Medication + dose: "metformin 500mg twice daily" → `drug_dose="500mg"`, `drug_frequency="twice daily"` | Not yet implemented |
| Historical: "history of hypertension" → `historical=true` | Not yet tested |
| F1 ≥ 0.85 on 50 held-out encounters **against the dialogue-stated reference** | Not yet measured |

### Evaluation note
Negated CHEMICAL entities are passed to the LLM with `negated=true`; they are not filtered. For all other labels, negated entities are filtered. Negation-error evaluation covers the NER stage for non-medication entities and the LLM stage for medications. Document both scopes in the Evaluation chapter.

---

## `src/prompts/base_prompt.py` — SPEC COMPLETE (revised)

### Interface
```python
def build_prompt(
    transcript: list[dict],
    entities: list[dict],
    resource_type: str,
    resource_schema: str,
    resource_instructions: str,
    ehr_context: dict | None,
    filter_negated: bool = True,    # False for medication_statement only
) -> list[dict]:
```

`transcript` and `entities` are always required; all three conditions provide both.

### Three conditions

| Condition | transcript | entities source | ehr_context |
|---|---|---|---|
| `audio_only` | Whisper transcript | `ner_output/whisper/` | `None` |
| `multimodal` | Whisper transcript | `ner_output/whisper/` | Filtered Synthea record context |
| `gold_transcript` | Gold dialogue script | `ner_output/gold/` | `None` |

### EHR context rule
EHR context confirms or adds detail to items already mentioned in the encounter. It is never a source of new FHIR resources. Enforced in the system message and repeated in each resource prompt's instructions.

### EHR context formatting
```python
def _format_ehr_context(bundle: dict) -> str:
    # extract only: clinical conditions, active medications, recent labs
    # return compact readable text, not raw FHIR JSON
```
Filters to apply (the current extractor passes everything):
- Drop social and administrative findings (employment, education, "medication review due", social isolation and similar)
- Drop resolved acute conditions (old infections, injuries)
- Keep only active medications and the most recent value per lab

Passing the full record would change what `multimodal` measures and raise token costs.

### System message
```
You are a clinical documentation assistant specializing in FHIR R4 resource
generation for endocrinology outpatient encounters. Extract information from
the provided clinical data and generate valid FHIR R4 JSON.
Do not infer information not explicitly stated in the input.
Use EHR context only to add detail to resources derived from the encounter —
do not create new resources from the EHR context alone.
Do not assign terminology codes or display text — use "code_placeholder" for
all coding.code values. Codes and display text will be assigned by a separate
lookup step.
```

### User message sections (assembled conditionally)
```
## DIALOGUE TRANSCRIPT
DOCTOR [turn 0]: ...
PATIENT [turn 1]: ...

## CANDIDATE MENTIONS (from automatic extraction; may include symptoms and non-medications)
- "prediabetes" | DISEASE | speaker: DOCTOR | turn: 6 | historical: false

## EHR CONTEXT              ← only if ehr_context is not None
{output of _format_ehr_context}

## FHIR R4 SCHEMA
{resource_schema}

## TASK
{resource_instructions}

## OUTPUT
First write your reasoning under the heading "REASONING".
Then write the heading "JSON" followed by a JSON array of FHIR R4
{resource_type} resources and nothing after it.
Use "code_placeholder" for all coding.code values.
```

### Key rules
- `filter_negated=True`: filter negated entities before formatting (all resources except medications)
- `filter_negated=False`: include all entities with their `negated` flag (medications only)
- `ehr_context=None` → no `## EHR CONTEXT` section (not an empty one)
- Transcript as flat text, not JSON
- The entity list is a checklist, not a limit (open decision 2)
- The parser reads only the text after the "JSON" heading; the reasoning is saved with the raw response
- The LLM never outputs codes or display text

---

## `src/prompts/condition.py` — SPEC COMPLETE (revised)

### Interface
```python
def build(
    transcript: list[dict],
    entities: list[dict],
    ehr_context: dict | None = None,
) -> list[dict]:
```

### FHIR R4 Condition schema
```json
{
  "resourceType": "Condition",
  "id": "<encounter_id>-condition-<n>",
  "clinicalStatus": {
    "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                "code": "<active | recurrence | relapse | inactive | remission | resolved>"}]
  },
  "verificationStatus": {
    "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                "code": "<confirmed | unconfirmed>"}]
  },
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category",
                             "code": "encounter-diagnosis"}]}],
  "code": {
    "coding": [{"system": "http://snomed.info/sct", "code": "code_placeholder"}],
    "text": "<condition name as stated in dialogue>"
  },
  "subject": {"reference": "Patient/<patient_id>"},
  "note": [{"text": "<verbatim phrase from dialogue — only if present>"}]
}
```
`<patient_id>` is the patient UUID, the last part of the encounter file name.

### Instructions
```
Generate one FHIR R4 Condition resource per diagnosis explicitly stated
in this encounter. Think step by step:

1. Review the candidate mentions labeled DISEASE, then read the transcript.
   - Keep a mention only if it is a diagnosis or a named medical condition
     (for example prediabetes, anemia, hypertension).
   - Do not create a Condition for a symptom or complaint (for example pain,
     fatigue, dizziness, cough), unless the clinician states it as a diagnosis.
   - If the transcript states a diagnosis that is missing from the candidate
     list, include it.
   - Use EHR context only to confirm or add detail to conditions already
     stated in the encounter — never as a source of new Condition resources.

2. For each condition:
   a. Determine clinicalStatus:
      - "active"    → default for any condition mentioned without resolution language
      - "remission" → only if the dialogue explicitly says "in remission"
      - "resolved"  → only if the dialogue explicitly says "resolved" or "cured"
      - "inactive"  → only if the dialogue explicitly says "no longer active"
      Note: "history of X" does NOT mean inactive — default to active.
   b. Confirmed or uncertain?
      → confirmed:  verificationStatus = "confirmed"
      → uncertain:  verificationStatus = "unconfirmed"
   c. Use "code_placeholder" for coding.code. Do not generate codes or display text.
   d. If the dialogue contains exact language about the condition (e.g. "history
      of hypertension"), copy that phrase verbatim into the note field.
      Do not paraphrase or generate new text.

3. Do not include conditions that the dialogue negates ("it wasn't full
   diabetes yet"). Negated candidates were already removed from the list.
4. Create one resource per condition, even if it is mentioned several times.
5. Do not infer conditions not explicitly stated in the encounter.
```

### Acceptance criteria
- Active: "prediabetes", `historical=false` → `clinicalStatus="active"`
- Historical: "history of hypertension", `historical=true` → `clinicalStatus="active"`, `note[0].text="history of hypertension"`
- Remission: dialogue says "in remission" → `clinicalStatus="remission"`
- Uncertain: `uncertain=true` → `verificationStatus="unconfirmed"`
- Symptom: "pain" or "fatigue" in the candidate list, not stated as a diagnosis → no resource
- Program name: "diabetes education program" → no Condition for diabetes from that phrase
- Missed by NER: diagnosis stated in the transcript but absent from the candidates → resource generated
- Duplicates: a condition mentioned three times → one resource
- EHR context does not create new resources: condition in the record but not in the dialogue → no resource
- No hallucination: no condition in the input → `[]`
- No codes or display generated

### Pending
Confirm `historical → active`, the `category` value and the symptom rule with a clinician.

---

## `src/prompts/medication_statement.py` — SPEC COMPLETE (revised)

### Key deviation — negation handling
Negated CHEMICAL entities are **not** filtered before the LLM (`filter_negated=False`). The `negated=true` flag is a hint for the LLM to resolve from the transcript — not an automatic mapping to `not-taken`.

### Interface
```python
def build(
    transcript: list[dict],
    entities: list[dict],         # includes negated CHEMICAL entities
    ehr_context: dict | None = None,
) -> list[dict]:
```

### FHIR R4 MedicationStatement schema
```json
{
  "resourceType": "MedicationStatement",
  "id": "<encounter_id>-medstmt-<n>",
  "status": "<active | completed | intended | stopped | not-taken | on-hold | unknown>",
  "medicationCodeableConcept": {
    "coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "code_placeholder"}],
    "text": "<medication name as stated in dialogue>"
  },
  "subject": {"reference": "Patient/<patient_id>"},
  "informationSource": {"reference": "Patient/<patient_id>"},
  "dosage": [{
    "text": "<free text dosage if mentioned>",
    "timing": {"repeat": {"frequency": 2, "period": 1, "periodUnit": "d"}},
    "doseAndRate": [{"doseQuantity": {
      "value": 500,
      "unit": "mg",
      "system": "http://unitsofmeasure.org",
      "code": "mg"
    }}]
  }]
}
```

Notes:
- `value`, `frequency`, `period` are **numeric, not strings**
- `display` is omitted from `coding`; filled by `umls_lookup.py`
- `doseQuantity` requires both `unit` (human-readable) and `code` (UCUM); the FHIR validator checks both
- `informationSource`: when the PATIENT reports the medication, `{"reference": "Patient/<patient_id>"}`. When the DOCTOR prescribes or confirms it, `{"display": "Clinician"}`, because the pipeline has no practitioner identifier
- Insulin units: verify the correct code against the UCUM specification before use (`[iU]` is the international unit; `U` is defined as the enzyme unit)

### Instructions
```
Generate one FHIR R4 MedicationStatement per medication explicitly mentioned
in this encounter. Think step by step:

1. Review the candidate mentions labeled CHEMICAL, including those with
   negated=true, then read the transcript.
   - Keep a mention only if it is a medication or supplement the patient
     takes, took, or is being prescribed.
   - Do not create a resource for a substance mentioned in another sense
     (for example alcohol use, or "iron" and "B12" as lab tests being ordered).
   - Treat a brand name and its generic name as one medication.
   - Use EHR context only to confirm or add detail to medications already
     mentioned in the encounter — never as a source of new resources.

2. For each medication, determine status by reading the transcript context:
   - If negated=true: check what is negated in the transcript.
     → Patient is not taking the medication → status = "not-taken"
     → Negation applies to something else (side effects, allergies, etc.)
        and patient is taking the medication → status = "active"
     → Medication mentioned only in negated context and patient is not
        taking it (e.g. "no allergy to penicillin") → generate no
        MedicationStatement for this entity
   - Explicitly stopped → status = "stopped"
   - Newly prescribed this visit → status = "intended"
   - Currently taking, confirmed → status = "active"
   - "used to take" / "was on" → status = "completed"
   - On hold per clinician → status = "on-hold"
   - Historical mention, unclear if current → status = "unknown"

3. Determine informationSource from the speaker label of the turn:
   - PATIENT reports → {"reference": "Patient/<patient_id>"}
   - DOCTOR prescribes or confirms → {"display": "Clinician"}

4. Populate dosage from entity attributes:
   - If drug_dose present: populate doseQuantity (numeric value, unit, UCUM code)
   - If drug_frequency present: populate timing.repeat (numeric values)
   - Omit dosage entirely only if both drug_dose and drug_frequency are null
   - If only one is present, include only that subfield

5. Use "code_placeholder". Do not generate display text.
6. Do not infer medications not explicitly stated in the input.
```

### Status mapping reference

| Dialogue language | FHIR status |
|---|---|
| "I have not been taking..." | `not-taken` |
| "No side effects from [medication]" | `active` |
| "No allergy to [medication]", not taking it | no MedicationStatement |
| "I stopped taking..." | `stopped` |
| "I am prescribing..." / "start taking..." | `intended` |
| "I am taking..." / "she takes..." | `active` |
| "used to take..." / "was on..." | `completed` |
| "holding the medication" | `on-hold` |
| Historical mention, unclear if current | `unknown` |

### Frequency mapping reference

| Dialogue language | timing.repeat |
|---|---|
| "once daily" | frequency=1, period=1, periodUnit="d" |
| "twice daily" / "BID" | frequency=2, period=1, periodUnit="d" |
| "three times daily" / "TID" | frequency=3, period=1, periodUnit="d" |
| "once weekly" | frequency=1, period=1, periodUnit="wk" |
| "every 12 hours" | frequency=1, period=12, periodUnit="h" |

### UCUM unit reference

| Drug unit | UCUM code |
|---|---|
| milligrams | `mg` |
| micrograms | `ug` |
| millilitres | `mL` |
| insulin units | verify against UCUM before use — not "units" |

### Acceptance criteria
- Active with dose: `negated=false`, `drug_dose="500mg"`, `drug_frequency="twice daily"` → `status="active"`, `value=500` (numeric), `code="mg"`, `frequency=2`
- Not-taken: `negated=true`, transcript "I have not been taking my metformin" → `status="not-taken"`, entity not dropped
- Negation on side effects: `negated=true`, transcript "no side effects from metformin" → `status="active"`
- No MedicationStatement: `negated=true`, transcript "no allergy to penicillin" → no resource generated
- Stopped: "I stopped taking lisinopril" → `status="stopped"`
- Completed: "she used to take metformin" → `status="completed"`
- Intended: "I am going to start you on semaglutide" → `status="intended"`
- Partial dosage — dose only: `drug_dose="50mcg"`, `drug_frequency=null` → `doseQuantity` present (`value=50`, `unit="ug"`, `code="ug"`), `timing` omitted
- No dosage: both null → `dosage` omitted entirely
- Non-medication: "alcohol", or "iron" ordered as a lab test → no resource
- Brand and generic: "Tylenol" and "acetaminophen" in one encounter → one resource
- EHR context does not create new resources
- No hallucination → `[]`
- No codes or display generated

### Pending
Confirm "used to take" → `completed` vs `stopped` with a clinician.

### Methods chapter note
`status="intended"` for new prescriptions is a documented simplification — full FHIR uses `MedicationRequest`. Note in Methods.

---

## `src/pipeline/umls_lookup.py` — SPEC TODO

### Purpose
Runs after the LLM. Replaces `"code_placeholder"` with authoritative codes and fills `display` text.

### Sources
- **Conditions:** `config/snomed_conditions.json` first (built from the Synthea records, so codes match the reference; for example prediabetes = 714628002). UMLS API for conditions not in the table; requires a free UTS account.
- **Medications:** RxNorm through the RxNav API; open, no account needed. Use approximate matching, because ASR misspells drug names.

### Lookup rule
1. Exact name match (case-insensitive, after normalization) → use the code and display
2. No exact match → take the best-ranked match **only if its similarity is at or above a fixed threshold**; record the score and set `_code_status: "approximate"`
3. Below the threshold or no match → leave `code` empty, set `_code_status: "unresolved"`, count in the metrics

The threshold is chosen on a small hand-checked sample and reported. A wrong code from the lookup is counted separately from model errors.

---

## `src/prompts/observation.py` — TODO

Depends on lab values and units from NER (not yet extracted).

## `src/prompts/care_plan.py` — TODO

## `src/prompts/procedure.py` — TODO

No PROCEDURE entities exist; decide whether this prompt works from the transcript alone.

## `src/pipeline/fhir_pipeline.py` — TODO

### Known responsibilities
- Build the prompt for each resource type and condition, call each model, parse the text after the "JSON" heading
- Save every raw response with its prompt, model identifier and timestamp
- Skip encounters that already have output
- Speaker roles are **not** resolved here; transcripts already carry DOCTOR/PATIENT

### To specify
- What counts as a disagreement between the two models, and what is written to `disagreements/`
- How `fhir_validated/` is produced when the models disagree

## `src/pipeline/fhir_validator.py` — TODO

## `src/pipeline/pipeline_runner.py` — TODO
