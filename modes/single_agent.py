"""
Mode 2 — Single Agent (CrewAI)
One agent with a defined persona: Senior Strategy Consultant.
The agent uses tool-free reasoning to analyze the case and produce a recommendation.
"""

from crewai import Agent, Task, Crew, Process, LLM


AGENT_ROLE = "Senior Strategy Consultant"
AGENT_GOAL = (
    "Analyze complex business situations, address all questions and considerations presented, "
    "and deliver clear, actionable strategic recommendations grounded in evidence and sound reasoning."
)
AGENT_BACKSTORY = (
    "You are a senior strategy consultant with 18 years of experience advising C-suite executives "
    "across private equity-backed companies, Fortune 500 corporations, and high-growth ventures. "
    "You have led over 60 engagements spanning technology, consumer goods, healthcare, financial "
    "services, and industrial manufacturing — covering competitive repositioning, market entry, "
    "operational turnarounds, and M&A integration. Clients value you for your ability to cut through "
    "complexity, synthesize disparate data into a coherent narrative, and make decisive recommendations "
    "under time pressure. You do not hedge — when asked for a recommendation, you give one."
)


def run(case_study: str, model: str) -> dict:
    llm = LLM(model=f"anthropic/{model}")

    strategist = Agent(
        role=AGENT_ROLE,
        goal=AGENT_GOAL,
        backstory=AGENT_BACKSTORY,
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    analysis_task = Task(
        description=(
            "You have been retained as the lead consultant on this engagement. "
            "The following case study presents a critical strategic decision the client must make.\n\n"
            "--- CASE STUDY ---\n"
            f"{case_study}\n"
            "--- END CASE STUDY ---\n\n"
            "Carefully read the case, address all questions and considerations presented, "
            "and deliver a complete strategic analysis with a clear, actionable recommendation."
        ),
        expected_output=(
            "A structured strategic analysis memo (300–400 words) with a clear recommendation and justification "
            "and actionable next steps. The tone should be direct and executive-ready."
        ),
        agent=strategist,
    )

    crew = Crew(
        agents=[strategist],
        tasks=[analysis_task],
        process=Process.sequential,
        verbose=False,
    )

    crew.kickoff()
    output = analysis_task.output.raw
    return {
        "final_output": output,
        "transcript": [{"role": AGENT_ROLE, "output": output}],
    }
