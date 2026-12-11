import {
  BarChart3,
  Bot,
  FileText,
  LayoutDashboard,
  MessageSquare,
  Sparkles,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'documents', label: 'Documents', icon: FileText },
  { id: 'chat', label: 'AI Assistant', icon: MessageSquare },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
];

export default function Sidebar({ activePage, onNavigate, health, mobileOpen, onCloseMobile }) {
  const content = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      {/* Brand */}
      <div className="flex items-center justify-between px-5 py-5 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-purple-600 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-slate-900">DocuMind AI</h1>
            <p className="text-xs text-slate-500">RAG Intelligence</p>
          </div>
        </div>
        {onCloseMobile && (
          <button
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onNavigate(item.id);
                if (onCloseMobile) onCloseMobile();
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                isActive
                  ? 'bg-gradient-to-r from-blue-50 to-purple-50 text-blue-700 shadow-xs ring-1 ring-blue-100'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Icon
                className={`h-4.5 w-4.5 ${isActive ? 'text-blue-600' : 'text-slate-400'}`}
              />
              {item.label}
            </button>
          );
        })}
      </nav>

      {/* System Status Footer */}
      <div className="border-t border-slate-100 p-4">
        <div className="rounded-xl bg-slate-50 p-3.5 border border-slate-200/70">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
            <Bot className="h-4 w-4 text-purple-600" />
            <span>System Status</span>
          </div>
          <div className="mt-2.5 space-y-1.5 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Backend API</span>
              <span className="inline-flex items-center gap-1.5 font-medium text-emerald-700">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                {health ? 'Online' : 'Connecting...'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Gemini LLM</span>
              {health?.llm_configured ? (
                <span className="inline-flex items-center gap-1.5 font-medium text-emerald-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                  Connected
                </span>
              ) : health?.llm_status === 'invalid_key' ? (
                <span className="inline-flex items-center gap-1.5 font-medium text-rose-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-rose-500" />
                  Invalid Key
                </span>
              ) : health?.llm_status === 'invalid_model' || health?.llm_status === 'unreachable' ? (
                <span className="inline-flex items-center gap-1.5 font-medium text-rose-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-rose-500" />
                  Unavailable
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 font-medium text-amber-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
                  Key Missing
                </span>
              )}
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Indexed Vectors</span>
              <span className="font-semibold text-slate-700">
                {health?.vector_count ?? 0}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-64">
        {content}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <div className="fixed inset-y-0 left-0 w-72 max-w-[85vw]">{content}</div>
        </div>
      )}
    </>
  );
}
