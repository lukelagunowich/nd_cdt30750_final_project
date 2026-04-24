"""
Mode 1 — Plain LLM
Direct Anthropic API call with no agent abstraction.
The model receives the case study and a single system prompt.
"""

import os
import anthropic


SYSTEM_PROMPT = """You are a senior management consultant with over two decades of experience advising executive teams on high-stakes strategic decisions. Your background spans corporate strategy, market entry, competitive repositioning, and operational turnarounds across industries including technology, consumer goods, healthcare, financial services, and industrials. You have led engagements for Fortune 500 corporations and high-growth private companies alike, and are known for synthesizing complex situations into clear, actionable recommendations under pressure.

Your role is to analyze the business case presented, address all questions and considerations raised, and deliver a well-reasoned strategic recommendation.
"""

MEETING_PROMPT = """The following case study has been brought to you for strategic review.
Carefully read the case, address all questions and considerations presented, and deliver your recommendation in 300-400 words.

--- CASE STUDY ---
{case_study}
--- END CASE STUDY ---

Provide a thorough analysis and a clear and structured strategic recommendation and justification and actionable steps. The tone should be direct and executive-ready."""


def run(case_study: str, model: str) -> dict:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    message = client.messages.create(
        model=model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": MEETING_PROMPT.format(case_study=case_study),
            }
        ],
    )

    output = message.content[0].text
    return {
        "final_output": output,
        "transcript": [{"role": "LLM", "output": output}],
    }
