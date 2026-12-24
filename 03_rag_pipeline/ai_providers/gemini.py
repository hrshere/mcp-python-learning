"""Gemini implementations of the AI provider contracts."""


class GeminiEmbeddingProvider:
    def __init__(self, client, model: str, output_dimension: int | None = None):
        self.client = client
        self.model = model
        self.output_dimension = output_dimension

    def embed(self, text: str) -> list[float]:
        options = {}
        if self.output_dimension is not None:
            options["config"] = {"output_dimensionality": self.output_dimension}
        response = self.client.models.embed_content(model=self.model, contents=text, **options)
        embeddings = getattr(response, "embeddings", None)
        values = getattr(embeddings[0], "values", None) if embeddings else None
        if not values:
            raise ValueError("Embedding provider returned an empty vector")
        return list(values)


class GeminiGenerationProvider:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        if not response.text:
            raise ValueError("Generation provider returned no text")
        return response.text
