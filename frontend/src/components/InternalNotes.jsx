import { useState } from 'react';
import api from '../api';

export default function InternalNotes({ candidate, onUpdate }) {
  const [notes, setNotes] = useState(candidate.internal_notes || '');
  const [saving, setSaving] = useState(false);

  const saveNotes = async () => {
    setSaving(true);
    try {
      await api.put(`/candidates/${candidate.id}`, { internal_notes: notes });
      onUpdate();
    } catch (err) {
      alert('Failed to save notes');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center gap-2 mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Internal Notes</h2>
        <span className="px-2 py-0.5 bg-amber-100 text-amber-700 text-xs font-medium rounded-md border border-amber-200">Admin only</span>
      </div>
      <textarea
        value={notes}
        onChange={e => setNotes(e.target.value)}
        placeholder="Add private notes about this candidate..."
        rows={4}
        className="w-full px-4 py-3 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
      />
      <div className="flex justify-end mt-3">
        <button
          onClick={saveNotes}
          disabled={saving}
          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white px-5 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          {saving ? 'Saving...' : 'Save Notes'}
        </button>
      </div>
    </div>
  );
}