import json
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load pretrained AI model
print("Loading AI model...")
model = SentenceTransformer("all-MiniLM-L6-v2")

# Load research papers
with open("sample_papers.json", "r") as file:
    papers = json.load(file)

# Extract abstracts and paper IDs
abstracts = [paper["abstract"] for paper in papers]
paper_ids = [paper["paper_id"] for paper in papers]

# Convert text into numerical embeddings
print("Generating embeddings...")
embeddings = model.encode(abstracts)

# Calculate semantic similarity
scores = cosine_similarity(embeddings)

# Create similarity matrix
table = pd.DataFrame(
    scores,
    index=paper_ids,
    columns=paper_ids
)

# Display results
print("\nSemantic Similarity Matrix:")
print(table.round(2))