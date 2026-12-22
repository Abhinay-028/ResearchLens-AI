import json
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load AI model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

limitations = []
paper_ids = []

# Collect all limitations
for paper in papers:
    for limitation in paper["limitations"]:
        limitations.append(limitation)
        paper_ids.append(paper["paper_id"])

# Convert limitations into embeddings
embeddings = model.encode(limitations)

# Calculate semantic similarities
scores = cosine_similarity(embeddings)
print("\nLimitation Similarity Scores:")

for i in range(len(limitations)):
    for j in range(i + 1, len(limitations)):
        print(f"\n{limitations[i]}")
        print(f"{limitations[j]}")
        print(f"Similarity: {scores[i][j]:.2f}")

threshold = 0.45
groups = []

# Group semantically similar limitations
for i in range(len(limitations)):

    matched = False

    for group in groups:

        if all(scores[i][j] >= threshold for j in group):
            group.append(i)
            matched = True
            break

    if not matched:
        groups.append([i])

# Display identified gaps
print("\nSEMANTIC KNOWLEDGE GAP ANALYSIS")
print("Papers analyzed:", len(papers))

for group in groups:

    supporting_papers = sorted({
        paper_ids[index] for index in group
    })

    if len(supporting_papers) >= 2:

        print("\n" + "-" * 40)
        print("Potential gap:", limitations[group[0]])

        print("Similar limitations:")

        for index in group:
            print("-", limitations[index])

        print("Supporting papers:", ", ".join(supporting_papers))
        print("Collection size:", len(papers))
        print("Scope: Based only on supplied papers.")
        print("Not a scientifically validated discovery.")