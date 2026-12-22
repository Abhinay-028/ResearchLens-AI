import json
import pandas as pd

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

# Store comparison data
comparison = {}

for paper in papers:
    comparison[paper["paper_id"]] = {
        "Title": paper["title"],
        "Methodology": paper["methodology"],
        "Dataset": paper["dataset"],
        "Results": paper["results"],
        "Limitations": ", ".join(paper["limitations"])
    }

# Generate comparison table
table = pd.DataFrame(comparison)

# Display results
print("\nResearch Paper Comparison:\n")
print(table.to_string())