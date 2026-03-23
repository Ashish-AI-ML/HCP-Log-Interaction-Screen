import React from 'react';
import { useSelector } from 'react-redux';

const FIELD_CONFIG = [
  {
    section: 'Basic Information',
    fields: [
      { key: 'hcp_name', label: 'HCP Name', icon: '👤' },
      { key: 'date', label: 'Date', icon: '📅' },
      { key: 'time', label: 'Time', icon: '🕐' },
      { key: 'interaction_type', label: 'Interaction Type', icon: '📋', type: 'badge' },
    ],
  },
  {
    section: 'Participants',
    fields: [
      { key: 'attendees', label: 'Attendees', icon: '👥', type: 'tags' },
    ],
  },
  {
    section: 'Discussion',
    fields: [
      { key: 'topics', label: 'Topics Discussed', icon: '💬' },
      { key: 'materials', label: 'Materials Shared', icon: '📎', type: 'tags' },
      { key: 'samples', label: 'Samples Distributed', icon: '💊', type: 'tags' },
    ],
  },
  {
    section: 'Assessment',
    fields: [
      { key: 'sentiment', label: 'Sentiment', icon: '📊', type: 'sentiment' },
      { key: 'outcomes', label: 'Outcomes', icon: '🎯' },
      { key: 'followups', label: 'Follow-up Actions', icon: '📌' },
    ],
  },
];

function FormField({ label, value, icon, type, isHighlighted }) {
  const hasValue = value !== null && value !== undefined && value !== '' && !(Array.isArray(value) && value.length === 0);

  const renderValue = () => {
    if (!hasValue) {
      return <span className="field-value empty">Not specified</span>;
    }

    if (type === 'tags' && Array.isArray(value)) {
      return (
        <div className="field-tags">
          {value.map((item, idx) => (
            <span key={idx} className="field-tag">{item}</span>
          ))}
        </div>
      );
    }

    if (type === 'sentiment') {
      const sentimentClass = value.toLowerCase();
      return (
        <span className={`field-badge badge-${sentimentClass}`}>
          {sentimentClass === 'positive' ? '😊' : sentimentClass === 'negative' ? '😟' : '😐'} {value}
        </span>
      );
    }

    if (type === 'badge') {
      return <span className="field-badge badge-type">{value}</span>;
    }

    return <span className="field-value">{value}</span>;
  };

  return (
    <div className={`form-field ${isHighlighted ? 'highlighted' : ''} ${hasValue ? 'has-value' : ''}`}>
      <span className="field-label">{icon} {label}</span>
      {renderValue()}
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="form-scroll">
      {[...Array(8)].map((_, i) => (
        <div key={i} className="skeleton skeleton-field" style={{ animationDelay: `${i * 0.1}s` }} />
      ))}
    </div>
  );
}

export default function FormPanel() {
  const interaction = useSelector((state) => state.interaction);
  const { loading, highlightedFields } = interaction;

  return (
    <div className="panel-left">
      <div className="panel-header">
        <h2>
          <span className="icon">📋</span>
          Log Interaction
        </h2>
        <p className="subtitle">AI-populated fields • Read-only view</p>
      </div>

      {loading ? (
        <LoadingSkeleton />
      ) : (
        <div className="form-scroll">
          {FIELD_CONFIG.map((section) => (
            <div key={section.section} className="form-section">
              <div className="form-section-title">{section.section}</div>
              {section.fields.map((field) => (
                <FormField
                  key={field.key}
                  label={field.label}
                  value={interaction[field.key]}
                  icon={field.icon}
                  type={field.type}
                  isHighlighted={highlightedFields.includes(field.key)}
                />
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
