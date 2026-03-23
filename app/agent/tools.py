import json
import re
from datetime import date, datetime
from typing import Optional
from sqlalchemy.orm import Session
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from app.config import settings
from app.models import Interaction
from app.agent.prompts import (
    SYSTEM_PROMPT,
    EXTRACTION_PROMPT,
    DELTA_PROMPT,
    SUGGESTION_PROMPT,
    VALIDATION_PROMPT,
    RETRIEVAL_PROMPT,
)
import signal
import threading


def get_llm(model: Optional[str] = None):
    return ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model_name=model or settings.PRIMARY_MODEL,
        temperature=0.1,
        timeout=15,
        max_retries=1,
    )


def parse_json_response(text: str) -> dict:
    """Parse JSON from LLM response, handling markdown code blocks."""
    text = text.strip()
    code_block = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if code_block:
        text = code_block.group(1).strip()
    for start_char, end_char in [("{", "}"), ("[", "]")]:
        start_idx = text.find(start_char)
        end_idx = text.rfind(end_char)
        if start_idx != -1 and end_idx != -1:
            text = text[start_idx : end_idx + 1]
            break
    return json.loads(text)


def llm_call_with_timeout(prompt: str, system_prompt: str = SYSTEM_PROMPT, timeout_sec: int = 20) -> Optional[str]:
    """Call LLM with hard timeout. Returns None if times out."""
    result = [None]
    error = [None]

    def _call():
        try:
            for model in [settings.PRIMARY_MODEL, settings.FALLBACK_MODEL]:
                try:
                    llm = get_llm(model)
                    response = llm.invoke(
                        [SystemMessage(content=system_prompt), HumanMessage(content=prompt)]
                    )
                    result[0] = response.content
                    return
                except Exception as e:
                    if model == settings.FALLBACK_MODEL:
                        error[0] = str(e)
                    continue
        except Exception as e:
            error[0] = str(e)

    thread = threading.Thread(target=_call, daemon=True)
    thread.start()
    thread.join(timeout=timeout_sec)

    if thread.is_alive():
        # Thread timed out — LLM unreachable
        return None
    return result[0]


# ──────────────────────────────────────────────────────────
# Local Fallback Extractors (when LLM is unreachable)
# ──────────────────────────────────────────────────────────

