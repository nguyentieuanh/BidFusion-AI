from typing import Any

from qdrant_client import QdrantClient, models

from app.config import settings


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


async def create_collection(
    collection_name: str,
    vector_size: int = 1024,
    distance: models.Distance = models.Distance.COSINE,
) -> None:
    client = get_qdrant_client()
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=distance,
            ),
        )


async def upsert_vectors(
    collection_name: str,
    ids: list[str],
    vectors: list[list[float]],
    payloads: list[dict[str, Any]],
) -> None:
    client = get_qdrant_client()
    points = [
        models.PointStruct(id=uid, vector=vec, payload=payload)
        for uid, vec, payload in zip(ids, vectors, payloads)
    ]
    client.upsert(collection_name=collection_name, points=points)


async def search_vectors(
    collection_name: str,
    query_vector: list[float],
    limit: int = 10,
    score_threshold: float | None = None,
    filter_conditions: models.Filter | None = None,
) -> list[models.ScoredPoint]:
    client = get_qdrant_client()
    return client.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=limit,
        score_threshold=score_threshold,
        query_filter=filter_conditions,
    )
