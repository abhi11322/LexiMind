import React, { useEffect, useState } from 'react';
import { useDocStore } from '../store/docStore';
import { 
  GitCompare, 
  FileText, 
  ChevronRight, 
  AlertTriangle,
  Loader2,
  CheckCircle,
  HelpCircle
} from 'lucide-react';

export default function ComparisonPage() {
  const { documents, comparisons, fetchDocuments, fetchComparisons, compareDocuments, activeComparison, isLoading } = useDocStore();
  
  const [docAId, setDocAId] = useState('');
  const [docBId, setDocBId] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    fetchDocuments();
    fetchComparisons();
  }, []);

  const handleCompare = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!docAId || !docBId) {
      setErrorMessage('Please select two different contracts to compare.');
      return;
    }

    if (docAId === docBId) {
      setErrorMessage('Please select two distinct contracts. You cannot compare a contract with itself.');
      return;
    }

    try {
      await compareDocuments(docAId, docBId);
    } catch (err) {
      setErrorMessage(err.message || 'Failed to generate contract comparison.');
    }
  };

  // Filter out chosen documents to make selection easy
  const availableDocsForA = documents;
  const availableDocsForB = documents.filter(d => d.id !== docAId);

  return (
    <div className="space-y-8 select-none">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 dark:text-slate-50">Side-by-Side Comparison</h1>
        <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400 font-medium">
          Select two analyzed contracts to identify discrepancies, jurisdiction variances, and payment term offsets.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Selection Configuration panel */}
        <div className="glass-card-light dark:glass-card-dark p-6 rounded-2xl border border-border-light dark:border-border-dark h-fit space-y-6">
          <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50 flex items-center gap-2">
            <GitCompare className="h-5 w-5 text-primary" />
            Comparison Config
          </h3>

          <form onSubmit={handleCompare} className="space-y-4">
            {errorMessage && (
              <div className="rounded-xl bg-red-50 dark:bg-red-950/20 p-4 border border-red-200/50 dark:border-red-900/30 flex items-start gap-3 text-red-700 dark:text-red-400">
                <AlertTriangle className="h-5 w-5 shrink-0" />
                <span className="text-xs font-bold">{errorMessage}</span>
              </div>
            )}

            <div>
              <label className="block text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1.5">
                Contract A (Baseline)
              </label>
              <select
                value={docAId}
                onChange={(e) => setDocAId(e.target.value)}
                className="block w-full rounded-xl border border-border-light dark:border-border-dark bg-transparent px-4 py-3 text-xs text-slate-950 dark:text-slate-50 focus:border-primary focus:outline-none transition-colors"
              >
                <option value="" className="text-slate-500 dark:bg-card-dark">-- Select Contract --</option>
                {availableDocsForA.map((d) => (
                  <option key={d.id} value={d.id} className="text-slate-900 dark:bg-card-dark">{d.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1.5">
                Contract B (Target)
              </label>
              <select
                value={docBId}
                onChange={(e) => setDocBId(e.target.value)}
                className="block w-full rounded-xl border border-border-light dark:border-border-dark bg-transparent px-4 py-3 text-xs text-slate-950 dark:text-slate-50 focus:border-primary focus:outline-none transition-colors"
                disabled={!docAId}
              >
                <option value="" className="text-slate-500 dark:bg-card-dark">-- Select Contract --</option>
                {availableDocsForB.map((d) => (
                  <option key={d.id} value={d.id} className="text-slate-900 dark:bg-card-dark">{d.name}</option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              disabled={isLoading || !docAId || !docBId}
              className="w-full flex items-center justify-center py-3.5 rounded-xl text-white font-bold bg-gradient-to-r from-primary to-secondary shadow-glow-primary hover:opacity-95 disabled:opacity-50 disabled:pointer-events-none transition-all text-xs"
            >
              {isLoading ? (
                <Loader2 className="h-4.5 w-4.5 animate-spin" />
              ) : (
                'Generate Clause Comparison'
              )}
            </button>
          </form>

          {/* Past Comparisons List */}
          <div className="border-t border-border-light dark:border-border-dark pt-6 mt-6">
            <h4 className="text-xs font-black text-slate-400 uppercase tracking-wider mb-4">Past Comparisons</h4>
            {comparisons.length === 0 ? (
              <p className="text-xs text-slate-400">No comparisons computed yet.</p>
            ) : (
              <div className="space-y-2">
                {comparisons.map((c) => (
                  <div 
                    key={c.id}
                    onClick={() => useDocStore.setState({ activeComparison: c })}
                    className={`p-3 rounded-xl border transition-colors cursor-pointer text-xs ${
                      activeComparison?.id === c.id 
                        ? 'border-primary bg-primary/5 text-primary font-bold' 
                        : 'border-border-light dark:border-border-dark hover:bg-slate-50 dark:hover:bg-slate-900/20 text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    <div className="truncate">{c.doc_a_name} vs</div>
                    <div className="truncate mt-0.5">{c.doc_b_name}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

        </div>

        {/* Comparison Dashboard Display */}
        <div className="lg:col-span-2 space-y-6">
          
          {!activeComparison ? (
            <div className="glass-card-light dark:glass-card-dark rounded-2xl border border-border-light dark:border-border-dark p-12 text-center flex flex-col items-center justify-center h-full min-h-[400px]">
              <GitCompare className="h-12 w-12 text-slate-300 dark:text-slate-600 mb-4" />
              <h3 className="text-lg font-bold text-slate-700 dark:text-slate-300">No Comparison Active</h3>
              <p className="text-xs text-slate-400 dark:text-slate-500 mt-1 max-w-sm">
                Select baseline and target contracts in the settings sidebar to visualize discrepancy models.
              </p>
            </div>
          ) : (
            <div className="glass-card-light dark:glass-card-dark rounded-2xl border border-border-light dark:border-border-dark p-6 space-y-6 animate-slide-up">
              
              {/* Comparison Header */}
              <div className="flex justify-between items-start border-b border-border-light dark:border-border-dark pb-4 gap-4">
                <div>
                  <span className="text-[10px] font-black uppercase text-primary tracking-widest">Comparison report</span>
                  <h2 className="text-xl font-extrabold text-slate-900 dark:text-slate-50 mt-1 flex items-center gap-2">
                    <span className="truncate max-w-[200px]">{activeComparison.doc_a_name}</span>
                    <span className="text-slate-400 text-sm">vs</span>
                    <span className="truncate max-w-[200px]">{activeComparison.doc_b_name}</span>
                  </h2>
                </div>
              </div>

              {/* Summary of comparisons */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold text-slate-950 dark:text-slate-50">Audit Summary</h3>
                <p className="text-xs text-slate-600 dark:text-slate-450 leading-relaxed font-semibold">
                  {activeComparison.comparison_results?.summary}
                </p>
              </div>

              {/* Side-by-side table/cards for Discrepancy highlights */}
              <div className="space-y-4">
                <h3 className="text-sm font-bold text-slate-950 dark:text-slate-50">Discrepancy Matrix</h3>
                
                {activeComparison.comparison_results?.discrepancies.map((disc, idx) => (
                  <div 
                    key={idx}
                    className="p-4 rounded-xl border border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/10 space-y-3"
                  >
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-black uppercase text-slate-400">Topic: {disc.topic}</span>
                      <span className={`text-[9px] font-black px-2 py-0.5 rounded-md ${
                        disc.difference_level === 'HIGH' 
                          ? 'bg-red-100 text-red-700 dark:bg-red-950/20' 
                          : 'bg-amber-100 text-amber-700 dark:bg-amber-950/20'
                      }`}>
                        {disc.difference_level} offset
                      </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs mt-2">
                      <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-border-light dark:border-border-dark/65">
                        <span className="font-extrabold text-slate-400 block mb-1">Contract A</span>
                        <span className="text-slate-700 dark:text-slate-200 font-semibold">{disc.doc_a_value}</span>
                      </div>
                      <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-border-light dark:border-border-dark/65">
                        <span className="font-extrabold text-slate-400 block mb-1">Contract B</span>
                        <span className="text-slate-700 dark:text-slate-200 font-semibold">{disc.doc_b_value}</span>
                      </div>
                    </div>

                    {disc.notes && (
                      <div className="bg-primary/5 p-3 rounded-lg border border-primary/10 text-xs mt-1 flex items-start gap-2">
                        <HelpCircle className="h-4.5 w-4.5 text-primary shrink-0 mt-0.5" />
                        <span className="text-slate-600 dark:text-slate-350 font-medium">{disc.notes}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>

            </div>
          )}

        </div>

      </div>
    </div>
  );
}