def _local_extract_fields(text: str) -> dict:
    """Regex-based field extraction fallback when LLM is unavailable."""
    fields = {
        "hcp_name": None, "date": None, "time": None,
        "interaction_type": None, "attendees": [], "sentiment": None,
        "materials": [], "samples": [], "topics": None,
        "outcomes": None, "followups": None,
    }

    # Extract HCP name (Dr. Firstname Lastname)
    name_match = re.search(r"(?:Dr\.?\s+|Doctor\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text)
    if name_match:
        fields["hcp_name"] = "Dr. " + name_match.group(1)

    # Date
    if any(w in text.lower() for w in ["today", "this morning", "this afternoon"]):
        fields["date"] = date.today().isoformat()
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if date_match:
        fields["date"] = date_match.group(1)

    # Interaction type
    type_map = {
        "met": "Meeting", "meeting": "Meeting", "meet": "Meeting",
        "call": "Call", "called": "Call", "phone": "Call",
        "email": "Email", "emailed": "Email", "mail": "Email",
        "conference": "Conference", "summit": "Conference",
    }
    for word, itype in type_map.items():
        if word in text.lower():
            fields["interaction_type"] = itype
            break

    # Sentiment
    sentiment_map = {
        "positive": "Positive", "optimistic": "Positive", "enthusiastic": "Positive",
        "interested": "Positive", "happy": "Positive", "receptive": "Positive",
        "negative": "Negative", "pessimistic": "Negative", "concerned": "Negative",
        "hostile": "Negative", "rejected": "Negative", "uninterested": "Negative",
        "neutral": "Neutral",
    }
    for word, sentiment in sentiment_map.items():
        if word in text.lower():
            fields["sentiment"] = sentiment
            break

    # Materials (shared/distributed keywords)
    mat_match = re.search(r"(?:shared|gave|distributed|provided|presented)\s+(?:the\s+)?(.+?)(?:\.|,|$)", text, re.IGNORECASE)
    if mat_match:
        materials_text = mat_match.group(1).strip()
        fields["materials"] = [materials_text] if materials_text else []

    # Topics (discussed/about keywords)
    topic_match = re.search(r"(?:discussed|about|regarding|on|topic)\s+(.+?)(?:\.|,|she|he|they|$)", text, re.IGNORECASE)
    if topic_match:
        fields["topics"] = topic_match.group(1).strip()

    return fields


def _local_extract_delta(text: str, current_state: dict) -> dict:
    """Regex-based delta extraction for edit operations."""
    delta = {}

    # Name changes
    name_match = re.search(r"(?:name\s+(?:was|is|should be)\s+|actually\s+)(?:Dr\.?\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text)
    if name_match:
        delta["hcp_name"] = "Dr. " + name_match.group(1)

    # Sentiment changes
    for sentiment in ["Positive", "Negative", "Neutral"]:
        if sentiment.lower() in text.lower():
            delta["sentiment"] = sentiment

    # Interaction type changes
    type_map = {"meeting": "Meeting", "call": "Call", "email": "Email", "conference": "Conference"}
    for word, itype in type_map.items():
        if word in text.lower() and ("change" in text.lower() or "actually" in text.lower() or "was" in text.lower()):
            delta["interaction_type"] = itype

    # Date changes
    if "today" in text.lower():
        delta["date"] = date.today().isoformat()
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if date_match:
        delta["date"] = date_match.group(1)

    return delta


def _local_suggest_followups(form_state: dict) -> list:
    """Generate basic follow-up suggestions based on form content."""
    suggestions = []
    hcp = form_state.get("hcp_name", "the HCP")

    if form_state.get("sentiment") == "Positive":
        suggestions.append({"action": f"Schedule follow-up meeting with {hcp}", "priority": "high", "timeframe": "Within 1 week"})
        suggestions.append({"action": "Share additional clinical data", "priority": "medium", "timeframe": "Within 3 days"})
    elif form_state.get("sentiment") == "Negative":
        suggestions.append({"action": f"Address concerns raised by {hcp}", "priority": "high", "timeframe": "Within 2 days"})
        suggestions.append({"action": "Prepare counter-arguments with data", "priority": "high", "timeframe": "Within 1 week"})
    else:
        suggestions.append({"action": f"Follow up with {hcp}", "priority": "medium", "timeframe": "Within 2 weeks"})

    if form_state.get("materials"):
        suggestions.append({"action": "Send follow-up email with additional materials", "priority": "medium", "timeframe": "Within 3 days"})

    if form_state.get("topics"):
        suggestions.append({"action": f"Research latest updates on {form_state['topics']}", "priority": "low", "timeframe": "Within 1 week"})

    return suggestions[:4]


def _local_validate(form_state: dict) -> dict:
    """Validate form fields locally."""
    missing_required = []
    missing_recommended = []
    for field in ["hcp_name", "date", "interaction_type"]:
        if not form_state.get(field):
            missing_required.append(field)
    for field in ["topics", "sentiment", "outcomes"]:
        if not form_state.get(field):
            missing_recommended.append(field)

    if missing_required:
        msg = f"⚠️ Missing required fields: {', '.join(missing_required)}. Could you provide those details?"
    elif missing_recommended:
        msg = f"ℹ️ Almost complete! Consider adding: {', '.join(missing_recommended)}."
    else:
        msg = "✅ All fields look good!"

    return {
        "missing_required": missing_required,
        "missing_recommended": missing_recommended,
        "issues": [],
        "message": msg,
    }


# ──────────────────────────────────────────────────────────
# Tool 1: Log Interaction (Mandatory)
# ──────────────────────────────────────────────────────────
def log_interaction(user_message: str, db: Session) -> dict:
    """Convert free-text description into a structured interaction record."""
    today = date.today().isoformat()
    prompt = EXTRACTION_PROMPT.format(user_message=user_message, today=today)

    # Try LLM first, fall back to local extraction
    raw = llm_call_with_timeout(prompt, timeout_sec=20)
    if raw is not None:
        try:
            fields = parse_json_response(raw)
        except json.JSONDecodeError:
            fields = _local_extract_fields(user_message)
            fields["_fallback"] = True
    else:
        fields = _local_extract_fields(user_message)
        fields["_fallback"] = True

    # Clean and validate fields
    valid_types = ["Meeting", "Call", "Email", "Conference"]
    valid_sentiments = ["Positive", "Neutral", "Negative"]

    if fields.get("interaction_type") and fields["interaction_type"] not in valid_types:
        fields["interaction_type"] = None
    if fields.get("sentiment") and fields["sentiment"] not in valid_sentiments:
        fields["sentiment"] = None

    for list_field in ["attendees", "materials", "samples"]:
        if list_field not in fields or not isinstance(fields.get(list_field), list):
            fields[list_field] = []

    was_fallback = fields.pop("_fallback", False)

    # Save to database
    interaction_id = None
    if db:
        try:
            db_interaction = Interaction(
                hcp_name=fields.get("hcp_name"),
                date=datetime.strptime(fields["date"], "%Y-%m-%d").date() if fields.get("date") else None,
                time=fields.get("time"),
                interaction_type=fields.get("interaction_type"),
                attendees=fields.get("attendees", []),
                topics=fields.get("topics"),
                materials=fields.get("materials", []),
                samples=fields.get("samples", []),
                sentiment=fields.get("sentiment"),
                outcomes=fields.get("outcomes"),
                followups=fields.get("followups"),
            )
            db.add(db_interaction)
            db.commit()
            db.refresh(db_interaction)
            interaction_id = str(db_interaction.id)
        except Exception:
            db.rollback()

    populated = sum(1 for v in fields.values() if v is not None and v != [])
    total = len(fields)
    missing = total - populated

    msg_parts = [f"✅ Logged interaction with {fields.get('hcp_name', 'the HCP')}."]
    if missing > 0:
        msg_parts.append(f"{missing} field(s) still need information.")
    if was_fallback:
        msg_parts.append("(Used local extraction — Groq API was unreachable)")

    return {
        "tool_used": "log_interaction",
        "form_delta": fields,
        "assistant_message": " ".join(msg_parts),
        "interaction_id": interaction_id,
    }


# ──────────────────────────────────────────────────────────
# Tool 2: Edit Interaction (Mandatory)
# ──────────────────────────────────────────────────────────
def edit_interaction(user_message: str, current_form_state: dict, interaction_id: Optional[str], db: Session) -> dict:
    """Update only the specific fields mentioned in the user's correction."""
    current_state_json = json.dumps(current_form_state, indent=2)
    prompt = DELTA_PROMPT.format(current_state_json=current_state_json, user_message=user_message)

    raw = llm_call_with_timeout(prompt, timeout_sec=20)
    if raw is not None:
        try:
            delta = parse_json_response(raw)
        except json.JSONDecodeError:
            delta = _local_extract_delta(user_message, current_form_state)
    else:
        delta = _local_extract_delta(user_message, current_form_state)

    if not delta:
        return {
            "tool_used": "edit_interaction",
            "form_delta": None,
            "assistant_message": "I couldn't determine which fields to update. Could you be more specific?",
        }

    # Update DB record
    if interaction_id and db:
        try:
            db_interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
            if db_interaction:
                for key, value in delta.items():
                    if key == "date" and value:
                        try:
                            value = datetime.strptime(value, "%Y-%m-%d").date()
                        except ValueError:
                            pass
                    if hasattr(db_interaction, key):
                        setattr(db_interaction, key, value)
                db.commit()
        except Exception:
            db.rollback()

    changed_fields = list(delta.keys())
    return {
        "tool_used": "edit_interaction",
        "form_delta": delta,
        "assistant_message": f"✏️ Updated {', '.join(changed_fields)}. All other fields remain unchanged.",
    }


# ──────────────────────────────────────────────────────────
# Tool 3: Suggest Follow-ups
# ──────────────────────────────────────────────────────────
def suggest_followups(current_form_state: dict) -> dict:
    """Generate context-aware follow-up action suggestions."""
    summary_parts = []
    if current_form_state.get("hcp_name"):
        summary_parts.append(f"HCP: {current_form_state['hcp_name']}")
    if current_form_state.get("sentiment"):
        summary_parts.append(f"Sentiment: {current_form_state['sentiment']}")
    if current_form_state.get("topics"):
        summary_parts.append(f"Topics: {current_form_state['topics']}")
    if current_form_state.get("materials"):
        mats = current_form_state["materials"]
        if isinstance(mats, list):
            summary_parts.append(f"Materials: {', '.join(mats)}")
    if current_form_state.get("interaction_type"):
        summary_parts.append(f"Type: {current_form_state['interaction_type']}")

    interaction_summary = "\n".join(summary_parts) if summary_parts else "No interaction data."
    prompt = SUGGESTION_PROMPT.format(interaction_summary=interaction_summary)

    raw = llm_call_with_timeout(prompt, timeout_sec=20)
    if raw is not None:
        try:
            suggestions = parse_json_response(raw)
            if not isinstance(suggestions, list):
                suggestions = [suggestions]
        except json.JSONDecodeError:
            suggestions = _local_suggest_followups(current_form_state)
    else:
        suggestions = _local_suggest_followups(current_form_state)

    suggestion_text = "💡 **Suggested Follow-ups:**\n"
    for i, s in enumerate(suggestions, 1):
        suggestion_text += f"{i}. {s.get('action', 'N/A')} (Priority: {s.get('priority', 'medium')}, Timeframe: {s.get('timeframe', 'N/A')})\n"

    followup_str = "; ".join([s.get("action", "") for s in suggestions])

    return {
        "tool_used": "suggest_followups",
        "form_delta": {"followups": followup_str},
        "assistant_message": suggestion_text,
        "suggestions": suggestions,
    }


# ──────────────────────────────────────────────────────────
# Tool 4: Validate Data
# ──────────────────────────────────────────────────────────
def validate_data(current_form_state: dict) -> dict:
    """Detect missing or inconsistent fields."""
    current_state_json = json.dumps(current_form_state, indent=2)
    prompt = VALIDATION_PROMPT.format(current_state_json=current_state_json)

    raw = llm_call_with_timeout(prompt, timeout_sec=15)
    if raw is not None:
        try:
            result = parse_json_response(raw)
        except json.JSONDecodeError:
            result = _local_validate(current_form_state)
    else:
        result = _local_validate(current_form_state)

    highlighted = result.get("missing_required", []) + result.get("missing_recommended", [])

    return {
        "tool_used": "validate_data",
        "form_delta": None,
        "assistant_message": result.get("message", "Validation complete."),
        "highlighted_fields": highlighted,
    }


# ──────────────────────────────────────────────────────────
# Tool 5: Retrieve Interaction
# ──────────────────────────────────────────────────────────
def retrieve_interaction(user_message: str, db: Session) -> dict:
    """Fetch previously logged interactions by search criteria."""
    today = date.today().isoformat()
    prompt = RETRIEVAL_PROMPT.format(user_message=user_message, today=today)

    filters = {}
    raw = llm_call_with_timeout(prompt, timeout_sec=15)
    if raw is not None:
        try:
            filters = parse_json_response(raw)
        except json.JSONDecodeError:
            pass

    # Local fallback: extract name from message
    if not filters:
        name_match = re.search(r"(?:Dr\.?\s+|Doctor\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", user_message)
        if name_match:
            filters["hcp_name"] = name_match.group(1)

    if not db:
        return {
            "tool_used": "retrieve_interaction",
            "form_delta": None,
            "assistant_message": "🔍 Database not available.",
        }

    query = db.query(Interaction)

    if filters.get("hcp_name"):
        query = query.filter(Interaction.hcp_name.ilike(f"%{filters['hcp_name']}%"))
    if filters.get("interaction_type"):
        query = query.filter(Interaction.interaction_type == filters["interaction_type"])
    if filters.get("sentiment"):
        query = query.filter(Interaction.sentiment == filters["sentiment"])
    if filters.get("date_from"):
        try:
            d = datetime.strptime(filters["date_from"], "%Y-%m-%d").date()
            query = query.filter(Interaction.date >= d)
        except ValueError:
            pass
    if filters.get("date_to"):
        try:
            d = datetime.strptime(filters["date_to"], "%Y-%m-%d").date()
            query = query.filter(Interaction.date <= d)
        except ValueError:
            pass

    results = query.order_by(Interaction.created_at.desc()).limit(5).all()

    if not results:
        return {
            "tool_used": "retrieve_interaction",
            "form_delta": None,
            "assistant_message": "🔍 No matching interactions found. Try different search criteria.",
        }

    latest = results[0]
    form_data = latest.to_dict()
    interaction_id = form_data.pop("id", None)
    form_data.pop("created_at", None)
    form_data.pop("updated_at", None)

    count = len(results)
    msg = f"🔍 Found {count} interaction(s). Showing the most recent: "
    msg += f"{latest.interaction_type or 'Interaction'} with {latest.hcp_name or 'Unknown HCP'}"
    if latest.date:
        msg += f" on {latest.date.isoformat()}"
    if latest.sentiment:
        msg += f" — {latest.sentiment}"
    msg += "."

    return {
        "tool_used": "retrieve_interaction",
        "form_delta": form_data,
        "assistant_message": msg,
        "interaction_id": interaction_id,
    }
