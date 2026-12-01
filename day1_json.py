import json

finding = {
    "finding_id": "CV-001",
    "target": "Local Juice Shop",
    "category": "Missing Security Header",
    "severity": "Low",
    "status": "Pending Verification",
    "source": "Day 1 Example"
}

print(json.dumps(finding, indent=4))

with open("evidence/sample_finding.json", "w") as file:
    json.dump(finding, file, indent=4)

print("Sample finding saved successfully.")