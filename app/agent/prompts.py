SYSTEM_PROMPT = """You are an AI assistant inside a pharmaceutical CRM for field representatives.
You help log, edit, and manage HCP (Healthcare Professional) interaction records.
Always return structured JSON when asked to extract or edit fields. Never include prose outside the JSON when extracting.

Field definitions:
- hcp_name: string | null — Full name of the Healthcare Professional
- date: ISO date string (YYYY-MM-DD) | null
- time: HH:MM string | null
- interaction_type: "Meeting" | "Call" | "Email" | "Conference" | null
- attendees: string[] | [] — List of other attendees
- sentiment: "Positive" | "Neutral" | "Negative" | null
- materials: string[] | [] — Materials shared during interaction
- samples: string[] | [] — Product samples distributed
- topics: string | null — Topics discussed
- outcomes: string | null — Key outcomes of the interaction
- followups: string | null — Follow-up actions planned
"""

INTENT_PROMPT = """Classify the user's intent from the following message.
Return ONLY one of these exact strings: log_new, edit_existing, suggest_followups, validate_fields, retrieve_interaction

Guidelines:
- "log_new": User describes a new interaction or meeting they had (e.g. "Met Dr. X today...", "Had a call with...", "Log my meeting...")
- "edit_existing": User wants to correct or update specific fields of an already-logged interaction (e.g. "Actually the name was...", "Change the sentiment to...", "Update the date...")
- "suggest_followups": User asks for follow-up suggestions or next steps (e.g. "What should I do next?", "Suggest follow-ups", "Any recommendations?")
- "validate_fields": User asks to check or validate the current form (e.g. "Is everything filled?", "Check for missing fields", "Validate the form")
- "retrieve_interaction": User wants to find/fetch a previous interaction (e.g. "Show me my last meeting with...", "Find interactions from...", "Get the record for...")

User message: "{user_message}"

Return ONLY the intent string, nothing else."""

EXTRACTION_PROMPT = """Extract interaction fields from the user message.
Return ONLY valid JSON with these fields (use null for missing fields, [] for missing arrays):
{{
  "hcp_name": null,
  "date": null,
  "time": null,
  "interaction_type": null,
  "attendees": [],
  "sentiment": null,
  "materials": [],
  "samples": [],
  "topics": null,
  "outcomes": null,
  "followups": null
}}

Important rules:
- For date: use ISO format YYYY-MM-DD. If user says "today", use "{today}".
- For interaction_type: must be one of "Meeting", "Call", "Email", "Conference" or null.
- For sentiment: must be one of "Positive", "Neutral", "Negative" or null.
- Infer fields when clearly implied (e.g. "met" implies interaction_type="Meeting").
- Return ONLY the JSON object, no explanation or markdown.

User message: "{user_message}"
"""

DELTA_PROMPT = """The user wants to correct specific fields in an existing interaction record.
Current form state:
{current_state_json}

User correction message: "{user_message}"

Return ONLY the fields that should change as a JSON object.
Do NOT include unchanged fields.
Do NOT include null fields unless the user explicitly wants to clear a field.
Return ONLY the JSON object, no explanation.

Example:
User: "Actually name was Dr. John and sentiment negative"
Output: {{"hcp_name": "Dr. John", "sentiment": "Negative"}}
"""

SUGGESTION_PROMPT = """Based on this HCP interaction, suggest 2-4 follow-up actions.
Context:
{interaction_summary}

Return a JSON array of follow-up suggestions:
[
  {{ "action": "string describing the follow-up", "priority": "high|medium|low", "timeframe": "when to do it" }}
]

Focus on life sciences sales context: clinical data sharing, meeting scheduling, sample drops, advisory board opportunities, key opinion leader engagement.
Return ONLY the JSON array, no explanation.
"""

VALIDATION_PROMPT = """Check the following interaction form for completeness and consistency.
Current form state:
{current_state_json}

Required fields: hcp_name, date, interaction_type
Recommended fields: topics, sentiment, outcomes

Return a JSON object:
{{
  "missing_required": ["list of missing required field names"],
  "missing_recommended": ["list of missing recommended field names"],
  "issues": ["list of any data consistency issues found"],
  "message": "A friendly, conversational message asking the user to fill in the missing information"
}}

Return ONLY the JSON object, no explanation.
"""

RETRIEVAL_PROMPT = """Extract search parameters from the user's query to find previous interactions.
User query: "{user_message}"

Return a JSON object with search filters (use null for unspecified):
{{
  "hcp_name": null,
  "date_from": null,
  "date_to": null,
  "interaction_type": null,
  "sentiment": null
}}

Rules:
- For names, extract partial or full name
- For dates, use ISO format YYYY-MM-DD. Today is "{today}"
- "last interaction" means most recent, don't set date filters
- Return ONLY the JSON object, no explanation.
"""
