import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDocStore } from '../store/docStore';
import { 
  FileText, 
  Trash2, 
  Eye, 
  AlertTriangle, 
  Layers, 
  Sparkles,
  Search,
  ArrowRight,
  TrendingDown,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';

export default function Dashboard() {
  const navigate = useNavigate();
  const { documents, fetchDocuments, deleteDocument, setActiveDocument, isLoading } = useDocStore();
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    if (confirm('Are you sure you want to delete this contract? This cannot be undone.')) {
      try {
        await deleteDocument(id);
      } catch (err) {
        alert('Failed to delete document: ' + err.message);
      }
    }
  };

  const handleView = (doc) => {
    setActiveDocument(doc);
    navigate(`/documents/${doc.id}`);
  };

  // Compute analytics
  const totalDocs = documents.length;
  const processedDocs = documents.filter(d => d.ocr_status === 'COMPLETED').length;
  const averageRisk = totalDocs > 0 
    ? (documents.reduce((acc, d) => acc + d.risk_score, 0) / totalDocs).toFixed(1)
    : '0.0';
  
  const highRiskDocs = documents.filter(d => d.risk_score >= 7.0).length;

  const filteredDocs = documents.filter(doc => 
    doc.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-8 select-none">
      {/* Welcome banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 dark:text-slate-50">
            Welcome to LexiMind Workspace
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400 font-medium">
            Monitor, analyze, and query your uploaded legal documents.
          </p>
        </div>
        <button
          onClick={() => navigate('/upload')}
          className="px-5 py-3 rounded-xl bg-gradient-to-r from-primary to-secondary text-white font-bold text-sm shadow-glow-primary hover:opacity-95 transition-all hover:scale-[1.01] flex items-center gap-2"
        >
          <UploadCloudIcon className="h-4.5 w-4.5" />
          Upload New Contract
        </button>
      </div>

      {/* Analytics Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        {/* Total Documents */}
        <div className="glass-card-light dark:glass-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark flex items-center gap-4">
          <div className="p-3 bg-primary/10 rounded-xl text-primary shrink-0">
            <FileText className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">Total Contracts</p>
            <h3 className="text-2xl font-black text-slate-900 dark:text-slate-50 mt-1">{totalDocs}</h3>
          </div>
        </div>

        {/* Processed Count */}
        <div className="glass-card-light dark:glass-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark flex items-center gap-4">
          <div className="p-3 bg-green-500/10 rounded-xl text-green-500 shrink-0">
            <CheckCircle2 className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">Fully Analyzed</p>
            <h3 className="text-2xl font-black text-slate-900 dark:text-slate-50 mt-1">{processedDocs}</h3>
          </div>
        </div>

        {/* Average Risk Score */}
        <div className="glass-card-light dark:glass-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark flex items-center gap-4">
          <div className="p-3 bg-amber-500/10 rounded-xl text-amber-500 shrink-0">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">Avg Risk Score</p>
            <h3 className="text-2xl font-black text-slate-900 dark:text-slate-50 mt-1">{averageRisk} <span className="text-xs text-slate-400">/ 10</span></h3>
          </div>
        </div>

        {/* Critical Red Flags */}
        <div className="glass-card-light dark:glass-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark flex items-center gap-4">
          <div className="p-3 bg-red-500/10 rounded-xl text-red-500 shrink-0">
            <AlertCircle className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">High Risk Alerts</p>
            <h3 className="text-2xl font-black text-slate-900 dark:text-slate-50 mt-1">{highRiskDocs}</h3>
          </div>
        </div>

      </div>

      {/* Main List Section */}
      <div className="glass-card-light dark:glass-card-dark rounded-2xl border border-border-light dark:border-border-dark p-6">
        
        {/* Search header bar */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-50">Uploaded Contracts</h2>
          
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search contracts by name..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full rounded-xl border border-border-light dark:border-border-dark bg-transparent pl-9 pr-4 py-2.5 text-sm text-slate-950 dark:text-slate-50 focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors"
            />
          </div>
        </div>

        {isLoading && documents.length === 0 ? (
          <div className="text-center py-12">
            <div className="h-8 w-8 animate-spin border-4 border-primary border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-slate-500 dark:text-slate-400 text-sm font-semibold">Loading documents...</p>
          </div>
        ) : filteredDocs.length === 0 ? (
          <div className="text-center py-16 border-2 border-dashed border-border-light dark:border-border-dark rounded-2xl">
            <FileText className="h-12 w-12 text-slate-300 dark:text-slate-600 mx-auto mb-4" />
            <p className="text-slate-700 dark:text-slate-300 font-bold text-lg">No contracts found</p>
            <p className="text-slate-400 dark:text-slate-500 text-sm mt-1 max-w-sm mx-auto">
              {searchTerm ? 'Try checking your search filters' : 'Upload your first contract (PDF/DOCX) to get started with LexiMind AI.'}
            </p>
            {!searchTerm && (
              <button
                onClick={() => navigate('/upload')}
                className="mt-6 px-4 py-2.5 bg-primary hover:bg-primary-dark text-white text-sm font-semibold rounded-xl transition-all"
              >
                Upload File
              </button>
            )}
          </div>
        ) : (
          <div className="divide-y divide-border-light dark:divide-border-dark">
            {filteredDocs.map((doc) => {
              const formattedDate = new Date(doc.created_at).toLocaleDateString(undefined, {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
              });
              
              const formatSize = (bytes) => {
                if (bytes < 1024) return bytes + ' B';
                if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
                return (bytes / 1048576).toFixed(1) + ' MB';
              };

              return (
                <div 
                  key={doc.id} 
                  onClick={() => handleView(doc)}
                  className="flex flex-col sm:flex-row items-start sm:items-center justify-between py-4 hover:bg-slate-50 dark:hover:bg-slate-900/40 px-3 -mx-3 rounded-xl transition-colors cursor-pointer"
                >
                  <div className="flex items-center gap-4 min-w-0">
                    <div className="h-10 w-10 bg-primary/10 border border-primary/20 text-primary rounded-xl flex items-center justify-center shrink-0">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-sm font-bold text-slate-800 dark:text-slate-100 truncate pr-4">
                        {doc.name}
                      </h3>
                      <p className="text-xs text-slate-400 dark:text-slate-500 font-medium mt-0.5 flex gap-2">
                        <span>{doc.file_type.toUpperCase()}</span>
                        <span>•</span>
                        <span>{formatSize(doc.size_bytes)}</span>
                        <span>•</span>
                        <span>{formattedDate}</span>
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 mt-3 sm:mt-0 w-full sm:w-auto justify-end">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-extrabold ${
                      doc.ocr_status === 'COMPLETED'
                        ? 'bg-green-100 text-green-700 dark:bg-green-950/30 dark:text-green-400'
                        : doc.ocr_status === 'FAILED'
                        ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                        : 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400 animate-pulse'
                    }`}>
                      {doc.ocr_status}
                    </span>

                    {doc.ocr_status === 'COMPLETED' && (
                      <span className={`text-xs font-bold px-2 py-0.5 rounded-md ${
                        doc.risk_score >= 7.0 
                          ? 'bg-red-100 text-red-600 dark:bg-red-950/20' 
                          : doc.risk_score >= 4.0 
                          ? 'bg-amber-100 text-amber-600 dark:bg-amber-950/20' 
                          : 'bg-green-100 text-green-600 dark:bg-green-950/20'
                      }`}>
                        Risk: {doc.risk_score}
                      </span>
                    )}

                    <div className="flex items-center gap-2">
                      <button
                        onClick={(e) => { e.stopPropagation(); handleView(doc); }}
                        className="p-2 rounded-xl text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors"
                        title="View Document Analysis"
                      >
                        <Eye className="h-4.5 w-4.5" />
                      </button>
                      <button
                        onClick={(e) => handleDelete(e, doc.id)}
                        className="p-2 rounded-xl text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20 transition-colors"
                        title="Delete Document"
                      >
                        <Trash2 className="h-4.5 w-4.5" />
                      </button>
                    </div>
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

// Simple internal icon wrapper to avoid missing reference errors
function UploadCloudIcon({ className }) {
  return (
    <svg 
      className={className} 
      xmlns="http://www.w3.org/2000/svg" 
      fill="none" 
      viewBox="0 0 24 24" 
      stroke="currentColor" 
      strokeWidth={2}
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
    </svg>
  );
}
