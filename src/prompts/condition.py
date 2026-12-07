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

Diagnoses only: symptoms such as fatigue,tiredness,and pain are not Conditions,
even if they appear in the candidate list.

No duplicates: if a condition is mentioned more than once in the dialogue
or the candidate list (for example, prediabetes), generate a single Condition resource. 

Other contexts: a condition word used as part of a referral or treatment description is not a 
diagnosis. For example, "diabetes education program" is a referral name, not a finding.
A negated statement (for example, "you haven't crossed over into diabetes") is also not a 
diagnosis.

"""