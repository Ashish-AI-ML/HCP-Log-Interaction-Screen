from typing import TypedDict, Optional, List, Any, Annotated
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    user_message: str
    current_form_state: Optional[dict]
    current_interaction_id: Optional[str]
    intent: Optional[str]
    tool_output: Optional[dict]
    final_response: Optional[dict]
