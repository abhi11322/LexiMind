import React, { useState, useEffect } from 'react';
import { Outlet, Navigate, Link, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { 
  Scale, 
  LayoutDashboard, 
  UploadCloud, 
  GitCompare, 
  LogOut, 
  Sun, 
  Moon, 
  Menu, 
  X,
  User as UserIcon
} from 'lucide-react';

export default function DashboardLayout() {
  const { isAuthenticated, logout, user } = useAuthStore();
  const location = useLocation();
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'dark');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Sync theme changes with DOM
  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('theme', 'light');
    }
  }, [theme]);

  // Check initial theme state on system settings
  useEffect(() => {
    const isDark = localStorage.getItem('theme') === 'dark' || 
      (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches);
    setTheme(isDark ? 'dark' : 'light');
  }, []);

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : 'dark');
  };

  const navItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Upload Contract', path: '/upload', icon: UploadCloud },
    { name: 'Compare Contracts', path: '/compare', icon: GitCompare },
  ];

  return (
    <div className="min-h-screen bg-background-light dark:bg-background-dark text-slate-800 dark:text-slate-100 flex flex-col md:flex-row transition-colors duration-300">
      
      {/* Mobile Top Navbar */}
      <header className="md:hidden flex items-center justify-between px-6 py-4 glass-card-light dark:glass-card-dark border-b border-border-light dark:border-border-dark z-20 w-full">
        <Link to="/dashboard" className="flex items-center gap-2 font-bold text-lg text-transparent bg-clip-text bg-gradient-to-r from-primary to-secondary">
          <Scale className="h-6 w-6 text-primary" />
          LexiMind AI
        </Link>
        <div className="flex items-center gap-3">
          <button 
            onClick={toggleTheme} 
            className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors"
            aria-label="Toggle Dark Mode"
          >
            {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
          </button>
          <button 
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)} 
            className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors"
            aria-label="Toggle Menu"
          >
            {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>
      </header>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden fixed inset-0 z-30 pt-16 bg-background-light dark:bg-background-dark/95 animate-fade-in">
          <nav className="flex flex-col p-6 gap-4">
            {navItems.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl font-semibold transition-all ${
                  location.pathname === item.path
                    ? 'bg-primary text-white shadow-glow-primary'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <item.icon className="h-5 w-5" />
                {item.name}
              </Link>
            ))}
            <div className="h-px bg-border-light dark:bg-border-dark my-2"></div>
            <button
              onClick={() => {
                setMobileMenuOpen(false);
                logout();
              }}
              className="flex items-center gap-3 px-4 py-3 rounded-xl text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20 font-semibold transition-colors text-left"
            >
              <LogOut className="h-5 w-5" />
              Sign Out
            </button>
          </nav>
        </div>
      )}

      {/* Desktop Sidebar */}
      <aside className="hidden md:flex flex-col w-64 glass-card-light dark:glass-card-dark border-r border-border-light dark:border-border-dark p-6 transition-all duration-300 select-none">
        
        {/* Branding logo */}
        <div className="mb-8">
          <Link to="/dashboard" className="flex items-center gap-2 text-2xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-primary to-secondary">
            <Scale className="h-7 w-7 text-primary" />
            LexiMind AI
          </Link>
          <span className="text-[10px] uppercase font-bold tracking-widest text-slate-400 dark:text-slate-500 block mt-1">
            Contract Intelligence
          </span>
        </div>

        {/* Sidebar Nav Items */}
        <nav className="flex-1 space-y-1.5">
          {navItems.map((item) => {
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-primary to-primary-dark text-white shadow-glow-primary'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-slate-100'
                }`}
              >
                <item.icon className={`h-5 w-5 ${isActive ? 'text-white' : 'text-slate-400 dark:text-slate-500'}`} />
                {item.name}
              </Link>
            );
          })}
        </nav>

        {/* User profile section & Actions */}
        <div className="border-t border-border-light dark:border-border-dark pt-6 mt-6">
          <div className="flex items-center gap-3 px-2 mb-4">
            <div className="h-9 w-9 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center text-primary">
              <UserIcon className="h-4 w-4" />
            </div>
            <div className="overflow-hidden flex-1">
              <p className="text-sm font-semibold truncate text-slate-700 dark:text-slate-200">
                {user?.email || 'User Account'}
              </p>
              <p className="text-xs text-slate-400 dark:text-slate-500 truncate">
                Active Client
              </p>
            </div>
          </div>
          
          <div className="flex gap-2">
            <button
              onClick={toggleTheme}
              className="flex-1 flex items-center justify-center p-2.5 rounded-xl border border-border-light dark:border-border-dark hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400 transition-colors"
              title="Toggle Dark Mode"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            
            <button
              onClick={logout}
              className="flex-1 flex items-center justify-center p-2.5 rounded-xl border border-red-200/50 dark:border-red-950/20 text-red-500 hover:bg-red-50 dark:hover:bg-red-950/15 transition-colors"
              title="Sign Out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Primary Dashboard Workspace Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto px-6 py-8 md:px-10 md:py-10">
        <div className="max-w-6xl w-full mx-auto animate-slide-up">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
