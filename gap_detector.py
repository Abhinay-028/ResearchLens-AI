import json
from collections import Counter

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

total_papers = len(papers)

# Count recurring limitations
limitations = Counter()

for paper in papers:
    limitations.update(set(paper["limitations"]))

print("\nKNOWLEDGE GAP ANALYSIS")
print("Papers analyzed:", total_papers)

# Identify potential gaps
for limitation, count in limitations.items():

    if count >= 2:

        supporting_papers = [
            paper["paper_id"]
            for paper in papers
            if limitation in paper["limitations"]
        ]

        percentage = (count / total_papers) * 100

        print("\n" + "-" * 40)
        print("Potential research gap:", limitation)
        print("Papers reporting limitation:", count)
        print("Supporting papers:", ", ".join(supporting_papers))
        print(f"Frequency: {percentage:.2f}%")

        print("Collection size:", total_papers, "papers")
        print("Scope: Based only on supplied papers.")
        print("Not a scientifically validated discovery.")