import re
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage
from app.agent.state import AgentState
from app.agent.tools import (
    log_interaction,
    edit_interaction,
    suggest_followups,
    validate_data,
    retrieve_interaction,
    llm_call_with_timeout,
)
from app.agent.prompts import SYSTEM_PROMPT, INTENT_PROMPT
from sqlalchemy.orm import Session
import threading

# Thread-local storage for DB session
_thread_local = threading.local()


def _set_db(db: Session):
    _thread_local.db = db


def _get_db() -> Session:
    return getattr(_thread_local, "db", None)


def _local_detect_intent(user_message: str) -> str:
    """Keyword-based intent detection fallback when LLM is unreachable."""
    msg = user_message.lower()

    # Edit intent
    edit_words = ["change", "update", "correct", "actually", "fix", "modify", "wrong", "replace", "instead"]
    if any(w in msg for w in edit_words):
        return "edit_existing"

    # Suggest follow-ups
    suggest_words = ["suggest", "follow-up", "followup", "next step", "recommend", "what should", "action"]
    if any(w in msg for w in suggest_words):
        return "suggest_followups"

    # Validate
    validate_words = ["validate", "check", "missing", "complete", "verify", "review the form"]
    if any(w in msg for w in validate_words):
        return "validate_fields"

    # Retrieve
    retrieve_words = ["show me", "find", "fetch", "get", "retrieve", "last interaction", "previous", "history", "search"]
    if any(w in msg for w in retrieve_words):
        return "retrieve_interaction"

    # Default to log
    return "log_new"


def create_agent_graph():
    """Create the LangGraph StateGraph for intent detection and tool routing."""

    def intent_detector(state: AgentState) -> AgentState:
        """LLM-powered intent classification with local fallback."""
        user_message = state["user_message"]
        prompt = INTENT_PROMPT.format(user_message=user_message)

        # Try LLM with 15s timeout, fallback to keyword matching
        raw = llm_call_with_timeout(prompt, system_prompt=SYSTEM_PROMPT, timeout_sec=15)

        if raw is not None:
            raw = raw.strip().lower().replace('"', "").replace("'", "")
            valid_intents = [
                "log_new", "edit_existing", "suggest_followups",
                "validate_fields", "retrieve_interaction",
            ]
            intent = "log_new"
            for valid in valid_intents:
                if valid in raw:
                    intent = valid
                    break
        else:
            # LLM unreachable — use keyword-based detection
            intent = _local_detect_intent(user_message)

        return {**state, "intent": intent}

    def tool_router(state: AgentState) -> str:
        """Route to appropriate tool node based on detected intent."""
        intent = state.get("intent", "log_new")
        routing = {
            "log_new": "log_tool",
            "edit_existing": "edit_tool",
            "suggest_followups": "suggest_tool",
            "validate_fields": "validate_tool",
            "retrieve_interaction": "retrieve_tool",
        }
        return routing.get(intent, "log_tool")

    def log_tool_node(state: AgentState) -> AgentState:
        result = log_interaction(user_message=state["user_message"], db=_get_db())
        return {**state, "tool_output": result, "final_response": result}

    def edit_tool_node(state: AgentState) -> AgentState:
        result = edit_interaction(
            user_message=state["user_message"],
            current_form_state=state.get("current_form_state") or {},
            interaction_id=state.get("current_interaction_id"),
            db=_get_db(),
        )
        return {**state, "tool_output": result, "final_response": result}

    def suggest_tool_node(state: AgentState) -> AgentState:
        result = suggest_followups(current_form_state=state.get("current_form_state") or {})
        return {**state, "tool_output": result, "final_response": result}

    def validate_tool_node(state: AgentState) -> AgentState:
        result = validate_data(current_form_state=state.get("current_form_state") or {})
        return {**state, "tool_output": result, "final_response": result}

    def retrieve_tool_node(state: AgentState) -> AgentState:
        result = retrieve_interaction(user_message=state["user_message"], db=_get_db())
        return {**state, "tool_output": result, "final_response": result}

    # Build the graph
    graph = StateGraph(AgentState)
    graph.add_node("intent_detector", intent_detector)
    graph.add_node("log_tool", log_tool_node)
    graph.add_node("edit_tool", edit_tool_node)
    graph.add_node("suggest_tool", suggest_tool_node)
    graph.add_node("validate_tool", validate_tool_node)
    graph.add_node("retrieve_tool", retrieve_tool_node)

    graph.set_entry_point("intent_detector")

    graph.add_conditional_edges(
        "intent_detector",
        tool_router,
        {
            "log_tool": "log_tool",
            "edit_tool": "edit_tool",
            "suggest_tool": "suggest_tool",
            "validate_tool": "validate_tool",
            "retrieve_tool": "retrieve_tool",
        },
    )

    graph.add_edge("log_tool", END)
    graph.add_edge("edit_tool", END)
    graph.add_edge("suggest_tool", END)
    graph.add_edge("validate_tool", END)
    graph.add_edge("retrieve_tool", END)

    return graph.compile()


agent = create_agent_graph()


def run_agent(
    user_message: str,
    current_form_state: dict = None,
    current_interaction_id: str = None,
    db: Session = None,
) -> dict:
    """Run the agent graph with the given inputs and return the response."""
    _set_db(db)

    initial_state = {
        "messages": [HumanMessage(content=user_message)],
        "user_message": user_message,
        "current_form_state": current_form_state or {},
        "current_interaction_id": current_interaction_id,
        "intent": None,
        "tool_output": None,
        "final_response": None,
    }

    result = agent.invoke(initial_state)
    return result.get("final_response", {
        "tool_used": "error",
        "form_delta": None,
        "assistant_message": "Sorry, I encountered an error. Please try again.",
    })
