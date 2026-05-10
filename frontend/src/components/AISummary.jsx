import { useState } from 'react';
import api from '../api';

export default function AISummary({ candidateId }) {
  const [summary, setSummary] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const generate = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.post(`/candidates/${candidateId}/summary`);
      setSummary(res.data.summary);
    } catch (err) {
      setError('Failed to generate summary');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-900">AI Summary</h2>
        <button
          onClick={generate}
          disabled={loading}
          className="bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin inline-block" />
              Generating...
            </span>
          ) : (
            'Generate Summary'
          )}
        </button>
      </div>

      {error && (
        <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
          {error}
        </div>
      )}

      {summary ? (
        <div className="p-4 bg-purple-50 border border-purple-100 rounded-lg">
          <p className="text-sm text-gray-800 leading-relaxed">{summary}</p>
        </div>
      ) : (
        <div className="text-center py-8 text-gray-400 bg-gray-50 rounded-lg border border-dashed border-gray-200">
          <p className="text-sm">No summary generated yet.</p>
          <p className="text-xs mt-1">Click the button above to generate an AI summary.</p>
        </div>
      )}
    </div>
  );
}