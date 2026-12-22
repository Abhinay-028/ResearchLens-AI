import json
import os
from google import genai

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

with open("sample_papers.json", "r") as file:
    papers = json.load(file)

# Assign an evidence ID to each limitation
evidence = {}
counter = 1

for paper in papers:
    for limitation in paper["limitations"]:
        evidence[f"E{counter}"] = {
            "paper_id": paper["paper_id"],
            "text": limitation
        }
        counter += 1

# Give Gemini the research data and evidence
prompt = """
Analyze the supplied research papers and identify
potential research gaps.

Return only a JSON object with this structure:

{
    "similarities": ["similarity"],
    "differences": ["difference"],
    "gaps": [
        {
            "title": "Gap title",
            "explanation": "Gap explanation",
            "evidence_ids": ["E1", "E2"],
            "research_question": "Suggested question"
        }
    ]
}

Rules:
- Use only supplied research data.
- Do not invent experimental results.
- Do not treat unreported information as confirmed.
- Reference only provided evidence IDs.
- Identify gaps as potential research opportunities.
- Do not claim scientifically validated discoveries.
"""

prompt += "\nResearch papers:\n"
prompt += json.dumps(papers, indent=2)

prompt += "\nEvidence:\n"
prompt += json.dumps(evidence, indent=2)

# Request structured JSON from Gemini
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config={
        "response_mime_type": "application/json"
    }
)

analysis = json.loads(response.text)

verified_gaps = []

# Verify references against original input
for gap in analysis["gaps"]:

    ids = gap.get("evidence_ids", [])

    if not ids or any(eid not in evidence for eid in ids):
        continue

    gap["evidence"] = [
        evidence[eid] for eid in dict.fromkeys(ids)
    ]

    gap["supporting_papers"] = sorted({
        item["paper_id"]
        for item in gap["evidence"]
    })

    gap["papers_analyzed"] = len(papers)

    gap["collection_limitations"] = (
        "Small collection of supplied papers. "
        "Other relevant studies may not be included."
    )

    gap["disclaimer"] = (
        "Potential research gap, not a "
        "scientifically validated discovery."
    )

    verified_gaps.append(gap)

analysis["gaps"] = verified_gaps

# Save results for frontend integration
with open("analysis_result.json", "w", encoding="utf-8") as file:
    json.dump(analysis, file, indent=4, ensure_ascii=False)

print(json.dumps(analysis, indent=4))
print("\nAnalysis saved to analysis_result.json")