import React, { useEffect } from 'react';
import { Outlet, Navigate, Link } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { Scale } from 'lucide-react';

export default function AuthLayout() {
  const { isAuthenticated } = useAuthStore();

  // Force system dark mode check or standard fallback
  useEffect(() => {
    const isDark = localStorage.getItem('theme') === 'dark' || 
      (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches);
    if (isDark) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, []);

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="min-h-screen bg-background-light dark:bg-background-dark text-slate-800 dark:text-slate-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8 relative overflow-hidden transition-colors duration-300">
      
      {/* Background blobs for premium aesthetic */}
      <div className="absolute top-0 left-1/4 w-96 h-96 bg-primary/10 rounded-full blur-3xl filter animate-pulse-subtle"></div>
      <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-secondary/10 rounded-full blur-3xl filter animate-pulse-subtle animate-delay-200"></div>

      <div className="sm:mx-auto sm:w-full sm:max-w-md z-10 text-center">
        <Link to="/" className="inline-flex items-center gap-2 text-2xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-primary to-secondary">
          <Scale className="h-8 w-8 text-primary" />
          LexiMind AI
        </Link>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400 font-medium">
          Legal Contract Intelligence Platform
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md z-10 px-4 sm:px-0">
        <div className="glass-card-light dark:glass-card-dark py-8 px-6 sm:px-10 rounded-2xl shadow-xl transition-all duration-300">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
