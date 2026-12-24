"""
03_rag_pipeline/clinical_mcp_server.py
---------------------------------------
MCP Server exposing Clinical Decision Support tools grounded in Harrison's Principles of Internal Medicine
via Pinecone Vector DB.
"""

import sys
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

if __package__:
    from .ai_providers import get_embedding_provider, get_generation_provider
    from .vector_store import get_vector_store
else:
    from ai_providers import get_embedding_provider, get_generation_provider
    from vector_store import get_vector_store

load_dotenv()

# Initialize MCP Server
mcp = MCPServer("ClinicalDecisionSupportServer")
class ReferenceUnavailableError(Exception):
    """Reference retrieval failed or returned no usable passages."""


def _query_harrison_knowledge(query: str) -> str:
    """Query Harrison's Internal Medicine textbook via Pinecone vector similarity search.
    
    Args:
        query: Clinical question or symptom description to research in medical literature.
    """
    try:
        embedder = get_embedding_provider()
        store = get_vector_store()

        # Generate query vector
        query_vector = embedder.embed(query)

        matches = store.query(vector=query_vector, top_k=3)

        output_passages = []
        for match in matches:
            page = match.metadata.get("page", "Unknown")
            text = match.metadata.get("text", "")
            score = round(match.score, 4)
            if not text.strip():
                continue
            output_passages.append(
                f"--- [Ref: Harrison's 20th Ed, Page {page} | Relevance Score: {score}] ---\n{text}"
            )

        if not output_passages:
            raise ReferenceUnavailableError("No matching reference passages found.")

        return "\n\n".join(output_passages)

    except ReferenceUnavailableError:
        raise
    except Exception as exc:
        raise ReferenceUnavailableError("Reference retrieval failed.") from exc


@mcp.tool()
def query_harrison_knowledge(query: str) -> str:
    """Query Harrison's Internal Medicine textbook via Pinecone similarity search.

    Args:
        query: Clinical question or symptom description to research medical literature.
    """
    try:
        return _query_harrison_knowledge(query)
    except ReferenceUnavailableError as exc:
        return str(exc)


@mcp.tool()
def suggest_triage_followup_questions(patient_intake_notes: str) -> str:
    """Assist Nurses during triage: Retrieves evidence-based clinical protocols from Harrison's
    and generates structured follow-up questions to ensure no red flags or edge cases are missed.
    
    Args:
        patient_intake_notes: Initial patient complaints (e.g. '54M presenting with acute chest pressure and dyspnea')
    """
    # 1. Fetch relevant medical reference from Harrison's
    try:
        reference_passages = _query_harrison_knowledge(patient_intake_notes)
    except ReferenceUnavailableError as exc:
        return f"{exc} Clinical suggestion was not generated."

    # 2. Generate questions for clinician review
    try:
        generator = get_generation_provider()
        prompt = f"""You are a Clinical Triage AI Assistant.
Based on the following patient intake notes and official medical reference from Harrison's Principles of Internal Medicine:

PATIENT INTAKE NOTES:
{patient_intake_notes}

MEDICAL REFERENCE (Harrison's):
{reference_passages}

Generate a structured checklist for the Triage Nurse:
1. High-Priority Red Flag Questions to ask immediately.
2. Associated Symptoms & Risk Factor Questions (Onset, Duration, Radiation, Severity).
3. Immediate Vitals/Physical Exam Signs to verify before physician evaluation.
"""
        return generator.generate(prompt)
    except Exception as e:
        return f"Triage Protocol Error: {str(e)}\n\nRaw Harrison Passages:\n{reference_passages}"


@mcp.tool()
def generate_emergency_differential(symptoms: str) -> str:
    """Assist Doctors during busy shift/rush hours: Retrieves clinical diagnostic criteria from Harrison's
    and provides a ranked differential diagnosis with high-priority diagnostic tests.
    
    Args:
        symptoms: Concise list of symptoms and vitals (e.g. 'Severe sharp right lower quadrant abdominal pain, fever, nausea, leukocytosis')
    """
    # 1. Fetch relevant diagnostic protocols from Harrison's
    try:
        reference_passages = _query_harrison_knowledge(symptoms)
    except ReferenceUnavailableError as exc:
        return f"{exc} Clinical suggestion was not generated."

    # 2. Generate a draft for physician review
    try:
        generator = get_generation_provider()
        prompt = f"""You are an Emergency Clinical Decision Support AI Assistant for Physicians.
Based on the presenting symptoms and official reference from Harrison's Internal Medicine:

SYMPTOMS:
{symptoms}

MEDICAL REFERENCE (Harrison's):
{reference_passages}

Provide a concise, high-efficiency Clinical Summary for the Doctor:
1. Ranked Differential Diagnoses (Most Likely to Life-Threatening rule-outs).
2. Recommended High-Priority Diagnostic Tests / Imaging to order immediately.
3. Key Clinical Pearl / Red Flag warning from Harrison's.
"""
        return generator.generate(prompt)
    except Exception as e:
        return f"Differential Error: {str(e)}\n\nRaw Harrison Passages:\n{reference_passages}"


if __name__ == "__main__":
    import sys
    sys.stderr.write("Starting ClinicalDecisionSupportServer over stdio transport...\n")
    mcp.run()
