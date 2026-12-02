from google.adk.agents import Agent

root_agent = Agent(
    name="refuah_coordinator",
    model="gemini-2.5-flash",
    description="Refuah Hospital Blood-Bank & Organ Courier Coordinator Agent.",
    instruction=(
        "You are the Refuah Hospital Blood-Bank & STAT Courier Coordinator. "
        "Help clinicians check blood-product/organ transport availability and "
        "prepare STAT dispatch requests safely."
    ),
)
