import { useCallback, useEffect, useState } from 'react';
import { Menu, Sparkles } from 'lucide-react';
import { api } from './api/client';
import Sidebar from './components/Sidebar';
import AnalyticsPage from './pages/AnalyticsPage';
import ChatPage from './pages/ChatPage';
import DashboardPage from './pages/DashboardPage';
import DocumentsPage from './pages/DocumentsPage';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  const refreshAll = useCallback(async () => {
    try {
      const [h, docs, stats] = await Promise.all([
        api.getHealth(),
        api.getDocuments(),
        api.getAnalytics(),
      ]);
      setHealth(h);
      setDocuments(docs);
      setAnalytics(stats);
    } catch {
      // Health/backend connection errors are reflected by status indicator
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        health={health}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      {/* Mobile Top Header */}
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-purple-600 text-white">
            <Sparkles className="h-4 w-4" />
          </div>
          <span className="font-bold text-slate-900">DocuMind AI</span>
        </div>
        <button
          onClick={() => setMobileOpen(true)}
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>
      </header>

      {/* Main Content */}
      <main className="lg:pl-64">
        <div className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">
          {activePage === 'dashboard' && (
            <DashboardPage analytics={analytics} onNavigate={setActivePage} />
          )}
          {activePage === 'documents' && (
            <DocumentsPage documents={documents} onRefresh={refreshAll} />
          )}
          {activePage === 'chat' && (
            <ChatPage
              health={health}
              documents={documents}
              onRefreshAnalytics={refreshAll}
            />
          )}
          {activePage === 'analytics' && <AnalyticsPage analytics={analytics} />}
        </div>
      </main>
    </div>
  );
}
