import { createSlice } from '@reduxjs/toolkit';

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [],
    isProcessing: false,
    error: null,
  },
  reducers: {
    addUserMessage: (state, action) => {
      state.messages.push({
        role: 'user',
        content: action.payload,
        timestamp: new Date().toISOString(),
      });
    },
    addAssistantMessage: (state, action) => {
      state.messages.push({
        role: 'assistant',
        content: action.payload.message,
        toolUsed: action.payload.toolUsed,
        suggestions: action.payload.suggestions || null,
        timestamp: new Date().toISOString(),
      });
    },
    setProcessing: (state, action) => {
      state.isProcessing = action.payload;
    },
    setError: (state, action) => {
      state.error = action.payload;
    },
    clearError: (state) => {
      state.error = null;
    },
    clearChat: (state) => {
      state.messages = [];
      state.error = null;
    },
  },
});

export const {
  addUserMessage,
  addAssistantMessage,
  setProcessing,
  setError,
  clearError,
  clearChat,
} = chatSlice.actions;

export default chatSlice.reducer;
