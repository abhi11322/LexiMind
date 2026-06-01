import API from './api';

export const authService = {
  /**
   * Register a new user account.
   */
  signup: async (email, password) => {
    const response = await API.post('/auth/signup', { email, password });
    return response.data;
  },

  /**
   * Log in user and fetch session JWT.
   */
  login: async (email, password) => {
    const response = await API.post('/auth/login', { email, password });
    return response.data;
  },

  /**
   * Fetch details of currently authenticated user.
   */
  getCurrentUser: async () => {
    const response = await API.get('/auth/me');
    return response.data;
  }
};
