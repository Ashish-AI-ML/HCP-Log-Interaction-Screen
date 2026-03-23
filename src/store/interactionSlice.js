import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  hcp_name: null,
  date: null,
  time: null,
  interaction_type: null,
  attendees: [],
  topics: null,
  materials: [],
  samples: [],
  sentiment: null,
  outcomes: null,
  followups: null,
  loading: false,
  highlightedFields: [],
  currentInteractionId: null,
};

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    setAllFields: (state, action) => {
      const fields = action.payload;
      Object.keys(fields).forEach((key) => {
        if (key in state && key !== 'loading' && key !== 'highlightedFields' && key !== 'currentInteractionId') {
          state[key] = fields[key];
        }
      });
      state.highlightedFields = [];
    },
    patchFields: (state, action) => {
      const delta = action.payload;
      Object.keys(delta).forEach((key) => {
        if (key in state && key !== 'loading' && key !== 'highlightedFields' && key !== 'currentInteractionId') {
          state[key] = delta[key];
        }
      });
      state.highlightedFields = [];
    },
    clearForm: (state) => {
      Object.assign(state, {
        ...initialState,
        loading: false,
        highlightedFields: [],
        currentInteractionId: null,
      });
    },
    setLoading: (state, action) => {
      state.loading = action.payload;
    },
    highlightMissing: (state, action) => {
      state.highlightedFields = action.payload || [];
    },
    setInteractionId: (state, action) => {
      state.currentInteractionId = action.payload;
    },
  },
});

export const {
  setAllFields,
  patchFields,
  clearForm,
  setLoading,
  highlightMissing,
  setInteractionId,
} = interactionSlice.actions;

export default interactionSlice.reducer;
