# 📗 Journal 03: Clinical Decision Support RAG (Harrison's Internal Medicine + Pinecone)

## 🩺 Scenario Overview
**Clinical Decision Support & Triage Assistant** designed to assist healthcare professionals in high-pressure clinical environments (Emergency Triage / OPD Rush Hours).

### Core Goals:
1. **Nurse Triage Assistant**: Recommends structured, protocol-aligned follow-up questions to gather complete patient history during intake so no critical edge cases or red flags are missed.
2. **Doctor Rush Hour Assistant**: Provides instant, evidence-based differential diagnosis suggestions and prioritized diagnostic tests to help doctors make fast, safe decisions.
3. **Gold Standard Reference Grounding**: Grounded in **Harrison's Principles of Internal Medicine (20th Edition)**.

---

## 🏗 System Architecture

```mermaid
flowchart TD
    subgraph DataIngestion["1. Harrison Textbook Ingestion"]
        PDF["Harrison's Internal Medicine 20th Ed. PDF\n(53 MB)"] --> Extractor["PyPDF Text Extractor"]
        Extractor --> Chunker["Semantic Text Chunker\n(800 chars, 100 overlap)"]
        Chunker --> Embedder["Gemini Embeddings\n(text-embedding-004, 768-dim)"]
        Embedder --> Pinecone[("Pinecone Serverless Index\n'mcp-clinical-harrison'")]
    end

    subgraph MCPTools["2. MCP Clinical Server Tools"]
        Pinecone --> RAGTool["query_harrison_knowledge()"]
        RAGTool --> NurseTool["suggest_triage_followup_questions()"]
        RAGTool --> DoctorTool["generate_emergency_differential()"]
    end

    subgraph ClinicalAgent["3. Side-by-side Co-Pilot Agent"]
        NurseTool --> NurseUI["Nurse Intake Co-Pilot"]
        DoctorTool --> DoctorUI["Doctor Emergency Dashboard"]
    end
```

---

## 📊 Technical Specs

- **Knowledge Source**: `Harrisons-Principles-of-Internal-Medicine-20th-Edition-Vol.1-Vol.2-Part-1.pdf`
- **Vector DB**: Pinecone (Serverless Spec, `dimension=768`, `metric=cosine`)
- **Embedding Model**: Google Gemini `text-embedding-004`
- **MCP Primitives**:
  - Tool 1: `query_harrison_knowledge(query: str)`
  - Tool 2: `suggest_triage_followup_questions(patient_intake_notes: str)`
  - Tool 3: `generate_emergency_differential(symptoms: list[str], vitals: str)`

---

## 💡 Learn, Re-learn & Unlearn Log

> 💡 **Learned**: In clinical AI systems, ungrounded LLM hallucination can be dangerous. Grounding tool responses strictly in peer-reviewed textbooks like *Harrison's* via RAG ensures zero-hallucination evidence-based answers.
>
> 🔄 **Re-learned**: High-density medical textbooks contain dense tables and differential diagnosis charts. Preserving section titles and page metadata in Pinecone payload vectors allows the agent to cite exact chapters/pages.
>
---

## 4. Handling Missing Knowledge (RAG Fallback Strategies)

What happens if Pinecone finds **no relevant context** (or similarity score is too low) for a user's query?

Modern RAG architectures use 4 primary patterns:

| Fallback Pattern | How it Works | Best Use Case |
| :--- | :--- | :--- |
| **1. Strict Guardrail (Zero Hallucination)** | If `score < threshold` or matches are empty, return an explicit disclaimer: *"Not found in reference textbook."* | High-risk domains (Clinical Medicine, Legal Compliance). |
| **2. Hybrid RAG + General LLM Knowledge** | Use textbook context if available; otherwise fall back to LLM general knowledge with an explicit flag: *"[Answer from general medical training]"*. | General Q&A chatbots. |
| **3. Agentic Tool Fallback** | If primary DB (Harrison's) fails, the agent automatically triggers a secondary tool (e.g. `search_pubmed()` or `search_web()`). | Multi-source AI Agents (Stage 04). |
| **4. Query Reformulation (HyDE)** | LLM translates lay terms (e.g. "belly ache") to clinical terms ("acute abdominal pain") and re-queries Pinecone. | Terminology gap handling. |

> ❌ **Unlearned**: RAG is not an all-or-nothing system. A well-designed agent knows *when it doesn't know something* and uses fallbacks instead of fabricating facts.
