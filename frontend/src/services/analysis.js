import API from './api';

export const analysisService = {
  /**
   * Trigger clause and metadata parsing.
   */
  analyzeDocument: async (documentId) => {
    const response = await API.post('/analysis/analyze', { document_id: documentId });
    return response.data;
  },

  /**
   * Fetch existing summary, clauses, and obligations details for a document.
   */
  getAnalysisDetails: async (documentId) => {
    const response = await API.get(`/analysis/${documentId}/details`);
    return response.data;
  },

  /**
   * Trigger risk assessment engine.
   */
  runRiskAnalysis: async (documentId) => {
    const response = await API.post('/analysis/risk-analysis', { document_id: documentId });
    return response.data;
  },

  /**
   * Fetch generated risk report details.
   */
  getRiskReport: async (documentId) => {
    const response = await API.get(`/analysis/risk-report/${documentId}`);
    return response.data;
  },

  /**
   * Compare two contracts side-by-side.
   */
  compareDocuments: async (docAId, docBId) => {
    const response = await API.post('/comparisons/compare', { doc_a_id: docAId, doc_b_id: docBId });
    return response.data;
  },

  /**
   * Fetch list of user comparisons.
   */
  listComparisons: async () => {
    const response = await API.get('/comparisons');
    return response.data;
  },

  /**
   * Get single comparison results.
   */
  getComparisonDetails: async (compId) => {
    const response = await API.get(`/comparisons/${compId}`);
    return response.data;
  },

  /**
   * Send a question to the document's RAG chat engine.
   */
  sendChatMessage: async (documentId, message) => {
    const response = await API.post('/chat/query', { 
      document_id: documentId, 
      query: message,
      top_k: 4 
    });
    return response.data;
  },

  /**
   * Fetch full chat transcript for a document.
   */
  getChatHistory: async (documentId) => {
    const response = await API.get(`/chat/history/${documentId}`);
    return response.data;
  }
};
