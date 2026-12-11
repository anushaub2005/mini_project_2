import {
  ArrowRight,
  CheckCircle2,
  Database,
  FileText,
  MessageSquare,
  Sparkles,
  Upload,
} from 'lucide-react';
import { formatBytes, formatDate } from '../api/client';
import StatusBadge from '../components/StatusBadge';

export default function DashboardPage({ analytics, onNavigate }) {
  const stats = [
    {
      label: 'Total Documents',
      value: analytics?.total_documents ?? 0,
      icon: FileText,
      color: 'bg-blue-50 text-blue-600',
    },
    {
      label: 'Processed Documents',
      value: analytics?.processed_documents ?? 0,
      icon: CheckCircle2,
      color: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: 'Questions Asked',
      value: analytics?.total_questions ?? 0,
      icon: MessageSquare,
      color: 'bg-purple-50 text-purple-600',
    },
    {
      label: 'Indexed Text Chunks',
      value: analytics?.total_chunks ?? 0,
      icon: Database,
      color: 'bg-indigo-50 text-indigo-600',
    },
  ];

  const recentDocs = analytics?.recent_documents ?? [];
  const recentChats = analytics?.recent_chats ?? [];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 p-6 sm:p-8 text-white shadow-sm">
        <div className="relative z-10 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur-xs">
              <Sparkles className="h-3.5 w-3.5" />
              Retrieval-Augmented Document Intelligence
            </div>
            <h2 className="mt-3 text-2xl sm:text-3xl font-bold tracking-tight">
              Welcome to DocuMind AI
            </h2>
            <p className="mt-2 text-sm sm:text-base text-blue-100">
              Upload PDF, DOCX, or TXT files to build a semantic knowledge base and ask
              grounded questions with instant page-level citations.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => onNavigate('documents')}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-blue-700 shadow-sm hover:bg-blue-50 transition"
            >
              <Upload className="h-4 w-4" />
              Upload Documents
            </button>
            <button
              onClick={() => onNavigate('chat')}
              className="inline-flex items-center gap-2 rounded-xl bg-white/15 px-4 py-2.5 text-sm font-semibold text-white ring-1 ring-white/25 hover:bg-white/25 transition"
            >
              <MessageSquare className="h-4 w-4" />
              Ask AI Assistant
            </button>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.label}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-slate-500">{stat.label}</span>
                <div className={`rounded-xl p-2.5 ${stat.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
                {stat.value}
              </p>
            </div>
          );
        })}
      </div>

      {/* Recent Activity Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Document Uploads */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-slate-900">Recent Document Uploads</h3>
            <button
              onClick={() => onNavigate('documents')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-700"
            >
              View all <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          {recentDocs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 py-10 text-center">
              <FileText className="mx-auto h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm text-slate-500">No documents uploaded yet.</p>
              <button
                onClick={() => onNavigate('documents')}
                className="mt-3 text-xs font-semibold text-blue-600 hover:underline"
              >
                Upload your first document
              </button>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {recentDocs.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between py-3 gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-800">{doc.name}</p>
                    <p className="text-xs text-slate-500">
                      {doc.file_type.toUpperCase()} • {formatBytes(doc.file_size)} •{' '}
                      {formatDate(doc.upload_date)}
                    </p>
                  </div>
                  <StatusBadge status={doc.processing_status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Chat Activity */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-slate-900">Recent Chat Activity</h3>
            <button
              onClick={() => onNavigate('chat')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-purple-600 hover:text-purple-700"
            >
              Open chat <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          {recentChats.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 py-10 text-center">
              <MessageSquare className="mx-auto h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm text-slate-500">No questions asked yet.</p>
              <button
                onClick={() => onNavigate('chat')}
                className="mt-3 text-xs font-semibold text-purple-600 hover:underline"
              >
                Start a conversation
              </button>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {recentChats.map((chat) => (
                <div key={chat.id} className="py-3">
                  <p className="text-sm font-medium text-slate-800 line-clamp-1">
                    {chat.user_question}
                  </p>
                  <p className="mt-1 text-xs text-slate-500 line-clamp-2">{chat.ai_answer}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{formatDate(chat.timestamp)}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
