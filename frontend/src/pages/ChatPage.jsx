import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  Bot,
  ChevronDown,
  ChevronUp,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  User,
} from 'lucide-react';
import { api, formatDate } from '../api/client';

function CitationCard({ source }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between gap-2 text-left"
      >
        <div className="flex items-center gap-2 min-w-0">
          <BookOpen className="h-3.5 w-3.5 shrink-0 text-blue-600" />
          <span className="truncate font-semibold text-slate-800">{source.document_name}</span>
          <span className="shrink-0 rounded-md bg-blue-100 px-1.5 py-0.5 text-[11px] font-medium text-blue-700">
            Page {source.page_number}
          </span>
        </div>
        <div className="flex items-center gap-1.5 shrink-0 text-slate-500">
          <span>{Math.round((source.score || 0) * 100)}% match</span>
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </div>
      </button>
      {expanded && source.snippet && (
        <p className="mt-2 border-t border-slate-200 pt-2 text-slate-600 leading-relaxed">
          “{source.snippet}”
        </p>
      )}
    </div>
  );
}

export default function ChatPage({ health, documents, onRefreshAnalytics }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState('');
  const bottomRef = useRef(null);

  const loadHistory = async () => {
    setLoadingHistory(true);
    try {
      const history = await api.getChatHistory();
      setMessages(history);
    } catch (err) {
      setError(err.message || 'Failed to load chat history.');
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    setError('');
    setInput('');
    setLoading(true);

    try {
      const reply = await api.askQuestion(trimmed);
      setMessages((prev) => [...prev, reply]);
      await onRefreshAnalytics();
    } catch (err) {
      setError(err.message || 'Failed to generate answer.');
      setInput(trimmed);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    try {
      await api.clearChatHistory();
      setMessages([]);
      setError('');
      await onRefreshAnalytics();
    } catch (err) {
      setError(err.message || 'Could not clear chat history.');
    }
  };

  const completedDocs = documents.filter((d) => d.processing_status === 'completed');

  return (
    <div className="flex h-[calc(100vh-7rem)] flex-col rounded-2xl border border-slate-200 bg-white shadow-xs overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5 bg-white">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-purple-600 text-white">
            <Sparkles className="h-4.5 w-4.5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">AI Document Assistant</h2>
            <p className="text-xs text-slate-500">
              {completedDocs.length} processed document{completedDocs.length === 1 ? '' : 's'} in
              knowledge base
            </p>
          </div>
        </div>

        <button
          onClick={handleClear}
          disabled={messages.length === 0 || loading}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40 transition"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Clear Chat
        </button>
      </div>

      {/* API Key / Connectivity Warning */}
      {health && !health.llm_configured && (
        <div
          className={`flex items-start gap-3 border-b px-5 py-3 text-xs ${
            health.llm_status === 'invalid_key' || health.llm_status === 'invalid_model'
              ? 'border-rose-200 bg-rose-50 text-rose-900'
              : 'border-amber-200 bg-amber-50 text-amber-900'
          }`}
        >
          <AlertTriangle
            className={`mt-0.5 h-4 w-4 shrink-0 ${
              health.llm_status === 'invalid_key' || health.llm_status === 'invalid_model'
                ? 'text-rose-600'
                : 'text-amber-600'
            }`}
          />
          <div>
            <span className="font-semibold">
              {health.llm_status === 'invalid_key'
                ? 'Invalid Gemini API Key: '
                : health.llm_status === 'missing'
                ? 'Gemini API Key Required: '
                : 'Gemini Connection Issue: '}
            </span>
            {health.llm_message || (
              <>
                Set{' '}
                <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono">
                  GEMINI_API_KEY
                </code>{' '}
                in <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono">backend/.env</code>{' '}
                and restart the backend server to enable AI answer generation.
              </>
            )}
          </div>
        </div>
      )}

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto bg-slate-50/60 p-4 sm:p-6 space-y-6">
        {loadingHistory ? (
          <div className="flex h-full items-center justify-center text-slate-400">
            <Loader2 className="h-6 w-6 animate-spin" />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center max-w-md mx-auto">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-100 to-purple-100 text-blue-600">
              <Bot className="h-7 w-7" />
            </div>
            <h3 className="mt-4 text-lg font-semibold text-slate-900">
              Ask anything about your documents
            </h3>
            <p className="mt-1.5 text-sm text-slate-500">
              Questions are answered strictly from your uploaded documents with page-level source
              citations.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {[
                'Summarize the main points of my uploaded documents.',
                'What key dates or numbers are mentioned?',
                'List the action items or conclusions.',
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => setInput(suggestion)}
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:border-blue-300 hover:text-blue-700 transition"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div key={msg.id} className="space-y-4">
              {/* User Question */}
              <div className="flex justify-end gap-3">
                <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-3 text-sm text-white shadow-xs">
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.user_question}</p>
                </div>
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                  <User className="h-4 w-4" />
                </div>
              </div>

              {/* AI Answer */}
              <div className="flex justify-start gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-purple-600 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="max-w-3xl flex-1 rounded-2xl rounded-tl-sm border border-slate-200 bg-white p-4 shadow-xs space-y-3">
                  <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
                    {msg.ai_answer}
                  </p>

                  {msg.sources && msg.sources.length > 0 && (
                    <div className="border-t border-slate-100 pt-3 space-y-2">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Sources ({msg.sources.length})
                      </p>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {msg.sources.map((src, i) => (
                          <CitationCard key={`${msg.id}-${i}`} source={src} />
                        ))}
                      </div>
                    </div>
                  )}

                  <p className="text-[11px] text-slate-400">{formatDate(msg.timestamp)}</p>
                </div>
              </div>
            </div>
          ))
        )}

        {loading && (
          <div className="flex justify-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-purple-600 text-white">
              <Bot className="h-4 w-4" />
            </div>
            <div className="flex items-center gap-2 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-xs">
              <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
              Retrieving relevant chunks and generating grounded answer...
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Error Banner */}
      {error && (
        <div className="border-t border-rose-200 bg-rose-50 px-5 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* Input Bar */}
      <form
        onSubmit={handleSend}
        className="flex items-center gap-3 border-t border-slate-200 bg-white p-3.5 sm:px-5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your uploaded documents..."
          disabled={loading}
          className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
        />
        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-40 transition"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          <span className="hidden sm:inline">Send</span>
        </button>
      </form>
    </div>
  );
}
