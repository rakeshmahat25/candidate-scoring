import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import ScoreForm from '../components/ScoreForm';
import AISummary from '../components/AISummary';
import InternalNotes from '../components/InternalNotes';

const statusColors = {
  new: 'bg-blue-100 text-blue-700 border-blue-200',
  reviewed: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  hired: 'bg-green-100 text-green-700 border-green-200',
  rejected: 'bg-red-100 text-red-700 border-red-200',
  archived: 'bg-gray-100 text-gray-600 border-gray-200',
};

const scoreBadge = (score) => {
  if (score >= 4) return 'bg-green-100 text-green-700';
  if (score === 3) return 'bg-yellow-100 text-yellow-700';
  return 'bg-red-100 text-red-700';
};

export default function CandidateDetail() {
  const { id } = useParams();
  const [candidate, setCandidate] = useState(null);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const navigate = useNavigate();

  const fetchCandidate = async () => {
    try {
      const res = await api.get(`/candidates/${id}`);
      setCandidate(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCandidate();
  }, [id]);

  useEffect(() => {
    if (!id) return;

    const token = localStorage.getItem('token');
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
    const sseUrl = `${baseUrl}/candidates/${id}/stream?token=${token}`;

    const eventSource = new EventSource(sseUrl);

    eventSource.onmessage = (event) => {
      const newScore = JSON.parse(event.data);
      setCandidate((prev) => {
        if (!prev) return prev;
        
        // Check if score already exists to avoid duplicates
        const exists = prev.scores.some(s => s.id === newScore.id);
        if (exists) return prev;

        // If reviewer, only add if it's their own score (optional: backend already filters this)
        // But for consistency with the initial fetch, we keep the existing logic.
        return {
          ...prev,
          scores: [newScore, ...prev.scores]
        };
      });
    };

    eventSource.onerror = () => {
      console.error("SSE Connection failed.");
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [id]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center text-gray-500">
          <div className="animate-spin inline-block w-10 h-10 border-4 border-current border-t-transparent rounded-full mb-4" />
          <p>Loading candidate...</p>
        </div>
      </div>
    );
  }

  if (!candidate) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center text-gray-400">
          <p className="text-xl mb-2">Candidate not found</p>
          <button onClick={() => navigate('/')} className="text-blue-600 hover:underline">Go back</button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back button */}
        <button
          onClick={() => navigate('/')}
          className="mb-6 p-2 rounded-xl border border-gray-200 inline-flex items-center text-sm text-gray-600 hover:text-blue-600 transition-colors"
        >
          <span className="mr-1">&larr;</span> Back to candidates
        </button>

        {/* Profile Card */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
            <div className="flex-1">
              <h1 className="text-2xl font-bold text-gray-900">{candidate.name}</h1>
              <p className="text-gray-500 mt-1">{candidate.email}</p>
              <div className="flex flex-wrap gap-2 mt-3">
                <span className={`inline-flex px-3 py-1 rounded-full text-xs font-semibold border ${statusColors[candidate.status] || 'bg-gray-100 text-gray-600'}`}>
                  {candidate.status}
                </span>
                <span className="inline-flex px-3 py-1 rounded-full text-xs font-medium bg-gray-100 text-gray-600 border border-gray-200">
                  {candidate.role_applied}
                </span>
              </div>
            </div>
            <div className="sm:text-right">
              <p className="text-xs text-gray-400 uppercase tracking-wide">Applied</p>
              <p className="text-sm text-gray-600">{new Date(candidate.created_at).toLocaleDateString()}</p>
            </div>
          </div>

          <div className="mt-6 pt-6 border-t border-gray-100">
            <p className="text-xs text-gray-400 uppercase tracking-wide mb-2">Skills</p>
            <div className="flex flex-wrap gap-2">
              {candidate.skills.map((skill, i) => (
                <span key={i} className="px-2.5 py-1 bg-blue-50 text-blue-700 text-xs font-medium rounded-md border border-blue-100">
                  {skill}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Scores Section */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Scores</h2>
            <span className="text-sm text-gray-500">{candidate.scores.length} score(s)</span>
          </div>

          {candidate.scores.length === 0 ? (
            <div className="text-center py-8 text-gray-400 bg-gray-50 rounded-lg border border-dashed border-gray-200">
              <p>No scores submitted yet.</p>
              {user?.role === 'reviewer' && <p className="text-sm mt-1">Use the form below to add a score.</p>}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Category</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Score</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Note</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Reviewer</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {candidate.scores.map(s => (
                    <tr key={s.id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">{s.category}</td>
                      <td className="px-4 py-3">
                        <span className={`inline-flex items-center justify-center w-8 h-8 rounded-full text-sm font-bold ${scoreBadge(s.score)}`}>
                          {s.score}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">{s.note || '-'}</td>
                      <td className="px-4 py-3 text-sm text-gray-500">Reviewer #{s.reviewer_id}</td>
                      <td className="px-4 py-3 text-sm text-gray-500">{new Date(s.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>


        {user?.role === 'reviewer' && (
          <div className="mb-6">
            <ScoreForm candidateId={id} onScoreAdded={fetchCandidate} />
          </div>
        )}


        <div className="mb-6">
          <AISummary candidateId={id} />
        </div>


        {user?.role === 'admin' && (
          <div className="mb-6">
            <InternalNotes candidate={candidate} onUpdate={fetchCandidate} />
          </div>
        )}
      </div>
    </div>
  );
}