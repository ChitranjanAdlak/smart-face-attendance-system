import numpy as np

# Example face embeddings
face_A = np.random.rand(512)
face_B = np.random.rand(512)

# Cosine similarity
similarity = np.dot(face_A, face_B) / (
    np.linalg.norm(face_A) * np.linalg.norm(face_B)
)

print("Cosine Similarity:", similarity)