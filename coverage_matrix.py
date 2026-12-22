import json
import os
from google import genai

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

# Prepare evidence for each paper
evidence = {}
counter = 1

fields = [
    "abstract",
    "methodology",
    "dataset",
    "results",
    "conclusion",
    "limitations"
]

for paper in papers:

    for field in fields:

        values = paper.get(field, [])

        if isinstance(values, str):
            values = [values]

        for text in values:

            if not isinstance(text, str) or not text.strip():
                continue

            evidence[f"E{counter}"] = {
                "paper_id": paper["paper_id"],
                "section": field,
                "text": text
            }

            counter += 1

# Instructions for Gemini
prompt = """
Create a research coverage matrix using only
the supplied research papers and evidence.

Identify 5 to 6 relevant research aspects,
including methodologies, evaluation approaches
and at least one combination of research aspects.

For each aspect, classify every paper as:

reported:
Evidence explicitly confirms the aspect.

not_addressed:
Evidence explicitly excludes the aspect.

unclear:
There is insufficient evidence.

Rules:
- Never treat missing information as not_addressed.
- Never assume deployment or testing was performed.
- Cite evidence IDs from the relevant paper only.
- For unclear classifications, evidence may be empty.
- For combined aspects, all components must be
  confirmed for the status to be reported.
- Return only JSON in the following format:

{
    "aspects": [
        {
            "aspect": "Research aspect",
            "coverage": [
                {
                    "paper_id": "P1",
                    "status": "reported",
                    "reason": "Explanation",
                    "evidence_ids": ["E1"]
                }
            ]
        }
    ]
}
"""

prompt += "\nResearch Papers:\n"
prompt += json.dumps(papers, indent=2)

prompt += "\nAvailable Evidence:\n"
prompt += json.dumps(evidence, indent=2)

print("Generating research coverage matrix...")

# Request AI analysis
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config={
        "response_mime_type": "application/json"
    }
)

result = json.loads(response.text)

# Verify evidence references
for aspect in result["aspects"]:

    entries = {
        item["paper_id"]: item
        for item in aspect["coverage"]
    }

    checked_coverage = []

    for paper in papers:

        paper_id = paper["paper_id"]

        item = entries.get(paper_id, {})

        status = item.get("status", "unclear")
        ids = item.get("evidence_ids", [])

        valid_statuses = [
            "reported",
            "not_addressed",
            "unclear"
        ]

        valid_evidence = (
            bool(ids)
            and all(
                eid in evidence
                and evidence[eid]["paper_id"] == paper_id
                for eid in ids
            )
        )

        # Reject unsupported classifications
        if status not in valid_statuses:
            status = "unclear"

        if status != "unclear" and not valid_evidence:
            status = "unclear"
            item["reason"] = "Insufficient valid evidence."

        checked_coverage.append({
            "paper_id": paper_id,
            "status": status,
            "reason": item.get(
                "reason",
                "Insufficient information."
            ),
            "evidence": [
                evidence[eid]
                for eid in ids
                if eid in evidence
                and evidence[eid]["paper_id"] == paper_id
            ]
        })

    aspect["coverage"] = checked_coverage

    # Calculate transparent coverage statistics
    for status in [
        "reported",
        "not_addressed",
        "unclear"
    ]:
        aspect[status + "_count"] = sum(
            1 for item in checked_coverage
            if item["status"] == status
        )

    aspect["papers_analyzed"] = len(papers)

    aspect["collection_limitations"] = (
        "Based only on supplied research papers. "
        "Other relevant studies may not be included."
    )

# Save coverage matrix
with open("coverage_result.json", "w", encoding="utf-8") as file:
    json.dump(result, file, indent=4)

# Display a readable table
print("\nRESEARCH COVERAGE MATRIX\n")

for aspect in result["aspects"]:

    print(aspect["aspect"])

    for item in aspect["coverage"]:
        print(item["paper_id"], "-", item["status"])

    print()

print("Coverage saved to coverage_result.json")