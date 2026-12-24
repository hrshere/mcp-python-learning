"""Provision the configured vector index before running ingestion."""

from dotenv import load_dotenv

if __package__:
    from .ai_providers import get_vector_dimension
    from .vector_store import get_vector_store_manager
else:
    from ai_providers import get_vector_dimension
    from vector_store import get_vector_store_manager


def main() -> None:
    load_dotenv()
    dimension = get_vector_dimension()
    get_vector_store_manager().ensure_index(dimension)
    print(f"Vector index setup completed for dimension {dimension}.")


if __name__ == "__main__":
    main()
