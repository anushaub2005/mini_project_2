import { useRef, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { api, formatBytes, formatDate } from '../api/client';
import StatusBadge from '../components/StatusBadge';

export default function DocumentsPage({ documents, onRefresh }) {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [alerts, setAlerts] = useState([]);
  const [deletingId, setDeletingId] = useState(null);

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []);
    if (files.length === 0) return;

    setUploading(true);
    setUploadProgress(5);
    setAlerts([]);

    try {
      const response = await api.uploadDocuments(files, (pct) => {
        setUploadProgress(Math.max(10, Math.min(90, pct)));
      });
      setUploadProgress(100);
      setAlerts(
        response.results.map((item) => ({
          type: item.status === 'success' ? 'success' : 'error',
          title: item.filename,
          message: item.message,
        }))
      );
      await onRefresh();
    } catch (err) {
      setAlerts([
        {
          type: 'error',
          title: 'Upload Failed',
          message: err.message || 'Could not upload documents.',
        },
      ]);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDelete = async (doc) => {
    setDeletingId(doc.id);
    try {
      await api.deleteDocument(doc.id);
      setAlerts([
        {
          type: 'success',
          title: doc.name,
          message: 'Document and its vector embeddings were deleted.',
        },
      ]);
      await onRefresh();
    } catch (err) {
      setAlerts([
        {
          type: 'error',
          title: doc.name,
          message: err.message || 'Failed to delete document.',
        },
      ]);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">Document Management</h2>
        <p className="mt-1 text-sm text-slate-500">
          Upload PDF, DOCX, or TXT files to extract text, generate embeddings, and index them
          in the vector store.
        </p>
      </div>

      {/* Drag and Drop Upload Card */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
          isDragging
            ? 'border-blue-500 bg-blue-50/70'
            : 'border-slate-300 bg-white hover:border-blue-400'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-50 to-purple-50 text-blue-600">
          {uploading ? (
            <Loader2 className="h-7 w-7 animate-spin" />
          ) : (
            <UploadCloud className="h-7 w-7" />
          )}
        </div>
        <h3 className="mt-4 text-base font-semibold text-slate-900">
          {uploading ? 'Processing & Indexing Documents...' : 'Drag and drop documents here'}
        </h3>
        <p className="mt-1 text-sm text-slate-500">
          Supports multiple PDF, DOCX, and TXT files (up to 25 MB each)
        </p>

        {uploading ? (
          <div className="mx-auto mt-5 max-w-md">
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-gradient-to-r from-blue-600 to-purple-600 transition-all duration-300"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <p className="mt-2 text-xs font-medium text-slate-500">
              Extracting text & generating embeddings ({uploadProgress}%)
            </p>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs hover:opacity-95 transition"
          >
            Select Files
          </button>
        )}
      </div>

      {/* Feedback Alerts */}
      {alerts.length > 0 && (
        <div className="space-y-2">
          {alerts.map((alert, idx) => (
            <div
              key={idx}
              className={`flex items-start gap-3 rounded-xl border p-3.5 text-sm ${
                alert.type === 'success'
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                  : 'border-rose-200 bg-rose-50 text-rose-800'
              }`}
            >
              {alert.type === 'success' ? (
                <CheckCircle2 className="mt-0.5 h-4.5 w-4.5 shrink-0 text-emerald-600" />
              ) : (
                <AlertCircle className="mt-0.5 h-4.5 w-4.5 shrink-0 text-rose-600" />
              )}
              <div>
                <span className="font-semibold">{alert.title}: </span>
                <span>{alert.message}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Documents Table */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
        <div className="border-b border-slate-100 px-5 py-4 flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-900">
            Uploaded Documents ({documents.length})
          </h3>
        </div>

        {documents.length === 0 ? (
          <div className="py-12 text-center">
            <FileText className="mx-auto h-9 w-9 text-slate-300" />
            <p className="mt-2 text-sm text-slate-500">
              No documents uploaded yet. Upload a PDF, DOCX, or TXT file above.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Document</th>
                  <th className="px-4 py-3.5">Type</th>
                  <th className="px-4 py-3.5">Size</th>
                  <th className="px-4 py-3.5">Pages / Chunks</th>
                  <th className="px-4 py-3.5">Uploaded</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/70 transition">
                    <td className="px-5 py-3.5 font-medium text-slate-900 max-w-xs truncate">
                      {doc.name}
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                        {doc.file_type.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-slate-600">{formatBytes(doc.file_size)}</td>
                    <td className="px-4 py-3.5 text-slate-600">
                      {doc.page_count} pg / {doc.chunk_count} chunks
                    </td>
                    <td className="px-4 py-3.5 text-slate-500 whitespace-nowrap">
                      {formatDate(doc.upload_date)}
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={doc.processing_status} />
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => handleDelete(doc)}
                        disabled={deletingId === doc.id}
                        className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50 disabled:opacity-50 transition"
                        title="Delete document"
                      >
                        {deletingId === doc.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
