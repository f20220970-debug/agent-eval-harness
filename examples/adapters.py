"""Adapters that expose each project's agent as `fn(input_dict) -> output`.

Install the sibling project on the path and point suites.yaml at these.
"""


def sql_agent(inp: dict):
    from sql_agent.agent import SQLAgent
    from sql_agent.llm import OpenAIChat
    from sql_agent.sandbox import Sandbox
    agent = SQLAgent(OpenAIChat(), Sandbox(inp.get("db", "data/claims.db")))
    ans = agent.ask(inp["question"])
    return ans.result.rows if ans.ok else None


def policy_rag(inp: dict):
    from rag.answer import Answerer
    from rag.pipeline import Pipeline
    ans, _ = Pipeline(inp.get("corpus", "corpus/docs"), answerer=Answerer()).ask(inp["question"])
    return ans.text


def doc_extractor(inp: dict):
    from extractor.llm_extractor import LLMExtractor
    from extractor.pdf import read_text
    return LLMExtractor().extract(inp["doc_type"], read_text(inp["path"])).fields


def voice_agent(inp: dict):
    from voice_agent.agent import CallState, VoiceAgent
    from voice_agent.brains import LLMBrain
    agent, state = VoiceAgent(LLMBrain()), CallState()
    reply = ""
    for turn in inp["turns"]:
        reply = agent.turn(turn, state)
        if state.outcome:
            break
    return {"outcome": state.outcome, "reply": reply}
