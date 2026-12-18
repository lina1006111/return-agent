
import re
from pathlib import Path

import chromadb
from sklearn.feature_extraction.text import TfidfVectorizer

BASE = Path(__file__).resolve().parent
POLICY_FILE = BASE / "policies/return_policy.md"


def load_policies():
    text = POLICY_FILE.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## ", text)[1:]

    documents = []
    ids = []

    for section in sections:
        title = section.splitlines()[0]
        policy_id = title.split()[0]
        ids.append(policy_id)
        documents.append(section.strip())

    return ids, documents


def build_vector_db():
    ids, documents = load_policies()

    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(1, 3)
    )

    embeddings = vectorizer.fit_transform(
        documents
    ).toarray()

    client = chromadb.EphemeralClient()

    collection = client.get_or_create_collection(
        name="return_policies",
        metadata={"hnsw:space": "cosine"}
    )

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings.tolist(),
        metadatas=[
            {"source": "return_policy.md", "policy_id": i}
            for i in ids
        ]
    )

    return collection, vectorizer


def search_policy(question, top_k=3):
    collection, vectorizer = build_vector_db()

    query_vector = vectorizer.transform(
        [question]
    ).toarray()

    results = collection.query(
        query_embeddings=query_vector.tolist(),
        n_results=min(top_k, collection.count())
    )

    references = []

    for doc, meta in zip(
        results["documents"][0],
        results["metadatas"][0]
    ):
        references.append(
            f"[來源：{meta['source']} #{meta['policy_id']}]\n{doc}"
        )

    return "\n\n".join(references)


if __name__ == "__main__":
    print("電商退貨政策 RAG 檢索系統")
    question = input("請輸入政策問題：")
    print("\n檢索結果：")
    print(search_policy(question))
