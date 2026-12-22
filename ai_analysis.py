import json
import os
from google import genai

# Connect to Gemini
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

# Instructions for Gemini
prompt = f"""
You are a research analysis assistant.

Analyze the following collection of research papers.

Research papers:
{json.dumps(papers, indent=2)}

Perform the following tasks:

1. Identify similarities between the papers.
2. Identify differences in methodologies and datasets.
3. Group limitations that have similar meanings.
4. Identify potential research gaps.
5. Suggest possible research questions based on these gaps.

For every potential research gap, include:
- Gap title
- Explanation
- Supporting paper IDs
- Original supporting limitations
- Total number of papers analyzed
- Collection limitations
- Suggested research question

Rules:
- Use only the supplied research papers.
- Do not invent information or supporting evidence.
- Distinguish explicit limitations from inferred gaps.
- Do not claim that the gaps are scientifically validated.
- State when information is insufficient.
"""

print("Analyzing research papers using Gemini...\n")

# Send request to Gemini
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt
)

# Display AI-generated analysis
print(response.text)