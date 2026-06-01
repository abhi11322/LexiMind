import axios from 'axios';

// Create base Axios instance pointing to the Flask backend
const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor: Inject JWT token into headers if available
API.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('leximind_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response Interceptor: Catch global API errors (e.g. 401 Unauthorized)
API.interceptors.response.use(
  (response) => response,
  (error) => {
    const { response } = error;
    
    if (response) {
      // Handle session expiration
      if (response.status === 401 && localStorage.getItem('leximind_token')) {
        localStorage.removeItem('leximind_token');
        localStorage.removeItem('leximind_user');
        window.location.href = '/login?expired=true';
      }
      
      // Pass the server error message down
      const errorMessage = response.data?.error || 'An unexpected error occurred';
      return Promise.reject(new Error(errorMessage));
    }
    
    return Promise.reject(new Error('Network error. Please check your backend connection.'));
  }
);

export default API;
