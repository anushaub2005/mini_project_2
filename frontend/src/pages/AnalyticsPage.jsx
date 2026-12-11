import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Database,
  FileText,
  MessageSquare,
} from 'lucide-react';

export default function AnalyticsPage({ analytics }) {
  const totalDocs = analytics?.total_documents ?? 0;
  const processedDocs = analytics?.processed_documents ?? 0;
  const failedDocs = analytics?.failed_documents ?? 0;
  const processingDocs = analytics?.processing_documents ?? 0;
  const totalQuestions = analytics?.total_questions ?? 0;
  const totalChunks = analytics?.total_chunks ?? 0;

  const statusBreakdown = analytics?.status_breakdown ?? [];
  const fileTypeBreakdown = analytics?.file_type_breakdown ?? [];
  const topQueried = analytics?.top_queried_documents ?? [];

  const maxTypeCount = Math.max(1, ...fileTypeBreakdown.map((t) => t.count));
  const maxQueryCount = Math.max(1, ...topQueried.map((d) => d.query_count));

  const statusColors = {
    completed: 'bg-emerald-500',
    processing: 'bg-blue-500',
    pending: 'bg-slate-400',
    failed: 'bg-rose-500',
  };

  const typeColors = {
    PDF: 'from-blue-500 to-blue-600',
    DOCX: 'from-purple-500 to-purple-600',
    TXT: 'from-indigo-500 to-indigo-600',
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">Analytics & Insights</h2>
        <p className="mt-1 text-sm text-slate-500">
          Real-time metrics across document ingestion, vector indexing, and RAG queries.
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Total Documents</span>
            <FileText className="h-5 w-5 text-blue-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{totalDocs}</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Processed Rate</span>
            <CheckCircle2 className="h-5 w-5 text-emerald-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">
            {totalDocs > 0 ? `${Math.round((processedDocs / totalDocs) * 100)}%` : '0%'}
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Questions Asked</span>
            <MessageSquare className="h-5 w-5 text-purple-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{totalQuestions}</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Vector Chunks</span>
            <Database className="h-5 w-5 text-indigo-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{totalChunks}</p>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Document Processing Statistics */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h3 className="text-base font-semibold text-slate-900">
            Document Processing Statistics
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            Distribution of documents by pipeline status
          </p>

          <div className="mt-5 space-y-4">
            {statusBreakdown.length === 0 ? (
              <p className="text-sm text-slate-400 py-6 text-center">No document data yet.</p>
            ) : (
              statusBreakdown.map((item) => {
                const pct = totalDocs > 0 ? Math.round((item.count / totalDocs) * 100) : 0;
                return (
                  <div key={item.status} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs font-medium">
                      <span className="capitalize text-slate-700">{item.status}</span>
                      <span className="text-slate-500">
                        {item.count} ({pct}%)
                      </span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${
                          statusColors[item.status] || 'bg-slate-500'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>

          <div className="mt-6 grid grid-cols-3 gap-3 border-t border-slate-100 pt-4 text-center">
            <div>
              <p className="text-lg font-bold text-emerald-600">{processedDocs}</p>
              <p className="text-xs text-slate-500">Completed</p>
            </div>
            <div>
              <p className="text-lg font-bold text-blue-600">{processingDocs}</p>
              <p className="text-xs text-slate-500">In Progress</p>
            </div>
            <div>
              <p className="text-lg font-bold text-rose-600">{failedDocs}</p>
              <p className="text-xs text-slate-500">Failed</p>
            </div>
          </div>
        </div>

        {/* File Type Distribution */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h3 className="text-base font-semibold text-slate-900">Document Format Breakdown</h3>
          <p className="mt-1 text-xs text-slate-500">Uploaded files grouped by format</p>

          <div className="mt-5 space-y-4">
            {fileTypeBreakdown.length === 0 ? (
              <p className="text-sm text-slate-400 py-6 text-center">No files uploaded yet.</p>
            ) : (
              fileTypeBreakdown.map((item) => {
                const widthPct = Math.round((item.count / maxTypeCount) * 100);
                return (
                  <div key={item.file_type} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs font-medium">
                      <span className="text-slate-700">{item.file_type}</span>
                      <span className="text-slate-500">{item.count} file(s)</span>
                    </div>
                    <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full bg-gradient-to-r ${
                          typeColors[item.file_type] || 'from-slate-500 to-slate-600'
                        }`}
                        style={{ width: `${widthPct}%` }}
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* Most Frequently Queried Documents */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex items-center gap-2">
          <BarChart3 className="h-5 w-5 text-purple-600" />
          <h3 className="text-base font-semibold text-slate-900">
            Most Frequently Queried Documents
          </h3>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          Ranked by how often each document is cited in AI answers
        </p>

        {topQueried.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-200 py-10 text-center">
            <AlertCircle className="mx-auto h-7 w-7 text-slate-300" />
            <p className="mt-2 text-sm text-slate-500">
              Ask questions in the AI Assistant to see document citation analytics.
            </p>
          </div>
        ) : (
          <div className="mt-5 space-y-4">
            {topQueried.map((doc, idx) => {
              const widthPct = Math.round((doc.query_count / maxQueryCount) * 100);
              return (
                <div key={doc.document_id} className="space-y-1.5">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-800 truncate pr-4">
                      {idx + 1}. {doc.document_name}
                    </span>
                    <span className="shrink-0 text-xs font-semibold text-purple-700">
                      {doc.query_count} citation{doc.query_count === 1 ? '' : 's'}
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-blue-600 to-purple-600"
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
