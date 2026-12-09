CONDITION_SCHEMA = """
[
  {
    "resource": {
      "resourceType": "Condition",
      "clinicalStatus": {
        "coding": [{
          "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
          "code": "active | resolved"
        }]
      },
      "verificationStatus": {
        "coding": [{
          "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
          "code": "confirmed | provisional"
        }]
      },
      "code": {
        "coding": [{
          "system": "http://snomed.info/sct",
          "code": "code_placeholder",
          "display": "<canonical condition name>"
        }],
        "text": "<exact words used in the dialogue>"
      }
    },
    "confidence": <float between 0 and 1>
  }
]
"""

CONDITION_INSTRUCTIONS = """
Extract every condition (diagnosis) that the dialogue establishes for the patient,
as FHIR R4 Condition resources.

Diagnoses only: symptoms such as fatigue, tiredness, and pain are not Conditions,
even if they appear in the candidate list.

No duplicates: if a condition is mentioned more than once in the dialogue or the candidate
list (for example, hypertension mentioned in several turns), generate a single Condition resource.

Other contexts: a condition word used as part of a referral or treatment description is not
a diagnosis. For example, "obesity management program" is a referral name, not a finding.
A negated statement (for example, "your scan shows no sign of pneumonia") is also not a diagnosis.

verificationStatus: use "confirmed" when the doctor or patient names the condition directly
("you have high blood pressure"); use "provisional" when the doctor expresses uncertainty
(for example, "it might be a thyroid problem"). An uncertain: true flag in the candidate list
is a hint, not proof.

clinicalStatus: use "active" when the condition is current (for example, "your asthma");
use "resolved" only when the dialogue states the condition is over. A historical: true flag
in the candidate list means the condition was mentioned in a past context — still set
clinicalStatus based on what the dialogue says.

confidence: set high (between 0.85 and 1.0) when the doctor or patient names the condition directly;
lower (between 0.5 and 0.85) when the dialogue implies the condition without stating it directly.
"""