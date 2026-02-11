import os
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance
from dotenv import load_dotenv

load_dotenv()

COLLECTION_NAME = "website_content"
VECTOR_SIZE = 384

client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    timeout=60
)

def ensure_collection_exists():
    collections = client.get_collections().collections
    names = [c.name for c in collections]
    print("🔍 Existing collections:", names)
    if COLLECTION_NAME not in names:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )
        print("✅ Collection created")
    else:
        print("✅ Collection already exists")

def search_qdrant(query_vector, limit=3):
    """
    ✅ Works with older qdrant-client versions (uses 'search' instead of 'query_points')
    """
    results = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=query_vector,
        limit=limit,
        with_payload=True
    )
    return results



