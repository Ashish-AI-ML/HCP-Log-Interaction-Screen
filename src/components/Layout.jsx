import React from 'react';
import FormPanel from './FormPanel';
import ChatPanel from './ChatPanel';

export default function Layout() {
  return (
    <div className="app-container">
      <FormPanel />
      <ChatPanel />
    </div>
  );
}
