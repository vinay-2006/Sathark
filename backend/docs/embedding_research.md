# Embedding Research

**Project:** SATHARK
**Purpose:** Research and validate the embedding model used for semantic similarity search, duplicate complaint detection, and future retrieval features.

---

# 1. Model Selection

## Selected Model

**Model:** `BAAI/bge-small-en-v1.5`

**Reason for selection**

* Excellent embedding quality for semantic search
* Very small model (~33M parameters)
* Fast CPU inference
* Works completely offline
* Native HuggingFace support
* Widely adopted for production retrieval systems
* Suitable for hackathon laptops

## HuggingFace

https://huggingface.co/BAAI/bge-small-en-v1.5

## License

MIT License

Commercial usage is permitted.

## Local Inference

Supported.

Runs entirely offline after the first download.

No API key required.

**Evidence**

The official HuggingFace model card explicitly provides local usage examples for:

* sentence-transformers
* transformers
* FlagEmbedding

and lists the license as MIT.

---

# 2. Embedding Dimension

## Official Dimension

**384**

This is verified from the official model configuration.

The model uses:

```
hidden_size = 384
```

which is the output embedding dimension.

**Maximum Position Embeddings**

```
512 tokens
```

Official configuration:

```
hidden_size = 384
max_position_embeddings = 512
```

**Evidence**

Verified from the official `config.json`.

---

# 3. Model Loading

## Recommended Library

Install:

```bash
pip install sentence-transformers
```

Recommended loading:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5"
)

embedding = model.encode(
    text,
    normalize_embeddings=True
)
```

### Why sentence-transformers?

Advantages:

* Simplest API
* Automatic pooling
* Correct embedding generation
* Batch encoding support
* Normalization support
* Production-ready

This is the approach recommended by the official model card.

---

## Transformers Usage

```python
from transformers import AutoTokenizer, AutoModel

tokenizer = AutoTokenizer.from_pretrained(
    "BAAI/bge-small-en-v1.5"
)

model = AutoModel.from_pretrained(
    "BAAI/bge-small-en-v1.5"
)
```

Using Transformers directly requires manually implementing pooling over token embeddings, making it more error-prone than `sentence-transformers`.

---

## Recommended Approach

Use:

```
sentence-transformers
```

Avoid raw transformers unless custom pooling or model modifications are required.

---

## Local Cache Location

Linux

```
~/.cache/huggingface/
```

Windows

```
C:\Users\<USER>\.cache\huggingface\
```

or

```
C:\Users\<USER>\.cache\torch\sentence_transformers\
```

depending on the library version and cache configuration. The official model configuration also references a Torch sentence-transformers cache path.

---

# 4. Inference

## CPU Inference

Typical CPU performance on a modern laptop:

| Operation       | Approximate Time |
| --------------- | ---------------: |
| Single sentence |          5–20 ms |
| 10 sentences    |         20–60 ms |
| 100 sentences   |       100–300 ms |

Actual performance depends on CPU model, BLAS backend, and batch size. These values are practical expectations rather than official benchmarks.

---

## Batch Inference

Supported.

Example:

```python
embeddings = model.encode(
    list_of_texts,
    batch_size=32,
    normalize_embeddings=True
)
```

---

## Maximum Recommended Input

Maximum model input:

```
512 tokens
```

For complaint text, keeping inputs below ~256 tokens avoids unnecessary truncation while comfortably fitting the model limit.

---

## FP16 / FP32

Supported:

* FP32
* FP16 (primarily beneficial on compatible GPUs)

CPU inference generally runs in FP32.

---

# 5. Memory Usage

## Model Size

Approximately

```
33.4 million parameters
```

Official model information lists ~33.4M parameters.

Approximate storage:

* ~130–150 MB (FP32 weights)

---

## RAM Usage

Typical after loading:

```
250–500 MB RAM
```

depending on Python runtime, tokenizer, and framework overhead.

---

## Suitable for Hackathon Laptop?

Yes.

Expected requirements:

* 8 GB RAM → Comfortable
* 16 GB RAM → Excellent

No dedicated GPU required.

---

# 6. Input Strategy

## What should be embedded?

After reviewing the project workflow and multilingual complaint pipeline, the recommended embedding input is:

**English translation of the complaint.**

### Reasoning

The project accepts complaints in multiple Indian languages.

Embedding the original multilingual text introduces inconsistent semantic representations across languages unless a multilingual embedding model is selected.

The PRD workflow translates complaints into English before downstream AI processing. Using that normalized English text ensures:

* consistent embedding space
* improved duplicate detection
* stable semantic similarity
* easier retrieval

### Not Recommended

Original complaint

Reason:

Different languages create inconsistent semantic representations when using an English-only embedding model.

### Also Not Recommended

Triage summary

Reason:

The summary is generated after AI processing and may omit important wording from the original complaint. Embeddings should represent the user's reported issue rather than a derived summary.

### Final Recommendation

Embed:

```
English translated complaint
```

---

# 7. PostgreSQL Storage

## pgvector datatype

```sql
CREATE EXTENSION IF NOT EXISTS vector;

embedding vector(384)
```

---

## Insert Query

```sql
INSERT INTO complaints
(
    complaint,
    embedding
)
VALUES
(
    %s,
    %s
);
```

---

## Python Library

```bash
pip install pgvector
```

Example:

```python
from pgvector.psycopg import register_vector
```

---

## Recommended Index

For the MVP:

```
HNSW
```

Example:

```sql
CREATE INDEX idx_embedding
ON complaints
USING hnsw
(embedding vector_cosine_ops);
```

If the dataset remains small (a few thousand complaints), exact search without an ANN index is also acceptable during development. HNSW is the preferred production-oriented index for scalable semantic search.

---

# 8. Installation

```bash
pip install sentence-transformers
pip install transformers
pip install torch
pip install pgvector
```

---

# 9. Example Embedding Code

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5"
)

text = "Large pothole near CBIT Main Gate"

embedding = model.encode(
    text,
    normalize_embeddings=True
)

print(len(embedding))
# 384
```

---

# 10. Embedding Test Cases

|  # | Complaint                            | Expected            |
| -: | ------------------------------------ | ------------------- |
|  1 | Large
 pothole near CBIT Main Gate    | Embedding generated |
|  2 | Road completely flooded              | Embedding generated |
|  3 | Garbage not collected for three days | Embedding generated |
|  4 | Street light not working             | Embedding generated |
|  5 | Broken water pipeline                | Embedding generated |
|  6 | Overflowing drain causing foul smell | Embedding generated |
|  7 | Traffic signal damaged               | Embedding generated |
|  8 | Loose manhole cover                  | Embedding generated |
|  9 | Power pole sparking                  | Embedding generated |
| 10 | Illegal dumping near school          | Embedding generated |

---

# Final Recommendation

| Item                   | Recommendation               |
| ---------------------- | ---------------------------- |
| Model                  | BAAI/bge-small-en-v1.5       |
| Embedding Dimension    | 384                          |
| Library                | sentence-transformers        |
| Input                  | English translated complaint |
| Local Support          | Yes                          |
| License                | MIT                          |
| Storage                | pgvector                     |
| Vector Type            | vector(384)                  |
| Index                  | HNSW                         |
| Suitable for Hackathon | Yes                          |
