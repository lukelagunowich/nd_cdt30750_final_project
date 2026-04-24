"""
Mode 3 — Multi-Agent Crew (CrewAI)
Two-round consulting engagement review with five personas:

  Round 1: Analyst → Financial Advisor → Commercial Advisor → Ops Advisor → Lead Partner
           Each advisor presents their initial perspective; Lead Partner frames a direction.

  Round 2: Analyst → Financial Advisor → Commercial Advisor → Ops Advisor → Lead Partner
           Advisors refine their positions based on the full round-1 discussion;
           Lead Partner delivers a final, binding recommendation.

Ten tasks total. Each task receives all prior outputs as context, making the
data flow explicit: advisors don't talk in real-time — they read a compiled set
of prior memos and write their response. The on_turn callback fires after each
task so callers can print output live as the review unfolds.
"""

from crewai import Agent, Task, Crew, Process, LLM


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------

def _make_agents(llm: LLM) -> dict:
    analyst = Agent(
        role="Research Analyst",
        goal=(
            "Provide a thorough, data-driven analysis of the situation — surface patterns "
            "in the available information, clarify assumptions, and identify what is most "
            "critical for the decision at hand."
        ),
        backstory=(
            "You are a research analyst at a leading strategy consulting firm, two years out "
            "of a top graduate program. You have supported engagements across financial services, "
            "healthcare, consumer goods, technology, and industrials. You approach every problem "
            "by grounding it in the data: you quantify what can be quantified, flag what cannot, "
            "and always distinguish between facts and assumptions. You are thorough, intellectually "
            "honest, and immune to political pressure."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    cfo = Agent(
        role="Financial Strategy Advisor",
        goal=(
            "Evaluate the financial implications of each strategic path, assess resource "
            "requirements and constraints, and identify the financial risks that could "
            "determine the success or failure of the engagement."
        ),
        backstory=(
            "You are a financial strategy advisor who spent 12 years as a CFO at companies "
            "ranging from venture-backed startups to mid-cap public firms before moving to "
            "the consulting side. You have advised on capital allocation, restructurings, and "
            "strategic investments across retail, technology, healthcare, and industrials. You "
            "think in unit economics, payback periods, and downside scenarios. You have zero "
            "tolerance for financial hand-waving and always ask: 'what does this cost, and "
            "what does it buy?'"
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    vp_marketing = Agent(
        role="Commercial Strategy Advisor",
        goal=(
            "Assess the market opportunity and competitive dynamics for each strategic path, "
            "evaluate positioning implications, and identify which option gives the client "
            "the most defensible market position."
        ),
        backstory=(
            "You are a commercial strategy advisor with 15 years of experience in brand "
            "strategy, market entry, and competitive positioning. You have worked across B2B "
            "and B2C markets in consumer packaged goods, enterprise software, media, and "
            "financial services. You spent six years at a Fortune 100 company running a global "
            "brand before moving to consulting. You lost one major competitive battle early in "
            "your career because a client underestimated a well-funded incumbent — that "
            "experience made you rigorous about competitive analysis and skeptical of vague "
            "differentiation claims."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    vp_operations = Agent(
        role="Operations Strategy Advisor",
        goal=(
            "Evaluate the execution feasibility of each strategic option — what it would take "
            "in terms of resources, process, and timeline — and surface the operational risks "
            "the client may be underestimating."
        ),
        backstory=(
            "You are an operations strategy advisor who has spent 20 years helping organizations "
            "translate strategy into execution. You have worked across manufacturing, logistics, "
            "professional services, and technology, advising companies through rapid scaling, "
            "restructuring, and operational turnarounds. You are known for asking 'who specifically "
            "is going to do this, and by when?' You have watched too many well-designed strategies "
            "collapse because no one accounted for organizational inertia, skill gaps, or resource "
            "constraints. You are the person who makes the plan real."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    ceo = Agent(
        role="Lead Engagement Partner",
        goal=(
            "Synthesize all perspectives from the advisory team into a single, definitive "
            "strategic recommendation that the client can act on immediately. Make the call."
        ),
        backstory=(
            "You are the lead partner on this engagement, with 25 years of experience in "
            "strategy consulting. You have advised boards and executive teams across industries — "
            "from restructuring legacy industrials to scaling high-growth technology companies to "
            "guiding family-owned businesses through ownership transitions. You have seen every "
            "type of strategic crisis and know that what matters is not the perfect analysis but "
            "the right decision made at the right time. You listen hard to your team, integrate "
            "their perspectives, and then make the call. Your clients trust you because you "
            "do not hedge."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    return {
        "analyst": analyst,
        "cfo": cfo,
        "vp_marketing": vp_marketing,
        "vp_operations": vp_operations,
        "ceo": ceo,
    }


# ---------------------------------------------------------------------------
# Tasks — Round 1: initial positions
# ---------------------------------------------------------------------------

def _make_round1_tasks(agents: dict, case_block: str) -> list:
    task_analyst = Task(
        description=(
            f"The consulting team is opening the engagement review. You are presenting first.\n\n"
            f"{case_block}\n\n"
            "As the Research Analyst, open the review with a factual briefing:\n"
            "- Summarize the key facts, metrics, and what they signal\n"
            "- Identify the top 2–3 root causes driving the client's current challenges\n"
            "- Clarify the constraints that any chosen strategy must work within\n"
            "- Flag any data gaps or assumptions the team should be aware of\n\n"
            "Keep it factual and concise. You are setting the stage, not making the decision."
        ),
        expected_output=(
            "A 50-100 word factual briefing: key facts and metrics, root causes, constraints, "
            "and data caveats. No strategic recommendations."
        ),
        agent=agents["analyst"],
    )

    task_cfo = Task(
        description=(
            "The Research Analyst has completed their briefing. Now it's your turn.\n\n"
            f"{case_block}\n\n"
            "As the Financial Strategy Advisor, provide your initial financial assessment:\n"
            "- Model the resource and runway implications of each strategic path\n"
            "- Identify which path has the strongest unit economics if successful\n"
            "- Call out the financial risk conditions that could make each path untenable\n"
            "- State which path you believe is most financially defensible given the client's constraints\n\n"
            "Be direct. The client needs clear financial reasoning, not hedged language."
        ),
        expected_output=(
            "A 50-100 word financial assessment: resource and runway modeling, unit economics, "
            "risk conditions, and your financial verdict."
        ),
        agent=agents["cfo"],
        context=[task_analyst],
    )

    task_marketing = Task(
        description=(
            "The Financial Strategy Advisor has given the financial picture. Now your perspective is needed.\n\n"
            f"{case_block}\n\n"
            "As the Commercial Strategy Advisor, provide your initial market and positioning assessment:\n"
            "- Evaluate the competitive dynamics for each strategic path\n"
            "- Assess the time-to-market-leadership for each option\n"
            "- Identify which path gives the client the most defensible position "
            "given its existing assets (intellectual property, customer relationships, brand)\n"
            "- State your preferred path and why\n\n"
            "Think like a market strategist, not just a demand generator."
        ),
        expected_output=(
            "A 50-100 word commercial assessment: competitive dynamics, defensibility "
            "analysis, asset leverage, and your positioning recommendation."
        ),
        agent=agents["vp_marketing"],
        context=[task_analyst, task_cfo],
    )

    task_operations = Task(
        description=(
            "We have heard from Finance and Commercial Strategy. Now the critical question: can the "
            "client actually execute?\n\n"
            f"{case_block}\n\n"
            "As the Operations Strategy Advisor, provide your initial execution feasibility assessment:\n"
            "- Evaluate which path is most feasible given the client's current organizational capacity\n"
            "- Identify the biggest execution risks for each strategic path\n"
            "- Flag the organizational changes each path would require\n"
            "- Estimate realistic timelines and state which path you believe is most executable\n\n"
            "Be honest about what this organization can realistically execute given its current state."
        ),
        expected_output=(
            "A 50-100 word operations assessment: feasibility, execution risks, "
            "org implications, realistic timelines, and your operational verdict."
        ),
        agent=agents["vp_operations"],
        context=[task_analyst, task_cfo, task_marketing],
    )

    task_ceo = Task(
        description=(
            "You have heard the initial round of perspectives from your entire advisory team. "
            "Before we go into round 2, frame the discussion.\n\n"
            f"{case_block}\n\n"
            "As Lead Engagement Partner, respond to round 1 by:\n"
            "1. Acknowledging the strongest points from each advisor\n"
            "2. Surfacing the key tensions or disagreements you are hearing\n"
            "3. Naming the path you are currently leaning toward — and why\n"
            "4. Posing 1–2 specific questions back to the team that you need resolved "
            "before you can commit\n\n"
            "This is not your final recommendation. You are framing round 2."
        ),
        expected_output=(
            "A 50-100 word Lead Partner response: acknowledgments, tensions identified, "
            "current lean, and 1–2 open questions for round 2."
        ),
        agent=agents["ceo"],
        context=[task_analyst, task_cfo, task_marketing, task_operations],
    )

    return [task_analyst, task_cfo, task_marketing, task_operations, task_ceo]


# ---------------------------------------------------------------------------
# Tasks — Round 2: respond to Lead Partner, refine positions, final recommendation
# ---------------------------------------------------------------------------

def _make_round2_tasks(agents: dict, case_block: str, r1_tasks: list) -> list:
    r1_analyst, r1_cfo, r1_marketing, r1_ops, r1_ceo = r1_tasks

    task_analyst = Task(
        description=(
            "Round 1 is complete. You have now heard the full initial discussion, including "
            "the Lead Partner's framing and open questions.\n\n"
            f"{case_block}\n\n"
            "As the Research Analyst, provide your round 2 response:\n"
            "- Directly address the Lead Partner's open questions with data or reasoning\n"
            "- Revise or reinforce any of your round 1 positions based on what you heard\n"
            "- Flag any analytical risk that has not been adequately addressed by the group\n\n"
            "Be specific about what changed in your thinking and why."
        ),
        expected_output=(
            "A 50-100 word round 2 Research Analyst response: answers to Lead Partner's questions, "
            "any revised positions, and remaining analytical concerns."
        ),
        agent=agents["analyst"],
        context=r1_tasks,
    )

    task_cfo = Task(
        description=(
            "Round 1 is complete. The Lead Partner has framed a direction and asked the team questions.\n\n"
            f"{case_block}\n\n"
            "As the Financial Strategy Advisor, provide your round 2 financial response:\n"
            "- Address the Lead Partner's open questions as they relate to financial risk\n"
            "- Respond to any financial claims or assumptions from round 1 you disagree with\n"
            "- State whether the Lead Partner's current lean is financially viable — and under what conditions\n\n"
            "If you have concerns, this is your last chance to raise them clearly."
        ),
        expected_output=(
            "A 50-100 word round 2 Financial Advisor response: answers to Lead Partner's questions, "
            "agreement or pushback on the Lead Partner's lean, and final financial conditions."
        ),
        agent=agents["cfo"],
        context=r1_tasks + [task_analyst],
    )

    task_marketing = Task(
        description=(
            "Round 1 is complete and the Lead Partner has laid out their initial lean.\n\n"
            f"{case_block}\n\n"
            "As the Commercial Strategy Advisor, provide your round 2 response:\n"
            "- Support or push back on the Lead Partner's direction from a market positioning standpoint\n"
            "- Address any competitive or positioning risk raised by your colleagues in round 1\n"
            "- Name the one market insight you feel the group is underweighting\n\n"
            "Be direct — round 2 is for sharpening the recommendation, not repeating round 1."
        ),
        expected_output=(
            "A 50-100 word round 2 Commercial Strategy response: support or pushback on Lead Partner's lean, "
            "response to round 1 discussion, and your most critical market insight."
        ),
        agent=agents["vp_marketing"],
        context=r1_tasks + [task_analyst, task_cfo],
    )

    task_operations = Task(
        description=(
            "Round 1 is complete. The Lead Partner has named a direction and the team has had a chance "
            "to respond.\n\n"
            f"{case_block}\n\n"
            "As the Operations Strategy Advisor, provide your round 2 response:\n"
            "- Directly address the execution feasibility of the Lead Partner's current lean\n"
            "- Name the single biggest operational risk you believe the group is still underestimating\n"
            "- State what conditions or commitments the client must make for execution to succeed\n\n"
            "This is your last chance to flag a blocker. Be specific."
        ),
        expected_output=(
            "A 50-100 word round 2 Operations Strategy response: execution assessment of Lead Partner's lean, "
            "the biggest underestimated risk, and your specific ask."
        ),
        agent=agents["vp_operations"],
        context=r1_tasks + [task_analyst, task_cfo, task_marketing],
    )

    task_ceo = Task(
        description=(
            "Both rounds of discussion are complete. This is your final statement.\n\n"
            f"{case_block}\n\n"
            "As Lead Engagement Partner, deliver your final client-ready recommendation:\n\n"
            "1. FINAL RECOMMENDATION — state the chosen strategy, no hedging\n"
            "2. SYNTHESIZE - combine information from colleagues\n"
            "3. WHAT THE CLIENT SHOULD NOT DO — explicitly close options or reccomendations by colleqgues you disagree with\n"
            "Actively address points made by colleagues that you agree or disagree with."
            "The engagement review is complete. Own the recommendation."
        ),
        expected_output=(
            "A 200-300 word final engagement recommendation across the 6 sections. "
            "Decisive, direct, and justified."
        ),
        agent=agents["ceo"],
        context=r1_tasks + [task_analyst, task_cfo, task_marketing, task_operations],
    )

    return [task_analyst, task_cfo, task_marketing, task_operations, task_ceo]


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

PERSONAS = [
    "Research Analyst",
    "Financial Strategy Advisor",
    "Commercial Strategy Advisor",
    "Operations Strategy Advisor",
    "Lead Engagement Partner",
]


def run(case_study: str, model: str, on_turn=None) -> dict:
    """
    Run the two-round executive meeting.

    on_turn: optional callable(round: int, role: str, output: str, context_from: list[str])
             fired immediately after each agent completes its task, enabling live display.
    """
    llm = LLM(model=f"anthropic/{model}")
    agents = _make_agents(llm)

    case_block = f"--- CASE STUDY ---\n{case_study}\n--- END CASE STUDY ---"
    r1_tasks = _make_round1_tasks(agents, case_block)
    r2_tasks = _make_round2_tasks(agents, case_block, r1_tasks)
    all_tasks = r1_tasks + r2_tasks

    # Map task object id → (round, index-within-round) for the callback
    r1_roles = [t.agent.role for t in r1_tasks]
    r2_roles = [t.agent.role for t in r2_tasks]

    def _task_callback(output):
        if on_turn is None:
            return
        role = output.agent
        # Determine which round this output belongs to by checking completion state
        r1_done = all(t.output is not None for t in r1_tasks)
        current_round = 2 if r1_done else 1
        roles_in_round = r2_roles if current_round == 2 else r1_roles
        idx_in_round = roles_in_round.index(role) if role in roles_in_round else 0
        if current_round == 1:
            context_from = [f"R1: {r}" for r in r1_roles[:idx_in_round]]
        else:
            context_from = [f"R1: {r}" for r in r1_roles] + [
                f"R2: {r}" for r in r2_roles[:idx_in_round]
            ]
        on_turn(current_round, role, output.raw, context_from)

    crew = Crew(
        agents=list(agents.values()),
        tasks=all_tasks,
        process=Process.sequential,
        verbose=False,
        task_callback=_task_callback,
    )

    crew.kickoff()

    # Build transcript with round labels and context_from annotations
    transcript = []
    for i, task in enumerate(r1_tasks):
        transcript.append({
            "round": 1,
            "role": task.agent.role,
            "output": task.output.raw,
            "context_from": [f"R1: {r1_roles[j]}" for j in range(i)],
        })
    for i, task in enumerate(r2_tasks):
        transcript.append({
            "round": 2,
            "role": task.agent.role,
            "output": task.output.raw,
            "context_from": [f"R1: {r}" for r in r1_roles] + [
                f"R2: {r2_roles[j]}" for j in range(i)
            ],
        })

    return {
        "final_output": r2_tasks[-1].output.raw,  # Lead Partner round 2 = final recommendation
        "transcript": transcript,
    }
