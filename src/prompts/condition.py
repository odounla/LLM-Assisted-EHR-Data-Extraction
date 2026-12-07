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
          "display": "<condition name>"
        }],
        "text": "<words used in the dialogue>"
      }
    },
    "confidence": <number between 0 and 1>
  }
]
"""