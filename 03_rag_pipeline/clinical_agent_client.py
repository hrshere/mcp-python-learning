"""
03_rag_pipeline/clinical_agent_client.py
-----------------------------------------
Clinical Co-Pilot Agent Client that connects to the Clinical MCP Server
and demonstrates Nurse Triage and Doctor Emergency Differential workflows.
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

load_dotenv()


async def run_clinical_copilot():
    server_script = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "clinical_mcp_server.py")
    )

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[server_script],
        env=os.environ.copy()
    )

    print("🩺 Spawning Clinical Decision Support MCP Server...")

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("✅ Connected to Clinical Decision Support MCP Server!")

            # 1. Discover tools
            tools = await session.list_tools()
            print(f"\n🛠 Discovered {len(tools.tools)} Clinical Tools:")
            for t in tools.tools:
                print(f"  • {t.name}: {t.description.split('.')[0]}.")

            # ----------------------------------------------------
            # DEMO 1: Nurse Triage Assistant
            # ----------------------------------------------------
            print("\n" + "=" * 60)
            print("👩‍⚕️ CLINICAL SCENARIO 1: Nurse Triage Assistant")
            print("=" * 60)
            patient_complaint = "58-year-old male presenting with acute substernal chest tightness, shortness of breath, and diaphoresis."
            print(f"Patient Complaint: '{patient_complaint}'\n")

            print("⚡ Generating Protocol-Aligned Follow-up Questions for Triage Nurse...")
            nurse_res = await session.call_tool(
                "suggest_triage_followup_questions",
                {"patient_intake_notes": patient_complaint}
            )
            print("\n--- [NURSE TRIAGE CHECKLIST & RED FLAGS] ---")
            print(nurse_res.content[0].text)

            # ----------------------------------------------------
            # DEMO 2: Doctor Emergency Differential (Rush Hours)
            # ----------------------------------------------------
            print("\n" + "=" * 60)
            print("👨‍⚕️ CLINICAL SCENARIO 2: Doctor Rush-Hour Decision Support")
            print("=" * 60)
            doctor_case = "42-year-old female with sudden severe right lower quadrant abdominal pain, temperature 38.5°C, local rebound tenderness, and elevated WBC."
            print(f"Emergency Presentation: '{doctor_case}'\n")

            print("⚡ Retrieving Evidence-Based Differential Diagnosis from Harrison's...")
            doctor_res = await session.call_tool(
                "generate_emergency_differential",
                {"symptoms": doctor_case}
            )
            print("\n--- [PHYSICIAN DIFFERENTIAL & DIAGNOSTIC TESTS] ---")
            print(doctor_res.content[0].text)


if __name__ == "__main__":
    asyncio.run(run_clinical_copilot())
