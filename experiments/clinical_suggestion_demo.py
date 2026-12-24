"""Explore the doctor suggestion tool with synthetic responses.

Run with: python -m experiments.clinical_suggestion_demo
No external services are called and no clinical advice is generated.
"""

from importlib import import_module
from unittest.mock import Mock, patch


server = import_module("03_rag_pipeline.clinical_mcp_server")


def run_scenario(label, reference=None, failure=False):
    """Inspect what the existing tool sends to the mock generation client."""
    generator = Mock()
    generator.generate.return_value = "Synthetic draft for clinician review."
    retrieval = (
        patch.object(server, "_query_harrison_knowledge", side_effect=server.ReferenceUnavailableError("Reference retrieval failed."))
        if failure
        else patch.object(server, "_query_harrison_knowledge", return_value=reference)
    )
    with (
        retrieval,
        patch.object(server, "get_generation_provider", return_value=generator),
    ):
        result = server.generate_emergency_differential("Synthetic scenario only")

    print(f"\n--- {label} ---")
    print("Generation requested:", generator.generate.called)
    if generator.generate.called:
        prompt = generator.generate.call_args.args[0]
        print("Reference included in generation request:", reference in prompt)
    print("Tool response:", result)


def main():
    print("SIMULATION ONLY: all references and responses are fictional.")
    run_scenario("Reference available", "Synthetic reference passage.")
    run_scenario("Retrieval failed", failure=True)


if __name__ == "__main__":
    main()
