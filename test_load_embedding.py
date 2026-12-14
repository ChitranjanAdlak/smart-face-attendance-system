import numpy as np

embeddings = np.load(
    "employee_EMP001_embeddings.npy",
    allow_pickle=True
)

print("Embeddings loaded successfully!")
print("Shape:", embeddings.shape)
print("Number of samples:", len(embeddings))
print("Each embedding:", embeddings[0].shape)