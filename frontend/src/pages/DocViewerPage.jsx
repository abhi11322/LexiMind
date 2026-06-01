import React, { useEffect, useState, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useDocStore } from '../store/docStore';
import { docsService } from '../services/docs';
import { analysisService } from '../services/analysis';
import { 
  FileText, 
  ShieldAlert, 
  MessageSquare, 
  ListTodo, 
  ArrowLeft,
  ChevronRight,
  Send,
  Loader2,
  FileSearch,
  BookOpen,
  RefreshCw,
  AlertTriangle,
  FileCode2,
  Cpu,
  Layers,
  X,
  Hash,
  Activity,
  Sparkles,
  Trash2,
  Search
} from 'lucide-react';

export default function DocViewerPage() {
  const { docId } = useParams();
  const { 
    documents, 
    activeDocument, 
    activeAnalysis, 
    activeRiskReport, 
    setActiveDocument, 
    analyzeDocument, 
    fetchRiskReport 
  } = useDocStore();

  const [activeTab, setActiveTab] = useState('summary'); // 'summary', 'text', 'chunks', 'clauses', 'obligations', 'risks'
  const [chatMessages, setChatMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isChatLoading, setIsChatLoading] = useState(false);
  const [isPageLoading, setIsPageLoading] = useState(true);
  
  // OCR states
  const [ocrStatus, setOcrStatus] = useState('PENDING'); // PENDING, PROCESSING, COMPLETED, FAILED
  const [extractionError, setExtractionError] = useState(null);
  const [extractedPages, setExtractedPages] = useState([]);
  const [isExtracting, setIsExtracting] = useState(false);
  const [isTextLoading, setIsTextLoading] = useState(false);

  // Chunking states
  const [chunkingStatus, setChunkingStatus] = useState('PENDING'); // PENDING, PROCESSING, COMPLETED, FAILED
  const [chunks, setChunks] = useState([]);
  const [isChunking, setIsChunking] = useState(false);
  const [isChunksLoading, setIsChunksLoading] = useState(false);
  const [selectedChunk, setSelectedChunk] = useState(null);

  // Embedding states
  const [embeddingStatus, setEmbeddingStatus] = useState('PENDING'); // PENDING, PROCESSING, COMPLETED, FAILED
  const [embeddingModel, setEmbeddingModel] = useState('');
  const [embeddingDimension, setEmbeddingDimension] = useState(1024);
  const [embeddedChunksCount, setEmbeddedChunksCount] = useState(0);
  const [isEmbedding, setIsEmbedding] = useState(false);

  // Qdrant Indexing states
  const [vectorStatus, setVectorStatus] = useState('PENDING'); // PENDING, NOT_INDEXED, PROCESSING, COMPLETED
  const [indexedCount, setIndexedCount] = useState(0);
  const [isIndexing, setIsIndexing] = useState(false);
  const [isPurging, setIsPurging] = useState(false);
  const [qdrantEngine, setQdrantEngine] = useState('remote');
  const [qdrantCollection, setQdrantCollection] = useState('leximind_chunks');

  // Semantic Search states
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchDebugging, setSearchDebugging] = useState(null);
  const [isSearching, setIsSearching] = useState(false);


  const [expandedCitationId, setExpandedCitationId] = useState(null);
  const [expandedDebugMsgId, setExpandedDebugMsgId] = useState(null);

  const toggleCitation = (msgId, citeIndex) => {
    const key = `${msgId}-${citeIndex}`;
    setExpandedCitationId(expandedCitationId === key ? null : key);
  };

  const toggleDebugInfo = (msgId) => {
    setExpandedDebugMsgId(expandedDebugMsgId === msgId ? null : msgId);
  };

  const chatBottomRef = useRef(null);

  // Load document information on mount
  const fetchEmbeddingStatus = async () => {
    try {
      const statusRes = await fetch(`/api/documents/${docId}/embedding-status`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      if (statusRes.ok) {
        const res = await statusRes.json();
        setEmbeddingStatus(res.embedding_status || 'PENDING');
        setEmbeddingModel(res.embedding_model || '');
        setEmbeddingDimension(res.embedding_dimension || 1024);
        setEmbeddedChunksCount(res.embedded_chunks_count || 0);
      }
    } catch (err) {
      console.error('Failed to fetch document embedding status:', err);
    }
  };

  const triggerEmbedding = async () => {
    setIsEmbedding(true);
    setEmbeddingStatus('PROCESSING');
    try {
      const res = await fetch(`/api/documents/${docId}/embed`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      const data = await res.json();
      if (res.ok) {
        setEmbeddingStatus('COMPLETED');
        fetchChunks();
        fetchEmbeddingStatus();
      } else {
        setEmbeddingStatus('FAILED');
      }
    } catch (err) {
      setEmbeddingStatus('FAILED');
    } finally {
      setIsEmbedding(false);
    }
  };

  const fetchVectorStatus = async () => {
    try {
      const statusRes = await fetch(`/api/documents/${docId}/vector-status`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      if (statusRes.ok) {
        const res = await statusRes.json();
        setVectorStatus(res.status || 'PENDING');
        setIndexedCount(res.indexed_vectors || 0);
        setQdrantEngine(res.engine || 'remote');
        setQdrantCollection(res.collection || 'leximind_chunks');
      }
    } catch (err) {
      console.error('Failed to fetch Qdrant vector status:', err);
    }
  };

  const triggerIndexing = async () => {
    setIsIndexing(true);
    setVectorStatus('PROCESSING');
    try {
      const res = await fetch(`/api/documents/${docId}/index`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      const data = await res.json();
      if (res.ok) {
        setVectorStatus('COMPLETED');
        fetchVectorStatus();
        fetchChunks();
      } else {
        setVectorStatus('FAILED');
      }
    } catch (err) {
      setVectorStatus('FAILED');
    } finally {
      setIsIndexing(false);
    }
  };

  const triggerPurge = async () => {
    if (!confirm('Are you sure you want to purge all Qdrant vectors for this document?')) return;
    setIsPurging(true);
    try {
      const res = await fetch(`/api/documents/${docId}/vectors`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      if (res.ok) {
        setVectorStatus('NOT_INDEXED');
        setIndexedCount(0);
        fetchVectorStatus();
        fetchChunks();
      }
    } catch (err) {
      console.error('Failed to purge Qdrant vectors:', err);
    } finally {
      setIsPurging(false);
    }
  };

  const handleSemanticSearch = async (e, customQuery = null) => {
    if (e) e.preventDefault();
    const queryToSearch = customQuery || searchQuery;
    if (!queryToSearch.trim() || isSearching) return;

    setIsSearching(true);
    try {
      const res = await fetch('/api/search/semantic', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        },
        body: JSON.stringify({
          query: queryToSearch.trim(),
          document_id: docId,
          top_k: 3,
          threshold: 0.0
        })
      });
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.results || []);
        setSearchDebugging(data.debugging || null);
      }
    } catch (err) {
      console.error('Semantic search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  const loadDocWrapper = async () => {
    setIsPageLoading(true);
    try {
      let doc = documents.find(d => d.id === docId);
      let currentOcrStatus = 'PENDING';
      let currentSummary = '';
      
      if (!doc) {
        const docData = await docsService.getDocumentDetails(docId);
        setActiveDocument(docData);
        setOcrStatus(docData.ocr_status);
        setExtractionError(docData.extraction_error);
        setChunkingStatus(docData.chunking_status || 'PENDING');
        setEmbeddingStatus(docData.embedding_status || 'PENDING');
        currentOcrStatus = docData.ocr_status;
        currentSummary = docData.summary || '';
      } else {
        setActiveDocument(doc);
        setOcrStatus(doc.ocr_status);
        setExtractionError(doc.extraction_error);
        setChunkingStatus(doc.chunking_status || 'PENDING');
        setEmbeddingStatus(doc.embedding_status || 'PENDING');
        currentOcrStatus = doc.ocr_status;
        currentSummary = doc.summary || '';
      }

      // Fetch existing analysis details (clauses, obligations) if document is already processed
      if (currentOcrStatus === 'COMPLETED') {
        try {
          const analysisData = await analysisService.getAnalysisDetails(docId);
          useDocStore.setState({
            activeAnalysis: {
              summary: analysisData.summary || currentSummary,
              clauses: analysisData.clauses || [],
              obligations: analysisData.obligations || [],
            }
          });
        } catch (err) {
          console.error('Failed to load contract analysis details:', err);
        }
      }
      
      await fetchRiskReport(docId);
      await fetchEmbeddingStatus();
      await fetchVectorStatus();
      
      const chatHistory = await analysisService.getChatHistory(docId);
      setChatMessages(chatHistory);
    } catch (err) {
      console.error('Error loading contract details:', err);
    } finally {
      setIsPageLoading(false);
    }
  };

  useEffect(() => {
    loadDocWrapper();
  }, [docId]);

  // Load extracted text pages
  useEffect(() => {
    if (activeTab === 'text' && ocrStatus === 'COMPLETED' && extractedPages.length === 0) {
      fetchExtractedText();
    }
  }, [activeTab, ocrStatus]);

  // Load semantic chunks
  useEffect(() => {
    if (activeTab === 'chunks' && chunkingStatus === 'COMPLETED') {
      fetchChunks();
      fetchEmbeddingStatus();
      fetchVectorStatus();
    }
  }, [activeTab, chunkingStatus]);

  const fetchExtractedText = async () => {
    setIsTextLoading(true);
    try {
      const textData = await fetch(`/api/documents/${docId}/text`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      if (textData.ok) {
        const res = await textData.json();
        setExtractedPages(res.pages || []);
      }
    } catch (err) {
      console.error('Failed to fetch extracted text pages:', err);
    } finally {
      setIsTextLoading(false);
    }
  };

  const fetchChunks = async () => {
    setIsChunksLoading(true);
    try {
      const chunksRes = await fetch(`/api/documents/${docId}/chunks`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      if (chunksRes.ok) {
        const data = await chunksRes.json();
        setChunks(data || []);
      }
    } catch (err) {
      console.error('Failed to load semantic chunks:', err);
    } finally {
      setIsChunksLoading(false);
    }
  };

  const triggerExtraction = async () => {
    setIsExtracting(true);
    setOcrStatus('PROCESSING');
    setExtractionError(null);
    try {
      const res = await fetch(`/api/documents/${docId}/extract`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      const data = await res.json();
      if (res.ok) {
        setOcrStatus('COMPLETED');
        const textRes = await fetch(`/api/documents/${docId}/text`, {
          headers: { 'Authorization': `Bearer ${localStorage.getItem('leximind_token')}` }
        });
        if (textRes.ok) {
          const textData = await textRes.json();
          setExtractedPages(textData.pages || []);
        }
        await analyzeDocument(docId);
        await fetchRiskReport(docId);
      } else {
        setOcrStatus('FAILED');
        setExtractionError(data.error || 'Extraction failed');
      }
    } catch (err) {
      setOcrStatus('FAILED');
      setExtractionError(err.message || 'Extraction pipeline connection failed');
    } finally {
      setIsExtracting(false);
    }
  };

  const triggerChunking = async () => {
    setIsChunking(true);
    setChunkingStatus('PROCESSING');
    try {
      const res = await fetch(`/api/documents/${docId}/chunk`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('leximind_token')}`
        }
      });
      const data = await res.json();
      if (res.ok) {
        setChunkingStatus('COMPLETED');
        fetchChunks();
      } else {
        setChunkingStatus('FAILED');
      }
    } catch (err) {
      setChunkingStatus('FAILED');
    } finally {
      setIsChunking(false);
    }
  };

  // Scroll chat window to bottom on new messages
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!currentMessage.trim() || isChatLoading) return;

    const userText = currentMessage;
    setCurrentMessage('');
    setIsChatLoading(true);

    const tempUserMsg = {
      id: String(Date.now()),
      sender: 'user',
      message: userText,
      created_at: new Date().toISOString()
    };
    setChatMessages((prev) => [...prev, tempUserMsg]);

    try {
      const data = await analysisService.sendChatMessage(docId, userText);
      const assistantMsg = {
        id: String(Date.now() + 1),
        sender: 'assistant',
        message: data.answer,
        citations: data.citations,
        confidence: data.confidence,
        debugging: data.debugging,
        retrieved_chunks: data.retrieved_chunks,
        created_at: new Date().toISOString()
      };
      setChatMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      const tempErrorMsg = {
        id: String(Date.now() + 1),
        sender: 'assistant',
        message: 'Sorry, I failed to process your legal query. Check your backend status.',
        created_at: new Date().toISOString()
      };
      setChatMessages((prev) => [...prev, tempErrorMsg]);
    } finally {
      setIsChatLoading(false);
    }
  };
  if (isPageLoading || !activeDocument) {
    return (
      <div className="flex flex-col items-center justify-center h-[calc(100vh-140px)] min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-primary mb-2" />
        <p className="text-xs font-bold text-slate-400">Loading Contract Workspace...</p>
      </div>
    );
  }

  // Compute chunk stats
  const totalChunks = chunks.length;
  const avgTokens = totalChunks > 0 
    ? Math.round(chunks.reduce((acc, c) => acc + (c.token_count || 0), 0) / totalChunks) 
    : 0;
  const distinctSections = [...new Set(chunks.map(c => c.section_title))].filter(Boolean).length;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[calc(100vh-140px)] min-h-[500px] relative">
      
      {/* Workspace Area - Details, summary and clauses tabs */}
      <div className="lg:col-span-2 flex flex-col min-w-0 bg-white dark:bg-card-dark border border-border-light dark:border-border-dark rounded-2xl overflow-hidden shadow-sm">
        
        {/* Document Header bar */}
        <div className="px-6 py-4 border-b border-border-light dark:border-border-dark flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <Link 
              to="/dashboard" 
              className="p-1.5 rounded-xl border border-border-light dark:border-border-dark text-slate-500 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div className="min-w-0">
              <h2 className="text-md font-bold text-slate-800 dark:text-slate-100 truncate">
                {activeDocument.name}
              </h2>
              <span className="text-[10px] uppercase font-bold text-slate-400">
                Contract Viewer
              </span>
            </div>
          </div>

          {/* OCR Status Badge */}
          <div className="flex items-center gap-2">
            <span className={`px-2.5 py-1 rounded-full text-[10px] font-extrabold ${
              ocrStatus === 'COMPLETED'
                ? 'bg-green-100 text-green-700 dark:bg-green-950/30 dark:text-green-400'
                : ocrStatus === 'FAILED'
                ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                : 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400 animate-pulse'
            }`}>
              OCR: {ocrStatus}
            </span>
          </div>
        </div>

        {/* Tab navigation bar */}
        <div className="flex border-b border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/35 px-4 gap-2 overflow-x-auto shrink-0 scrollbar-none">
          {[
            { id: 'summary', name: 'Executive Summary', icon: BookOpen },
            { id: 'text', name: 'Extracted Text', icon: FileText },
            { id: 'chunks', name: 'Semantic Chunks', icon: Layers },
            { id: 'clauses', name: 'Extracted Clauses', icon: FileSearch },
            { id: 'obligations', name: 'Obligations', icon: ListTodo },
            { id: 'risks', name: 'Risk Report', icon: ShieldAlert },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-3 py-3 text-xs font-bold border-b-2 transition-all whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300'
              }`}
            >
              <tab.icon className="h-4 w-4" />
              {tab.name}
            </button>
          ))}
        </div>

        {/* Tab contents panel (scrollable) */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          
          {/* Summary Tab */}
          {activeTab === 'summary' && (
            <div className="space-y-4">
              <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50">Document Summary</h3>
              {ocrStatus !== 'COMPLETED' ? (
                <div className="p-6 text-center border border-dashed border-border-light dark:border-border-dark rounded-2xl bg-slate-50/20 dark:bg-slate-900/10">
                  <Cpu className="h-8 w-8 text-amber-500 mx-auto mb-3 animate-float" />
                  <p className="text-sm font-bold text-slate-800 dark:text-slate-350">Text Extraction Required</p>
                  <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
                    To generate summaries, risk reports, and clauses, please run the text extraction pipeline first.
                  </p>
                  <button
                    onClick={triggerExtraction}
                    disabled={isExtracting}
                    className="mt-4 px-4 py-2 bg-primary text-white text-xs font-bold rounded-xl shadow-md flex items-center gap-2 mx-auto disabled:opacity-50"
                  >
                    {isExtracting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
                    Start OCR Extraction
                  </button>
                </div>
              ) : (
                <p className="text-sm text-slate-600 dark:text-slate-350 leading-relaxed font-medium">
                  {activeAnalysis.summary || 'No summary generated yet.'}
                </p>
              )}
            </div>
          )}

          {/* Extracted Text Preview Tab */}
          {activeTab === 'text' && (
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50">Raw Extracted Text</h3>
                {ocrStatus === 'COMPLETED' && (
                  <button
                    onClick={fetchExtractedText}
                    className="p-2 text-xs font-bold text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 flex items-center gap-1.5 border border-border-light dark:border-border-dark rounded-xl"
                  >
                    <RefreshCw className="h-3 w-3" />
                    Reload
                  </button>
                )}
              </div>

              {ocrStatus === 'PENDING' && (
                <div className="p-12 text-center border border-dashed border-border-light dark:border-border-dark rounded-2xl">
                  <FileText className="h-10 w-10 text-slate-300 mx-auto mb-3" />
                  <p className="text-sm font-bold text-slate-800 dark:text-slate-200">Text Extraction Pending</p>
                  <p className="text-xs text-slate-450 mt-1">This document has not been processed. Extract content using hybrid OCR parser.</p>
                  <button
                    onClick={triggerExtraction}
                    className="mt-6 px-4 py-2.5 bg-primary text-white text-xs font-bold rounded-xl shadow-glow-primary hover:opacity-90 transition-all flex items-center gap-2 mx-auto"
                  >
                    <Cpu className="h-4 w-4" />
                    Extract Document Text
                  </button>
                </div>
              )}

              {ocrStatus === 'PROCESSING' && (
                <div className="space-y-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-500 bg-amber-500/10 px-3.5 py-2.5 rounded-xl border border-amber-500/20 w-fit">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Running Hybrid OCR Text Processing Pipeline...
                  </div>
                  <div className="space-y-2 animate-pulse">
                    <div className="h-4 bg-slate-100 dark:bg-slate-800 rounded-md w-full"></div>
                    <div className="h-4 bg-slate-100 dark:bg-slate-800 rounded-md w-11/12"></div>
                    <div className="h-4 bg-slate-100 dark:bg-slate-800 rounded-md w-4/5"></div>
                  </div>
                </div>
              )}

              {ocrStatus === 'FAILED' && (
                <div className="p-6 border border-red-200/50 bg-red-50/20 dark:border-red-950/25 dark:bg-red-950/10 rounded-2xl space-y-4">
                  <div className="flex gap-3 text-red-700 dark:text-red-400">
                    <AlertTriangle className="h-6 w-6 shrink-0" />
                    <div>
                      <h4 className="text-sm font-bold">Extraction Pipeline Error</h4>
                      <p className="text-xs text-red-500 mt-1 font-semibold">
                        {extractionError || 'An unknown error occurred during text extraction.'}
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={triggerExtraction}
                    className="px-4 py-2 bg-red-100 hover:bg-red-200 dark:bg-red-950 dark:hover:bg-red-900 text-red-750 dark:text-red-300 text-xs font-extrabold rounded-xl transition-all flex items-center gap-2"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry Extraction
                  </button>
                </div>
              )}

              {ocrStatus === 'COMPLETED' && (
                <div className="space-y-6">
                  {isTextLoading ? (
                    <div className="text-center py-8">
                      <Loader2 className="h-8 w-8 animate-spin text-primary mx-auto mb-2" />
                      <p className="text-xs text-slate-450 font-semibold">Loading page logs...</p>
                    </div>
                  ) : extractedPages.length === 0 ? (
                    <div className="p-8 text-center border border-dashed border-border-light dark:border-border-dark rounded-2xl bg-slate-50/20 dark:bg-slate-900/10 max-w-lg mx-auto">
                      <AlertTriangle className="h-8 w-8 text-amber-500 mx-auto mb-3 animate-bounce" />
                      <p className="text-sm font-bold text-slate-800 dark:text-slate-200">No Text Pages Found</p>
                      <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                        This document is marked as completed but has no extracted text blocks in the database. You can trigger the extraction pipeline manually below.
                      </p>
                      <button
                        onClick={triggerExtraction}
                        disabled={isExtracting}
                        className="mt-6 px-4 py-2.5 bg-primary text-white text-xs font-bold rounded-xl shadow-md flex items-center gap-2 mx-auto hover:opacity-95 transition-opacity disabled:opacity-50"
                      >
                        {isExtracting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
                        Trigger OCR Text Extraction
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-6">
                      {extractedPages.map((page) => (
                        <div 
                          key={page.id || page.page_number}
                          className="p-5 rounded-2xl border border-border-light dark:border-border-dark bg-slate-50/30 dark:bg-slate-900/5 relative overflow-hidden"
                        >
                          <span className="absolute top-4 right-4 text-[9px] font-black uppercase text-slate-400 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded">
                            Page {page.page_number}
                          </span>
                          <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 whitespace-pre-wrap leading-relaxed">
                            {page.content || "[Empty Page]"}
                          </pre>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Semantic Chunks Preview Tab */}
          {activeTab === 'chunks' && (
            <div className="space-y-6">
              <div className="flex justify-between items-center">
                <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50">Semantic Document Chunks</h3>
                {chunkingStatus === 'COMPLETED' && (
                  <button
                    onClick={fetchChunks}
                    className="p-2 text-xs font-bold text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 flex items-center gap-1.5 border border-border-light dark:border-border-dark rounded-xl"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Reload Chunks
                  </button>
                )}
              </div>

              {ocrStatus !== 'COMPLETED' ? (
                <div className="p-8 text-center border border-dashed border-border-light dark:border-border-dark rounded-2xl">
                  <Cpu className="h-10 w-10 text-slate-300 mx-auto mb-3" />
                  <p className="text-sm font-bold text-slate-800 dark:text-slate-200">Text Extraction Required First</p>
                  <p className="text-xs text-slate-450 mt-1">Please complete raw text extraction before initiating semantic splitting.</p>
                </div>
              ) : chunkingStatus === 'PENDING' ? (
                <div className="p-12 text-center border border-dashed border-border-light dark:border-border-dark rounded-2xl space-y-4">
                  <Layers className="h-10 w-10 text-slate-300 mx-auto mb-2" />
                  <h4 className="text-sm font-bold text-slate-800 dark:text-slate-200">Semantic Splitting Required</h4>
                  <p className="text-xs text-slate-450 max-w-sm mx-auto leading-relaxed">
                    Split preprocessed contract text semantically into overlap blocks of 700-1200 tokens, maintaining clause and section headings.
                  </p>
                  <button
                    onClick={triggerChunking}
                    className="mt-6 px-4 py-2.5 bg-primary text-white text-xs font-bold rounded-xl shadow-glow-primary hover:opacity-90 transition-all flex items-center gap-2 mx-auto"
                  >
                    <Activity className="h-4 w-4" />
                    Run Semantic Chunking
                  </button>
                </div>
              ) : chunkingStatus === 'PROCESSING' || isChunking ? (
                <div className="space-y-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-500 bg-amber-500/10 px-3.5 py-2.5 rounded-xl border border-amber-500/20 w-fit">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Cleaning layout spacing and executing semantic splitting...
                  </div>
                  <div className="space-y-2 animate-pulse">
                    <div className="h-5 bg-slate-100 dark:bg-slate-800 rounded-md w-full"></div>
                    <div className="h-5 bg-slate-100 dark:bg-slate-800 rounded-md w-11/12"></div>
                  </div>
                </div>
              ) : chunkingStatus === 'FAILED' ? (
                <div className="p-6 border border-red-200/50 bg-red-50/20 dark:border-red-950/25 dark:bg-red-950/10 rounded-2xl space-y-4">
                  <div className="flex gap-3 text-red-700 dark:text-red-400">
                    <AlertTriangle className="h-6 w-6 shrink-0" />
                    <div>
                      <h4 className="text-sm font-bold">Semantic Splitting Failed</h4>
                      <p className="text-xs text-red-500 mt-1 font-semibold">
                        Failed to cleanly split text. Review your document formatting or retry.
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={triggerChunking}
                    className="px-4 py-2 bg-red-100 text-red-750 dark:bg-red-950 text-xs font-extrabold rounded-xl transition-all"
                  >
                    Retry Chunking
                  </button>
                </div>
              ) : (
                /* Successful Chunking Results with Stats Dashboard */
                <div className="space-y-6">
                  
                  {/* Semantic Readiness / Embedding Status Dashboard */}
                  <div className="p-5 rounded-2xl border border-border-light dark:border-border-dark bg-slate-50/20 dark:bg-slate-900/10 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                      <div>
                        <h4 className="text-sm font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                          <Cpu className="h-4.5 w-4.5 text-primary" />
                          Semantic Vector Infrastructure
                        </h4>
                        <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5 font-medium">
                          Track and configure embedding vectors for legal contract search.
                        </p>
                      </div>
                      
                      {/* Semantic Readiness Badge */}
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider ${
                        embeddingStatus === 'COMPLETED'
                          ? 'bg-green-150 text-green-700 dark:bg-green-950/30 dark:text-green-400'
                          : embeddingStatus === 'PROCESSING'
                          ? 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400 animate-pulse'
                          : embeddingStatus === 'FAILED'
                          ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                          : 'bg-slate-100 text-slate-500 dark:bg-slate-800'
                      }`}>
                        Readiness: {embeddingStatus === 'COMPLETED' ? 'READY FOR RAG' : embeddingStatus}
                      </span>
                    </div>

                    {/* Embedding Dashboard Metrics */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-1">
                      <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                        <span className="text-[9px] uppercase font-bold text-slate-400">Embedded Chunks</span>
                        <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5">
                          {embeddedChunksCount} / {totalChunks}
                        </p>
                      </div>
                      <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                        <span className="text-[9px] uppercase font-bold text-slate-400">Completion %</span>
                        <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5">
                          {totalChunks > 0 ? Math.round((embeddedChunksCount / totalChunks) * 100) : 0}%
                        </p>
                      </div>
                      <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center col-span-2">
                        <span className="text-[9px] uppercase font-bold text-slate-400">Embedding Model Used</span>
                        <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5 truncate px-1">
                          {embeddingModel ? embeddingModel.replace('simulated-', '') : 'BAAI/bge-large-en'}
                        </p>
                      </div>
                    </div>

                    {/* Action buttons or progress state */}
                    {embeddingStatus === 'PENDING' && (
                      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 pt-2 border-t border-border-light dark:border-border-dark/60">
                        <p className="text-xs text-slate-500 font-medium max-w-md">
                          Generate 1024-dimensional semantic embeddings to enable advanced semantic search and chat.
                        </p>
                        <button
                          onClick={triggerEmbedding}
                          disabled={isEmbedding}
                          className="px-4 py-2.5 bg-primary text-white text-xs font-bold rounded-xl shadow-md flex items-center gap-1.5 hover:opacity-95 transition-opacity shrink-0"
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          Generate Embeddings
                        </button>
                      </div>
                    )}

                    {embeddingStatus === 'PROCESSING' && (
                      <div className="space-y-2 pt-2 border-t border-border-light dark:border-border-dark/60">
                        <div className="flex justify-between text-xs font-bold text-slate-400">
                          <span className="flex items-center gap-1.5 text-amber-500">
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            Encoding semantic vectors...
                          </span>
                          <span>Processing...</span>
                        </div>
                        <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-1.5 overflow-hidden">
                          <div className="bg-amber-500 h-1.5 rounded-full animate-pulse w-[65%]"></div>
                        </div>
                      </div>
                    )}

                    {embeddingStatus === 'COMPLETED' && (
                      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 pt-2 border-t border-border-light dark:border-border-dark/60 text-xs">
                        <div className="text-slate-500 dark:text-slate-400 font-medium">
                          All chunks successfully mapped to 1024-dimensional vectors. Ready for vector store indexing.
                        </div>
                        <button
                          onClick={triggerEmbedding}
                          disabled={isEmbedding}
                          className="p-1.5 text-[10px] font-bold text-slate-450 hover:text-slate-600 dark:hover:text-slate-300 flex items-center gap-1 border border-border-light dark:border-border-dark rounded-lg transition-colors"
                        >
                          <RefreshCw className="h-3 w-3" />
                          Re-embed
                        </button>
                      </div>
                    )}

                    {embeddingStatus === 'FAILED' && (
                      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 pt-2 border-t border-border-light dark:border-border-dark/60">
                        <p className="text-xs text-red-500 font-bold flex items-center gap-1">
                          <AlertTriangle className="h-4 w-4" />
                          Embedding pipeline encountered an error. Please try again.
                        </p>
                        <button
                          onClick={triggerEmbedding}
                          disabled={isEmbedding}
                          className="px-4 py-2 bg-red-100 hover:bg-red-200 dark:bg-red-950 text-red-750 dark:text-red-300 text-xs font-extrabold rounded-xl transition-all"
                        >
                          Retry Embedding
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Qdrant Integration & Vector Indexing Card */}
                  {embeddingStatus === 'COMPLETED' && (
                    <div className="p-5 rounded-2xl border border-border-light dark:border-border-dark bg-slate-50/20 dark:bg-slate-900/10 space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                          <h4 className="text-sm font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                            <Layers className="h-4.5 w-4.5 text-primary" />
                            Qdrant Vector Indexing
                          </h4>
                          <p className="text-xs text-slate-400 dark:text-slate-505 mt-0.5 font-medium">
                            Synchronize local document chunks with Qdrant collection vector indices.
                          </p>
                        </div>
                        
                        <div className="flex items-center gap-2">
                          {/* Collection Health Status */}
                          <span className="flex items-center gap-1 text-[9px] uppercase font-black text-green-500 bg-green-500/15 px-2 py-0.5 rounded-full border border-green-500/20">
                            <span className="h-1.5 w-1.5 rounded-full bg-green-500 animate-ping"></span>
                            Index Active
                          </span>
                          
                          {/* Qdrant Status Badge */}
                          <span className={`px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider ${
                            vectorStatus === 'COMPLETED'
                              ? 'bg-green-150 text-green-700 dark:bg-green-950/30 dark:text-green-400'
                              : vectorStatus === 'PROCESSING'
                              ? 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400 animate-pulse'
                              : vectorStatus === 'FAILED'
                              ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                              : 'bg-slate-100 text-slate-500 dark:bg-slate-800'
                          }`}>
                            Index: {vectorStatus === 'COMPLETED' ? 'INDEXED' : vectorStatus}
                          </span>
                        </div>
                      </div>

                      {/* Qdrant DB Metrics */}
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-1">
                        <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                          <span className="text-[9px] uppercase font-bold text-slate-400">Indexed Vectors</span>
                          <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5">
                            {indexedCount} / {totalChunks}
                          </p>
                        </div>
                        <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                          <span className="text-[9px] uppercase font-bold text-slate-400">Sync Percentage</span>
                          <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5">
                            {totalChunks > 0 ? Math.round((indexedCount / totalChunks) * 100) : 0}%
                          </p>
                        </div>
                        <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                          <span className="text-[9px] uppercase font-bold text-slate-400">Client Engine Mode</span>
                          <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5 capitalize">
                            {qdrantEngine === 'in-memory' ? 'Local Memory' : 'Remote Server'}
                          </p>
                        </div>
                        <div className="p-3 bg-white dark:bg-slate-900/30 border border-border-light dark:border-border-dark rounded-xl text-center">
                          <span className="text-[9px] uppercase font-bold text-slate-400">Qdrant Collection</span>
                          <p className="text-sm font-black text-slate-900 dark:text-slate-150 mt-0.5 truncate px-1 text-xs">
                            {qdrantCollection}
                          </p>
                        </div>
                      </div>

                      {/* Index actions & progress */}
                      {vectorStatus === 'PROCESSING' && (
                        <div className="space-y-2 pt-2 border-t border-border-light dark:border-border-dark/60">
                          <div className="flex justify-between text-xs font-bold text-slate-400">
                            <span className="flex items-center gap-1.5 text-amber-500">
                              <Loader2 className="h-3.5 w-3.5 animate-spin" />
                              Synchronizing vectors to Qdrant collection...
                            </span>
                            <span>Indexing...</span>
                          </div>
                          <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-1.5 overflow-hidden">
                            <div className="bg-amber-500 h-1.5 rounded-full animate-pulse w-[75%]"></div>
                          </div>
                        </div>
                      )}

                      {vectorStatus !== 'PROCESSING' && (
                        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 pt-2 border-t border-border-light dark:border-border-dark/60">
                          <p className="text-xs text-slate-500 font-medium max-w-md">
                            {vectorStatus === 'COMPLETED' 
                              ? "Document indexed in Qdrant collection. You can now execute semantic query lookups or purge vector data."
                              : "Embeddings generated successfully. Index chunks to Qdrant vector database to enable semantic queries."}
                          </p>
                          <div className="flex gap-2 shrink-0">
                            {vectorStatus === 'COMPLETED' && (
                              <button
                                onClick={triggerPurge}
                                disabled={isPurging}
                                className="px-3.5 py-2 bg-red-50 hover:bg-red-100 dark:bg-red-950/20 text-red-650 text-xs font-extrabold rounded-xl transition-all flex items-center gap-1 disabled:opacity-50"
                              >
                                {isPurging ? <Loader2 className="h-3 w-3 animate-spin" /> : <Trash2 className="h-3 w-3" />}
                                Purge Index
                              </button>
                            )}
                            <button
                              onClick={triggerIndexing}
                              disabled={isIndexing}
                              className="px-4 py-2 bg-primary text-white text-xs font-bold rounded-xl shadow-md flex items-center gap-1.5 hover:opacity-95 transition-opacity disabled:opacity-50"
                            >
                              {isIndexing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                              {vectorStatus === 'COMPLETED' ? 'Re-index Collection' : 'Index to Vector Store'}
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Semantic Search Test Panel */}
                  {vectorStatus === 'COMPLETED' && (
                    <div className="p-5 rounded-2xl border border-border-light dark:border-border-dark bg-slate-905/5 dark:bg-slate-950/20 space-y-4">
                      <div>
                        <h4 className="text-sm font-bold text-slate-900 dark:text-slate-50 flex items-center gap-2">
                          <Search className="h-4.5 w-4.5 text-primary" />
                          Semantic Similarity Search Test Sandbox
                        </h4>
                        <p className="text-xs text-slate-400 dark:text-slate-505 mt-0.5 font-medium">
                          Execute queries to verify semantic retrieval distance scores and metadata filters.
                        </p>
                      </div>

                      {/* Test query suggestion buttons */}
                      <div className="flex flex-wrap gap-1.5">
                        <span className="text-[10px] uppercase font-extrabold text-slate-400 self-center mr-1">Suggestions:</span>
                        {[
                          "termination clause",
                          "payment obligations",
                          "confidentiality agreement",
                          "liability limitation"
                        ].map((sQuery) => (
                          <button
                            key={sQuery}
                            onClick={(e) => { setSearchQuery(sQuery); handleSemanticSearch(e, sQuery); }}
                            className="px-2.5 py-1 text-[10px] font-bold text-slate-500 hover:text-primary bg-slate-100 dark:bg-slate-800/80 hover:bg-slate-200 rounded-lg transition-colors border border-border-light dark:border-border-dark/60"
                          >
                            {sQuery}
                          </button>
                        ))}
                      </div>

                      {/* Search form query input */}
                      <form onSubmit={(e) => handleSemanticSearch(e)} className="flex gap-2">
                        <input
                          type="text"
                          placeholder="Type query to fetch similarity matches..."
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          className="flex-1 rounded-xl border border-border-light dark:border-border-dark bg-transparent px-4 py-2.5 text-xs text-slate-950 dark:text-slate-50 placeholder-slate-455 focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors"
                        />
                        <button
                          type="submit"
                          disabled={isSearching || !searchQuery.trim()}
                          className="px-4 py-2.5 bg-primary text-white text-xs font-bold rounded-xl shadow-glow-primary hover:opacity-95 transition-opacity disabled:opacity-50 flex items-center gap-1.5"
                        >
                          {isSearching ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Search className="h-3.5 w-3.5" />}
                          Query Index
                        </button>
                      </form>

                      {/* Semantic query results list */}
                      {searchResults.length > 0 && (
                        <div className="space-y-4 pt-2 border-t border-border-light dark:border-border-dark/60">
                          <div className="flex justify-between items-center text-[10px] font-extrabold uppercase text-slate-400 tracking-wider">
                            <span>Retrieved Matches</span>
                            {searchDebugging && (
                              <span className="text-[9px] font-medium lowercase font-mono">
                                latency: {searchDebugging.retrieval_latency_ms ? searchDebugging.retrieval_latency_ms.toFixed(1) : 0}ms • engine: {searchDebugging.search_engine}
                              </span>
                            )}
                          </div>
                          
                          <div className="space-y-3">
                            {searchResults.map((hit, hIdx) => (
                              <div 
                                key={hIdx}
                                className="p-4 bg-white dark:bg-slate-900/50 border border-border-light dark:border-border-dark rounded-xl space-y-2 relative overflow-hidden"
                              >
                                <div className="flex justify-between items-center">
                                  <div className="flex items-center gap-2">
                                    <span className="text-[9px] font-black uppercase text-primary bg-primary/10 px-2 py-0.5 rounded">
                                      Match #{hIdx + 1}
                                    </span>
                                    {hit.metadata?.section_title && (
                                      <span className="text-[9px] font-black text-purple-600 bg-purple-100 dark:bg-purple-950/20 px-2 py-0.5 rounded truncate max-w-[200px]">
                                        {hit.metadata.section_title}
                                      </span>
                                    )}
                                    <span className="text-[9px] font-black text-slate-455 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded">
                                      Page {hit.metadata?.page_number || 1}
                                    </span>
                                  </div>
                                  
                                  {/* Cosine similarity score badge */}
                                  <span className="text-[10px] font-black text-green-750 bg-green-100 dark:bg-green-950/30 dark:text-green-400 px-2 py-0.5 rounded-md border border-green-500/20">
                                    Score: {hit.score ? hit.score.toFixed(4) : 0}
                                  </span>
                                </div>
                                <p className="text-xs text-slate-600 dark:text-slate-350 leading-relaxed font-medium">
                                  {hit.content}
                                </p>
                                {hit.debugging && (
                                  <div className="text-[8px] font-mono text-slate-400 border-t border-border-light dark:border-border-dark/40 pt-1 flex justify-between">
                                    <span>Raw Qdrant Score: {hit.debugging.raw_score?.toFixed(5)}</span>
                                    <span>Point UUID: {hit.debugging.point_id}</span>
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                      
                      {isSearching && searchResults.length === 0 && (
                        <div className="text-center py-6">
                          <Loader2 className="h-6 w-6 animate-spin text-primary mx-auto mb-1" />
                          <p className="text-[10px] text-slate-400 font-bold uppercase">Retrieving nearest neighbors...</p>
                        </div>
                      )}
                    </div>
                  )}


                  <div className="grid grid-cols-3 gap-4">
                    <div className="p-4 rounded-xl border border-border-light dark:border-border-dark text-center">
                      <span className="text-[10px] uppercase font-bold text-slate-400">Chunks Created</span>
                      <p className="text-lg font-black text-slate-900 dark:text-slate-50 mt-1">{totalChunks}</p>
                    </div>
                    <div className="p-4 rounded-xl border border-border-light dark:border-border-dark text-center">
                      <span className="text-[10px] uppercase font-bold text-slate-400">Avg Token Size</span>
                      <p className="text-lg font-black text-slate-900 dark:text-slate-50 mt-1">{avgTokens}</p>
                    </div>
                    <div className="p-4 rounded-xl border border-border-light dark:border-border-dark text-center">
                      <span className="text-[10px] uppercase font-bold text-slate-400">Sections Bound</span>
                      <p className="text-lg font-black text-slate-900 dark:text-slate-50 mt-1">{distinctSections}</p>
                    </div>
                  </div>

                  {isChunksLoading ? (
                    <div className="text-center py-8">
                      <Loader2 className="h-8 w-8 animate-spin text-primary mx-auto mb-2" />
                      <p className="text-xs text-slate-450 font-semibold">Loading semantic chunks...</p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {chunks.map((chunk) => (
                        <div 
                          key={chunk.id}
                          className="p-5 rounded-2xl border border-border-light dark:border-border-dark bg-slate-50/20 dark:bg-slate-900/5 hover:border-slate-350 dark:hover:border-slate-700 transition-colors flex justify-between gap-4"
                        >
                          <div className="space-y-2 min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="text-[9px] font-black uppercase text-primary bg-primary/10 px-2 py-0.5 rounded">
                                Chunk #{chunk.chunk_index + 1}
                              </span>
                              {chunk.token_count && (
                                <span className="text-[9px] font-black text-slate-455 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded">
                                  {chunk.token_count} Tokens
                                </span>
                              )}
                              {chunk.section_title && (
                                <span className="text-[9px] font-black text-purple-600 bg-purple-100 dark:bg-purple-950/20 px-2 py-0.5 rounded truncate max-w-[200px]">
                                  {chunk.section_title}
                                </span>
                              )}
                              {chunk.embedding_status && (
                                <span className={`text-[9px] font-black px-2 py-0.5 rounded ${
                                  chunk.embedding_status === 'COMPLETED'
                                    ? 'bg-green-100 text-green-700 dark:bg-green-950/30 dark:text-green-400'
                                    : chunk.embedding_status === 'FAILED'
                                    ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                                    : 'bg-slate-100 text-slate-500 dark:bg-slate-850'
                                }`}>
                                  Vector: {chunk.embedding_status}
                                </span>
                              )}
                            </div>
                            <p className="text-xs text-slate-500 dark:text-slate-400 font-medium truncate">
                              {chunk.content}
                            </p>
                          </div>

                          <button
                            onClick={() => setSelectedChunk(chunk)}
                            className="h-fit py-1.5 px-3 rounded-lg border border-border-light dark:border-border-dark hover:bg-slate-100 dark:hover:bg-slate-800 text-[10px] font-black shrink-0 transition-colors"
                          >
                            Inspect
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Clauses Tab */}
          {activeTab === 'clauses' && (
            <div className="space-y-6">
              <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50">Critical Extracted Clauses</h3>
              {ocrStatus !== 'COMPLETED' ? (
                <p className="text-sm text-slate-400">Extract document text to analyze clauses.</p>
              ) : activeAnalysis.clauses.length === 0 ? (
                <p className="text-sm text-slate-400">No clauses extracted.</p>
              ) : (
                <div className="space-y-4">
                  {activeAnalysis.clauses.map((clause, idx) => (
                    <div 
                      key={idx} 
                      className="p-4 rounded-xl border border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/10 space-y-2"
                    >
                      <span className="text-xs uppercase font-extrabold tracking-wider text-primary px-2.5 py-0.5 bg-primary/10 rounded-md">
                        {clause.clause_type}
                      </span>
                      <p className="text-sm text-slate-600 dark:text-slate-350 leading-relaxed italic pt-1">
                        "{clause.clause_text}"
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Obligations Tab */}
          {activeTab === 'obligations' && (
            <div className="space-y-6">
              <h3 className="text-lg font-bold text-slate-950 dark:text-slate-50">Active Obligations & Responsibilities</h3>
              {ocrStatus !== 'COMPLETED' ? (
                <p className="text-sm text-slate-400">Extract document text to analyze obligations.</p>
              ) : activeAnalysis.obligations.length === 0 ? (
                <p className="text-sm text-slate-400">No obligations extracted.</p>
              ) : (
                <div className="grid grid-cols-1 gap-4">
                  {activeAnalysis.obligations.map((ob, idx) => (
                    <div 
                      key={idx}
                      className="p-4 rounded-xl border border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/10 flex flex-col justify-between"
                    >
                      <div className="flex justify-between items-start gap-4">
                        <div>
                          <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wide">
                            Responsible Party: <span className="text-slate-700 dark:text-slate-200 font-extrabold">{ob.party}</span>
                          </p>
                          <p className="text-sm text-slate-700 dark:text-slate-300 font-semibold mt-1">
                            {ob.obligation_text}
                          </p>
                        </div>
                        <span className={`text-[10px] font-black px-2 py-0.5 rounded-md ${
                          ob.severity_level === 'HIGH' 
                            ? 'bg-red-100 text-red-700 dark:bg-red-950/20' 
                            : 'bg-slate-100 text-slate-600 dark:bg-slate-800'
                        }`}>
                          {ob.severity_level}
                        </span>
                      </div>
                      
                      {ob.deadline && (
                        <div className="mt-3 border-t border-border-light dark:border-border-dark/60 pt-2 flex items-center justify-between text-xs font-medium text-slate-400">
                          <span>Deadline</span>
                          <span className="text-slate-600 dark:text-slate-300 font-bold">{ob.deadline}</span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Risks Tab */}
          {activeTab === 'risks' && (
            <div className="space-y-6">
              {ocrStatus !== 'COMPLETED' ? (
                <p className="text-sm text-slate-400">Extract document text to run risk scoring audits.</p>
              ) : (
                <>
                  <div className="flex justify-between items-center bg-red-50/30 dark:bg-red-950/10 p-5 rounded-2xl border border-red-200/50 dark:border-red-950/20">
                    <div>
                      <h4 className="text-sm font-bold text-slate-400">Aggregated Risk Score</h4>
                      <div className="text-3xl font-black text-slate-900 dark:text-slate-50 mt-1">
                        {activeRiskReport?.risk_score || '0.0'} <span className="text-sm text-slate-400 font-bold">/ 10.0</span>
                      </div>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-xs font-extrabold uppercase ${
                      activeRiskReport?.severity_level === 'HIGH' || activeRiskReport?.severity_level === 'CRITICAL'
                        ? 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                        : 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400'
                    }`}>
                      {activeRiskReport?.severity_level || 'LOW'} Severity
                    </span>
                  </div>

                  <div className="space-y-4">
                    <h4 className="text-md font-bold text-slate-900 dark:text-slate-100">Identified Risk Details</h4>
                    {(!activeRiskReport?.risk_details || activeRiskReport.risk_details.length === 0) ? (
                      <p className="text-sm text-slate-400">No risks identified.</p>
                    ) : (
                      <div className="space-y-4">
                        {activeRiskReport.risk_details.map((risk, idx) => (
                          <div 
                            key={idx}
                            className="p-4 rounded-xl border border-border-light dark:border-border-dark flex gap-4"
                          >
                            <div className="p-2 h-fit bg-red-500/10 text-red-500 rounded-lg shrink-0 mt-0.5">
                              <ShieldAlert className="h-5 w-5" />
                            </div>
                            <div className="space-y-2">
                              <div className="flex items-center gap-3">
                                <span className="text-xs uppercase font-extrabold text-slate-400">Clause: {risk.clause_type}</span>
                                <span className="text-[10px] font-black text-red-500 px-2 py-0.5 bg-red-100/60 dark:bg-red-950/30 rounded-md">
                                  {risk.severity} RISK
                                </span>
                              </div>
                              <p className="text-sm text-slate-700 dark:text-slate-300 font-semibold">
                                {risk.explanation}
                              </p>
                              {risk.mitigation && (
                                <div className="bg-slate-50 dark:bg-slate-900/30 p-3 rounded-lg border border-border-light dark:border-border-dark/60 text-xs mt-1">
                                  <span className="font-bold text-slate-500 block mb-1">Recommended Mitigation:</span>
                                  <span className="text-slate-600 dark:text-slate-400 font-medium">{risk.mitigation}</span>
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          )}

        </div>

      </div>

      {/* RAG Chat Sidebar Panel */}
      <div className="flex flex-col bg-white dark:bg-card-dark border border-border-light dark:border-border-dark rounded-2xl overflow-hidden shadow-sm">
        
        {/* Chat panel header */}
        <div className="px-6 py-4 border-b border-border-light dark:border-border-dark flex items-center gap-2 shrink-0">
          <MessageSquare className="h-5 w-5 text-primary" />
          <h3 className="text-sm font-bold text-slate-800 dark:text-slate-100">
            Ask Contract AI
          </h3>
          <span className="h-2 w-2 rounded-full bg-green-500 ml-auto"></span>
        </div>

        {/* Message scroll wrapper */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {ocrStatus !== 'COMPLETED' ? (
            <div className="text-center py-16 px-4 space-y-3">
              <Cpu className="h-8 w-8 text-slate-300 mx-auto" />
              <p className="text-slate-700 dark:text-slate-305 text-sm font-bold">Chat Unavailable</p>
              <p className="text-xs text-slate-450 max-w-xs mx-auto leading-relaxed">
                You must extract document text before using the contextual RAG Q&A chat.
              </p>
            </div>
          ) : chatMessages.length === 0 ? (
            <div className="text-center py-12 space-y-2">
              <MessageSquare className="h-8 w-8 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
              <p className="text-slate-700 dark:text-slate-350 text-sm font-bold">Ask LexiMind AI</p>
              <p className="text-slate-400 dark:text-slate-500 text-xs max-w-xs mx-auto leading-relaxed">
                Ask questions like: "What is the liability cap?" or "Are there auto-renewal clauses in this document?"
              </p>
            </div>
          ) : (
            chatMessages.map((msg) => {
              const isUser = msg.sender === 'user';
              
              // Calculate confidence classification if not present
              let confidenceLevel = msg.confidence;
              if (!isUser && !confidenceLevel) {
                const maxScore = msg.citations && msg.citations.length > 0
                  ? Math.max(...msg.citations.map(c => c.score || 0.0))
                  : 0.0;
                confidenceLevel = maxScore >= 0.70 ? "High" : maxScore >= 0.45 ? "Medium" : "Low";
              }

              return (
                <div 
                  key={msg.id}
                  className={`flex flex-col max-w-[90%] ${isUser ? 'ml-auto items-end' : 'mr-auto items-start'}`}
                >
                  <div className={`p-3.5 rounded-2xl text-xs leading-relaxed font-semibold ${
                    isUser 
                      ? 'bg-primary text-white rounded-br-none shadow-sm' 
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 rounded-bl-none'
                  }`}>
                    {msg.message}
                  </div>
                  
                  {/* Confidence Badge & Debug Trigger */}
                  {!isUser && (
                    <div className="flex items-center gap-1.5 mt-1 text-[9px] font-bold text-slate-400">
                      <span className={`px-1.5 py-0.5 rounded-md font-black uppercase ${
                        confidenceLevel === 'High' 
                          ? 'bg-green-100 text-green-700 dark:bg-green-950/30 dark:text-green-400' 
                          : confidenceLevel === 'Medium'
                          ? 'bg-amber-100 text-amber-700 dark:bg-amber-950/30 dark:text-amber-400'
                          : 'bg-red-100 text-red-700 dark:bg-red-950/30 dark:text-red-400'
                      }`}>
                        {confidenceLevel} Confidence
                      </span>
                      {msg.debugging && (
                        <button 
                          type="button"
                          onClick={() => toggleDebugInfo(msg.id)}
                          className="text-primary hover:underline font-black flex items-center gap-0.5"
                        >
                          • View RAG Specs
                        </button>
                      )}
                    </div>
                  )}

                  {/* Collapsible Debug Panel */}
                  {!isUser && expandedDebugMsgId === msg.id && msg.debugging && (
                    <div className="mt-2 p-3 rounded-xl border border-dashed border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/30 text-[9px] font-mono text-slate-500 dark:text-slate-400 space-y-1 w-full select-text leading-relaxed">
                      <div className="font-black uppercase text-[8px] text-slate-400 tracking-wider mb-1.5 border-b border-border-light dark:border-border-dark pb-1">
                        RAG Diagnostics
                      </div>
                      <div className="flex justify-between"><span>Model:</span> <span className="font-bold">{msg.debugging.model_used}</span></div>
                      <div className="flex justify-between"><span>Vector Collection:</span> <span className="font-bold">{msg.debugging.collection}</span></div>
                      <div className="flex justify-between"><span>Retrieval Latency:</span> <span className="font-bold">{msg.debugging.retrieval_latency_ms?.toFixed(1)} ms</span></div>
                      <div className="flex justify-between"><span>LLM Latency:</span> <span className="font-bold">{msg.debugging.llm_latency_ms} ms</span></div>
                      <div className="flex justify-between"><span>Total Latency:</span> <span className="font-bold">{msg.debugging.total_latency_ms} ms</span></div>
                      <div className="flex justify-between"><span>Prompt Tokens:</span> <span className="font-bold">{msg.debugging.prompt_tokens}</span></div>
                      <div className="flex justify-between"><span>Completion Tokens:</span> <span className="font-bold">{msg.debugging.completion_tokens}</span></div>
                      <div className="flex justify-between"><span>Max Semantic Score:</span> <span className="font-bold">{msg.debugging.max_score?.toFixed(4)}</span></div>
                    </div>
                  )}

                  {/* Grounded Citation Cards */}
                  {!isUser && msg.citations && msg.citations.length > 0 && (
                    <div className="mt-2 w-full space-y-1.5">
                      <span className="text-[9px] font-black uppercase tracking-wider text-slate-400 block">
                        Sources Cited:
                      </span>
                      <div className="grid grid-cols-1 gap-1.5 w-full">
                        {msg.citations.map((cite, cIdx) => {
                          const isExpanded = expandedCitationId === `${msg.id}-${cIdx}`;
                          return (
                            <div 
                              key={cIdx} 
                              className="rounded-xl border border-border-light dark:border-border-dark bg-slate-50/30 dark:bg-slate-900/10 hover:border-slate-350 dark:hover:border-slate-700 transition-colors overflow-hidden"
                            >
                              <button
                                type="button"
                                onClick={() => toggleCitation(msg.id, cIdx)}
                                className="w-full flex items-center justify-between p-2 text-[10px] font-bold text-slate-650 dark:text-slate-300 hover:bg-slate-50/50 dark:hover:bg-slate-900/35 transition-colors"
                              >
                                <span className="truncate max-w-[150px]">Section: {cite.section_title || 'General'}</span>
                                <span className="text-slate-400 font-extrabold">Page {cite.page_number}</span>
                              </button>
                              
                              {isExpanded && (
                                <div className="p-2.5 bg-white dark:bg-slate-900/20 border-t border-border-light dark:border-border-dark/65 text-[10px] text-slate-500 dark:text-slate-400 space-y-1.5 select-text">
                                  <p className="italic leading-relaxed">"{cite.content_preview}"</p>
                                  {cite.score && (
                                    <div className="text-[9px] text-primary font-black uppercase pt-1 border-t border-border-light dark:border-border-dark/40">
                                      Semantic Relevance: {(cite.score * 100).toFixed(1)}%
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
          {isChatLoading && (
            <div className="flex gap-2 max-w-[85%] items-center text-slate-400 text-xs font-bold pl-2">
              <Loader2 className="h-4 w-4 animate-spin text-slate-400" />
              Thinking...
            </div>
          )}
          <div ref={chatBottomRef} />
        </div>

        {/* Chat input form */}
        <form onSubmit={handleSendMessage} className="p-4 border-t border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/35 shrink-0 flex gap-2">
          <input
            type="text"
            placeholder={ocrStatus === 'COMPLETED' ? "Type your question..." : "Extract text to chat..."}
            value={currentMessage}
            onChange={(e) => setCurrentMessage(e.target.value)}
            disabled={isChatLoading || ocrStatus !== 'COMPLETED'}
            className="flex-1 rounded-xl border border-border-light dark:border-border-dark bg-transparent px-4 py-2.5 text-xs text-slate-950 dark:text-slate-50 placeholder-slate-455 focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={isChatLoading || !currentMessage.trim() || ocrStatus !== 'COMPLETED'}
            className="p-2.5 rounded-xl bg-primary text-white hover:opacity-90 transition-opacity disabled:opacity-50 flex items-center justify-center"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>

      </div>

      {/* Chunk Inspection Overlay Modal */}
      {selectedChunk && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in">
          <div className="glass-card-light dark:glass-card-dark rounded-2xl border border-border-light dark:border-border-dark max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden animate-slide-up">
            
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-border-light dark:border-border-dark flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2">
                <Hash className="h-5 w-5 text-primary" />
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-50">
                  Chunk #{selectedChunk.chunk_index + 1} Inspector
                </h3>
              </div>
              <button 
                onClick={() => setSelectedChunk(null)}
                className="p-1.5 rounded-lg border border-border-light dark:border-border-dark text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Modal Meta panel */}
            <div className="bg-slate-50/50 dark:bg-slate-900/30 px-6 py-3 border-b border-border-light dark:border-border-dark flex flex-wrap items-center gap-x-6 gap-y-2 text-[10px] font-black text-slate-400 uppercase tracking-wider shrink-0 overflow-x-auto">
              <span>Section: <strong className="text-slate-600 dark:text-slate-200">{selectedChunk.section_title || 'General'}</strong></span>
              <span>Tokens: <strong className="text-slate-600 dark:text-slate-200">{selectedChunk.token_count || 0}</strong></span>
              <span>Page: <strong className="text-slate-600 dark:text-slate-200">{selectedChunk.page_number || 1}</strong></span>
              {selectedChunk.embedding_status && (
                <span>Vector: <strong className={`font-black ${selectedChunk.embedding_status === 'COMPLETED' ? 'text-green-600 dark:text-green-400' : 'text-slate-600 dark:text-slate-200'}`}>{selectedChunk.embedding_status}</strong></span>
              )}
              {selectedChunk.vector_id && (
                <span>Vector ID: <strong className="text-slate-600 dark:text-slate-200 lowercase font-mono">{selectedChunk.vector_id}</strong></span>
              )}
              {selectedChunk.embedding_model && (
                <span>Model: <strong className="text-slate-600 dark:text-slate-200">{selectedChunk.embedding_model.replace('simulated-', '')}</strong></span>
              )}
              {selectedChunk.embedding_dimension && (
                <span>Dim: <strong className="text-slate-600 dark:text-slate-200">{selectedChunk.embedding_dimension}</strong></span>
              )}
            </div>

            {/* Modal Content body (scrollable) */}
            <div className="flex-1 overflow-y-auto p-6">
              <pre className="text-xs font-mono text-slate-700 dark:text-slate-350 whitespace-pre-wrap leading-relaxed select-text">
                {selectedChunk.content}
              </pre>
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 border-t border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/35 flex justify-end shrink-0">
              <button
                onClick={() => setSelectedChunk(null)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-750 text-slate-700 dark:text-slate-200 text-xs font-extrabold rounded-xl transition-colors"
              >
                Close Inspector
              </button>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}
