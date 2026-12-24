"""Translate application records and queries to Pinecone operations."""

from typing import Sequence

from .interfaces import VectorMatch, VectorRecord


class PineconeVectorStore:
    def __init__(self, index):
        self.index = index

    def upsert(self, records: Sequence[VectorRecord]) -> None:
        if records:
            self.index.upsert(vectors=[
                {"id": record.id, "values": record.values, "metadata": record.metadata}
                for record in records
            ])

    def query(
        self, vector: list[float], top_k: int, page_ranges: list[tuple[int, int]] | None = None
    ) -> list[VectorMatch]:
        options = {}
        if page_ranges:
            filters = [{"page": {"$gte": start, "$lte": end}} for start, end in page_ranges]
            options["filter"] = filters[0] if len(filters) == 1 else {"$or": filters}
        result = self.index.query(vector=vector, top_k=top_k, include_metadata=True, **options)
        return [
            VectorMatch(id=match.id, score=match.score, metadata=dict(match.metadata or {}))
            for match in result.matches
        ]


class PineconeIndexManager:
    def __init__(self, client, index_name: str, cloud: str, region: str):
        self.client = client
        self.index_name = index_name
        self.cloud = cloud
        self.region = region

    def ensure_index(self, dimension: int) -> None:
        from pinecone import ServerlessSpec

        existing = [index.name for index in self.client.list_indexes()]
        if self.index_name not in existing:
            description = self.client.create_index(
                name=self.index_name,
                dimension=dimension,
                metric="cosine",
                spec=ServerlessSpec(cloud=self.cloud, region=self.region),
                timeout=60,
            )
        else:
            description = self.client.describe_index(self.index_name)

        if description.dimension != dimension:
            raise ValueError(
                f"Index dimension {description.dimension} does not match configured dimension {dimension}"
            )
