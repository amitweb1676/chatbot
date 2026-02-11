from fastapi import FastAPI, HTTPException
from schemas import WebsiteContent
from chunking import chunk_text
from embedding import create_embedding
from qdrant_service import client, ensure_collection_exists, search_qdrant
import uuid
import requests

app = FastAPI()

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "mistral"


@app.on_event("startup")
def startup_event():
    print("🚀 FastAPI starting...")
    ensure_collection_exists()


# ----------------------------
# SAVE CONTENT
# ----------------------------
@app.post("/save-content")
def save_content(data: WebsiteContent):
    try:
        full_text = f"{data.title}\n\n{data.content}"
        chunks = chunk_text(full_text)

        points = []
        for i, chunk in enumerate(chunks):
            vector = create_embedding(chunk)

            points.append({
                "id": str(uuid.uuid4()),
                "vector": vector,
                "payload": {
                    "mongo_id": data.mongo_id,
                    "chunk_index": i,
                    "contentType": data.contentType,
                    "slug": data.slug,
                    "language": data.language,
                    "tags": data.tags or [],
                    "text": chunk
                }
            })

        client.upsert(
            collection_name="website_content",
            points=points
        )

        return {
            "status": "success",
            "chunks_inserted": len(points)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------
# ASK CHATBOT
# ----------------------------
@app.post("/ask")
def ask_chatbot(data: dict):
    try:
        question = data.get("question")
        if not question:
            raise HTTPException(status_code=400, detail="Question is required")

        print("🤖 Question:", question)

        # 1️⃣ Embed user question
        query_vector = create_embedding(question)

        # 2️⃣ Search vector DB
        results = search_qdrant(query_vector)

        print(f"🔍 Found {len(results)} chunks")

        if not results:
            return {"answer": "I don't know"}

        # 3️⃣ Build context
        context = "\n".join(
            hit.payload["text"] for hit in results
        )

        # 4️⃣ Prompt
        prompt = f"""
You are a helpful assistant.
Answer ONLY using the context below.
If the answer is not present, say "I don't know".

Context:
{context}

Question:
{question}
"""

        # 5️⃣ Call Ollama
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.2
            },
            timeout=120
        )

        if response.status_code != 200:
            raise Exception(response.text)

        answer = response.json().get("response", "").strip()

        return {
            "question": question,
            "answer": answer
        }

    except Exception as e:
        print("❌ Error:", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------
# DEBUG
# ----------------------------
@app.get("/debug/point-with-vector")
def debug_point_with_vector():
    points, _ = client.scroll(
        collection_name="website_content",
        limit=1,
        with_payload=True,
        with_vectors=True
    )
    return points[0] if points else {"message": "No data"}





    




