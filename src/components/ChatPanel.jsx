import React, { useState, useRef, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { addUserMessage, addAssistantMessage, setProcessing, setError, clearError } from '../store/chatSlice';
import { setAllFields, patchFields, setLoading, highlightMissing, setInteractionId, clearForm } from '../store/interactionSlice';
import { sendChatMessage } from '../services/api';

const TOOL_LABELS = {
  log_interaction: '📝 Log',
  edit_interaction: '✏️ Edit',
  suggest_followups: '💡 Suggest',
  validate_data: '✅ Validate',
  retrieve_interaction: '🔍 Retrieve',
};

const QUICK_PROMPTS = [
  '💬 "Met Dr. Sharma today, discussed OncoBoost Phase III, she seemed positive, shared the efficacy brochure"',
  '✏️ "Change the sentiment to Neutral and add Dr. Lee as an attendee"',
  '💡 "Suggest follow-up actions based on this interaction"',
  '✅ "Validate the current form for missing fields"',
  '🔍 "Show me my last interaction with Dr. Smith"',
];

export default function ChatPanel() {
  const dispatch = useDispatch();
  const { messages, isProcessing, error } = useSelector((state) => state.chat);
  const interaction = useSelector((state) => state.interaction);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isProcessing]);

  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => dispatch(clearError()), 5000);
      return () => clearTimeout(timer);
    }
  }, [error, dispatch]);

  const getCurrentFormState = () => ({
    hcp_name: interaction.hcp_name,
    date: interaction.date,
    time: interaction.time,
    interaction_type: interaction.interaction_type,
    attendees: interaction.attendees,
    topics: interaction.topics,
    materials: interaction.materials,
    samples: interaction.samples,
    sentiment: interaction.sentiment,
    outcomes: interaction.outcomes,
    followups: interaction.followups,
  });

  const handleSend = async (messageText) => {
    const msg = (messageText || input).trim();
    if (!msg || isProcessing) return;

    setInput('');
    dispatch(addUserMessage(msg));
    dispatch(setProcessing(true));
    dispatch(setLoading(true));

    try {
      const response = await sendChatMessage(
        msg,
        messages,
        getCurrentFormState(),
        interaction.currentInteractionId
      );

      // Dispatch form updates based on tool used
      if (response.form_delta) {
        if (response.tool_used === 'log_interaction' || response.tool_used === 'retrieve_interaction') {
          dispatch(setAllFields(response.form_delta));
        } else {
          dispatch(patchFields(response.form_delta));
        }
      }

      // Set interaction ID
      if (response.interaction_id) {
        dispatch(setInteractionId(response.interaction_id));
      }

      // Highlight missing fields
      if (response.highlighted_fields) {
        dispatch(highlightMissing(response.highlighted_fields));
      }

      dispatch(addAssistantMessage({
        message: response.assistant_message,
        toolUsed: response.tool_used,
        suggestions: response.suggestions,
      }));
    } catch (err) {
      console.error('Chat error:', err);
      dispatch(setError(err.response?.data?.detail || 'Failed to get response. Please try again.'));
      dispatch(addAssistantMessage({
        message: '❌ Sorry, something went wrong. Please try again.',
        toolUsed: 'error',
      }));
    } finally {
      dispatch(setProcessing(false));
      dispatch(setLoading(false));
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleTextareaInput = (e) => {
    setInput(e.target.value);
    // Auto-resize
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
  };

  return (
    <div className="panel-right">
      <div className="chat-header">
        <h2>
          <span className="icon">🤖</span>
          AI Assistant
          <span className="status-dot" />
        </h2>
      </div>

      {messages.length === 0 && !isProcessing ? (
        <div className="welcome-container">
          <div className="welcome-card">
            <span className="welcome-icon">🧬</span>
            <h3>HCP Interaction Assistant</h3>
            <p>
              Describe your HCP interaction in natural language and I'll structure it for you.
              Try one of these examples:
            </p>
            <div className="welcome-suggestions">
              {QUICK_PROMPTS.map((prompt, idx) => (
                <button
                  key={idx}
                  className="suggestion-chip"
                  onClick={() => {
                    const cleanPrompt = prompt.replace(/^[^\s]+ "/, '').replace(/"$/, '');
                    handleSend(cleanPrompt);
                  }}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="chat-messages">
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-bubble">
                {msg.role === 'assistant' && msg.toolUsed && (
                  <div className="tool-badge">
                    {TOOL_LABELS[msg.toolUsed] || msg.toolUsed}
                  </div>
                )}
                <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                {msg.suggestions && msg.suggestions.length > 0 && (
                  <div className="suggestions-panel">
                    {msg.suggestions.map((s, i) => (
                      <div key={i} className="suggestion-item">
                        <span className={`suggestion-priority priority-${s.priority}`}>
                          {s.priority}
                        </span>
                        <span>{s.action} — <em>{s.timeframe}</em></span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <div className="message-meta">
                {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </div>
            </div>
          ))}

          {isProcessing && (
            <div className="message assistant">
              <div className="message-bubble">
                <div className="typing-indicator">
                  <span /><span /><span />
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      )}

      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <textarea
            ref={textareaRef}
            className="chat-input"
            placeholder="Describe your HCP interaction..."
            value={input}
            onChange={handleTextareaInput}
            onKeyDown={handleKeyDown}
            disabled={isProcessing}
            rows={1}
            id="chat-textarea"
          />
          <button
            className="send-button"
            onClick={() => handleSend()}
            disabled={!input.trim() || isProcessing}
            id="send-button"
            aria-label="Send message"
          >
            ➤
          </button>
        </div>
      </div>

      {error && <div className="error-toast">{error}</div>}
    </div>
  );
}
