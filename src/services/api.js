import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 120000, // 120s for LLM calls (2 sequential LLM calls per request)
});

export async function sendChatMessage(message, history, currentFormState, currentInteractionId) {
  const response = await api.post('/chat', {
    message,
    history: history.map((m) => ({ role: m.role, content: m.content })),
    current_form_state: currentFormState,
    current_interaction_id: currentInteractionId,
  });
  return response.data;
}

export async function fetchInteractions() {
  const response = await api.get('/interactions');
  return response.data;
}

export async function fetchInteraction(id) {
  const response = await api.get(`/interactions/${id}`);
  return response.data;
}

export default api;
