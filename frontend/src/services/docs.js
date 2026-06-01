import API from './api';

export const docsService = {
  /**
   * Fetch all documents owned by user.
   */
  listDocuments: async () => {
    const response = await API.get('/documents');
    return response.data;
  },

  /**
   * Fetch single document detail.
   */
  getDocumentDetails: async (docId) => {
    const response = await API.get(`/documents/${docId}`);
    return response.data;
  },

  /**
   * Upload file with progress tracking callback.
   */
  uploadDocument: async (file, onUploadProgress) => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await API.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (onUploadProgress && progressEvent.total) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onUploadProgress(percentCompleted);
        }
      },
    });
    return response.data;
  },

  /**
   * Delete a document by ID.
   */
  deleteDocument: async (docId) => {
    const response = await API.delete(`/documents/${docId}`);
    return response.data;
  }
};
