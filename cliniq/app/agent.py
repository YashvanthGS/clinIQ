"""
cliniq/app/agent.py
Direct Groq agent with malformed tool-call recovery.
"""
from __future__ import annotations

import json
import re
from langchain_chroma import Chroma
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, AIMessage

from app.config import settings
from app.tools import build_tools
from app.guardrails import apply_guardrails, ClinIQResponse


def _build_llm():
    if settings.backend == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=settings.groq_llm_model,
            api_key=settings.groq_api_key,
            temperature=0,
        )
    elif settings.backend == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=settings.ollama_llm_model,
            base_url=settings.ollama_base_url,
            temperature=0,
        )
    else:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.openai_llm_model,
            temperature=0,
            openai_api_key=settings.openai_api_key,
        )


def _parse_failed_generation(text: str) -> tuple[str, dict] | None:
    """Extract tool name and args from Groq's malformed function call strings."""
    # Matches: <function=tool_name{"key": "val"}> or <function=tool_name {"key": "val"}>
    match = re.search(r'<function=(\w+)\s*(\{.*?\})', text, re.DOTALL)
    if match:
        tool_name = match.group(1)
        try:
            args = json.loads(match.group(2))
            return tool_name, args
        except json.JSONDecodeError:
            return tool_name, {}
    return None


class SimpleAgent:
    def __init__(self, llm, tools):
        self.llm = llm.bind_tools(tools)
        self.tools = {t.name: t for t in tools}
        self.system = SystemMessage(content=(
            "You are ClinIQ, an expert clinical research assistant. "
            "Use retrieve_from_documents for questions about trial content. "
            "Use query_trial_database for trial metadata like phase, status, enrollment. "
            "Use web_search for recent regulatory updates. "
            "Always cite sources in your answer using [SOURCE N | file=... | page=...] labels."
        ))

    def _run_tool(self, tool_name: str, args: dict) -> str:
        if tool_name not in self.tools:
            return f"Tool '{tool_name}' not found."
        try:
            # Extract the most relevant string argument
            tool_input = (
                args.get("query") or
                args.get("status") or
                args.get("indication") or
                args.get("__arg1") or
                json.dumps(args)
            )
            # For database tool, pass full JSON so all keys are available
            if tool_name == "query_trial_database":
                tool_input = json.dumps(args)
            return str(self.tools[tool_name].func(tool_input))
        except Exception as e:
            return f"Tool error: {e}"

    def invoke(self, inputs: dict) -> dict:
        question = inputs.get("messages", [{}])[-1].get("content", "")
        messages = [self.system, HumanMessage(content=question)]

        for _ in range(6):
            try:
                response = self.llm.invoke(messages)
            except Exception as e:
                error_str = str(e)
                # Groq rejected the tool call — parse from failed_generation
                parsed = _parse_failed_generation(error_str)
                if parsed:
                    tool_name, args = parsed
                    result = self._run_tool(tool_name, args)
                    # Inject a fake tool result and continue with plain LLM
                    plain_llm = _build_llm()
                    followup = plain_llm.invoke([
                        self.system,
                        HumanMessage(content=question),
                        HumanMessage(content=f"Tool result from {tool_name}:\n{result}\n\nBased on this, answer the original question and cite sources."),
                    ])
                    return {"messages": [followup]}
                return {"messages": [AIMessage(content=f"Agent error: {e}")]}

            messages.append(response)

            if not response.tool_calls:
                return {"messages": messages}

            for tool_call in response.tool_calls:
                result = self._run_tool(tool_call["name"], tool_call.get("args", {}))
                messages.append(ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"],
                ))

        return {"messages": messages}


def build_agent(vector_store: Chroma) -> SimpleAgent:
    llm = _build_llm()
    tools = build_tools(vector_store)
    return SimpleAgent(llm, tools)


def query(agent_executor: SimpleAgent, question: str) -> ClinIQResponse:
    try:
        result = agent_executor.invoke({
            "messages": [{"role": "user", "content": question}]
        })
        messages = result.get("messages", [])
        if messages:
            last = messages[-1]
            raw_answer = last.content if hasattr(last, "content") else str(last)
        else:
            raw_answer = str(result)
    except Exception as exc:
        raw_answer = f"Agent error: {exc}"

    return apply_guardrails(raw_answer)