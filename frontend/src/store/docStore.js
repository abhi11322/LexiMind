import { create } from 'zustand';
import { docsService } from '../services/docs';
import { analysisService } from '../services/analysis';

export const useDocStore = create((set, get) => ({
  documents: [],
  activeDocument: null,
  activeAnalysis: {
    summary: '',
    clauses: [],
    obligations: [],
  },
  activeRiskReport: null,
  comparisons: [],
  activeComparison: null,
  isLoading: false,
  error: null,

  fetchDocuments: async () => {
    set({ isLoading: true, error: null });
    try {
      const data = await docsService.listDocuments();
      set({ documents: data, isLoading: false });
    } catch (err) {
      set({ error: err.message, isLoading: false });
    }
  },

  uploadDocument: async (file, onProgress) => {
    set({ isLoading: true, error: null });
    try {
      const data = await docsService.uploadDocument(file, onProgress);
      set((state) => ({
        documents: [data.document, ...state.documents],
        isLoading: false,
      }));
      return data.document;
    } catch (err) {
      set({ error: err.message, isLoading: false });
      throw err;
    }
  },

  deleteDocument: async (docId) => {
    set({ isLoading: true, error: null });
    try {
      await docsService.deleteDocument(docId);
      set((state) => ({
        documents: state.documents.filter((d) => d.id !== docId),
        activeDocument: state.activeDocument?.id === docId ? null : state.activeDocument,
        isLoading: false,
      }));
    } catch (err) {
      set({ error: err.message, isLoading: false });
      throw err;
    }
  },

  analyzeDocument: async (docId) => {
    set({ isLoading: true, error: null });
    try {
      const data = await analysisService.analyzeDocument(docId);
      // Update local document state to COMPLETED
      set((state) => ({
        documents: state.documents.map((d) => (d.id === docId ? data.document : d)),
        activeDocument: data.document,
        activeAnalysis: {
          summary: data.document.summary,
          clauses: data.clauses,
          obligations: data.obligations,
        },
        isLoading: false,
      }));
      return data;
    } catch (err) {
      set({ error: err.message, isLoading: false });
      throw err;
    }
  },

  fetchRiskReport: async (docId) => {
    set({ isLoading: true, error: null });
    try {
      const data = await analysisService.getRiskReport(docId);
      set({ activeRiskReport: data, isLoading: false });
      return data;
    } catch (err) {
      // If it doesn't exist, trigger generation
      try {
        const data = await analysisService.runRiskAnalysis(docId);
        set({ activeRiskReport: data.risk_report, isLoading: false });
        return data.risk_report;
      } catch (innerErr) {
        set({ error: innerErr.message, isLoading: false });
        throw innerErr;
      }
    }
  },

  fetchComparisons: async () => {
    set({ isLoading: true, error: null });
    try {
      const data = await analysisService.listComparisons();
      set({ comparisons: data, isLoading: false });
    } catch (err) {
      set({ error: err.message, isLoading: false });
    }
  },

  compareDocuments: async (docAId, docBId) => {
    set({ isLoading: true, error: null });
    try {
      const data = await analysisService.compareDocuments(docAId, docBId);
      set((state) => ({
        comparisons: [data.comparison, ...state.comparisons],
        activeComparison: data.comparison,
        isLoading: false,
      }));
      return data.comparison;
    } catch (err) {
      set({ error: err.message, isLoading: false });
      throw err;
    }
  },

  setActiveDocument: (doc) => {
    if (!doc) {
      set({ activeDocument: null, activeAnalysis: { summary: '', clauses: [], obligations: [] }, activeRiskReport: null });
    } else {
      set({
        activeDocument: doc,
        activeAnalysis: {
          summary: doc.summary || '',
          clauses: [], // fetched dynamically or from analysis
          obligations: [],
        },
      });
    }
  },

  clearError: () => set({ error: null }),
}));
