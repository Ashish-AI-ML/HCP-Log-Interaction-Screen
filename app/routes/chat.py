from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.models import Interaction
from app.agent.graph import run_agent

router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """Primary chat endpoint — receives user message, invokes LangGraph agent."""
    try:
        result = run_agent(
            user_message=request.message,
            current_form_state=request.current_form_state.model_dump() if request.current_form_state else {},
            current_interaction_id=request.current_interaction_id,
            db=db,
        )

        return ChatResponse(
            tool_used=result.get("tool_used", "unknown"),
            form_delta=result.get("form_delta"),
            assistant_message=result.get("assistant_message", ""),
            suggestions=result.get("suggestions"),
            interaction_id=result.get("interaction_id"),
            highlighted_fields=result.get("highlighted_fields"),
        )
    except Exception as e:
        return ChatResponse(
            tool_used="error",
            form_delta=None,
            assistant_message=f"An error occurred: {str(e)}. Please try again.",
        )


@router.get("/interactions")
async def list_interactions(db: Session = Depends(get_db)):
    """List all interactions, most recent first."""
    interactions = (
        db.query(Interaction).order_by(Interaction.created_at.desc()).limit(20).all()
    )
    return [interaction.to_dict() for interaction in interactions]


@router.get("/interactions/{interaction_id}")
async def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    """Get a single interaction by ID."""
    interaction = (
        db.query(Interaction).filter(Interaction.id == interaction_id).first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction.to_dict()
