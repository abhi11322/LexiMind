import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  Scale, 
  ShieldAlert, 
  Sparkles, 
  MessageSquareCode, 
  FileCheck, 
  ArrowRight,
  TrendingUp
} from 'lucide-react';

export default function Landing() {
  // Synchronize base page state with saved or system dark settings
  useEffect(() => {
    const isDark = localStorage.getItem('theme') === 'dark' || 
      (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches);
    if (isDark) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, []);

  const features = [
    {
      title: 'Contextual RAG Chat',
      desc: 'Ask complex legal questions and receive grounded responses annotated with precise page citations.',
      icon: MessageSquareCode,
      color: 'text-primary'
    },
    {
      title: 'Clause Extraction Engine',
      desc: 'Automatically extract critical clauses: Liability caps, Termination triggers, Indemnity, Intellectual Property.',
      icon: FileCheck,
      color: 'text-secondary'
    },
    {
      title: 'Automated Risk Audits',
      desc: 'Instantly scan contracts to detect unfair terms, hidden auto-renewals, and liability exposure.',
      icon: ShieldAlert,
      color: 'text-red-500'
    },
  ];

  return (
    <div className="min-h-screen bg-background-light dark:bg-background-dark text-slate-800 dark:text-slate-100 transition-colors duration-300 relative overflow-hidden select-none">
      
      {/* Decorative Blur Spheres */}
      <div className="absolute top-0 left-1/4 w-96 h-96 bg-primary/10 rounded-full blur-3xl filter animate-pulse-subtle"></div>
      <div className="absolute top-1/3 right-1/4 w-96 h-96 bg-secondary/15 rounded-full blur-3xl filter animate-pulse-subtle animate-delay-200"></div>

      {/* Navigation header */}
      <nav className="relative max-w-7xl mx-auto px-6 py-6 flex items-center justify-between z-10">
        <div className="flex items-center gap-2 font-black text-2xl tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-primary to-secondary">
          <Scale className="h-7 w-7 text-primary" />
          LexiMind AI
        </div>
        <div className="flex items-center gap-4">
          <Link to="/login" className="text-sm font-semibold hover:text-primary transition-colors">
            Sign In
          </Link>
          <Link to="/register" className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-primary to-primary-dark text-white font-semibold text-sm shadow-glow-primary hover:opacity-90 transition-all hover:scale-[1.02]">
            Start Free
          </Link>
        </div>
      </nav>

      {/* Hero section */}
      <section className="relative pt-20 pb-16 px-6 max-w-7xl mx-auto text-center z-10 flex flex-col items-center">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-primary/20 bg-primary/5 text-primary text-xs font-semibold uppercase tracking-wider mb-6 animate-float">
          <Sparkles className="h-4.5 w-4.5 text-primary" />
          Next-Gen AI Contract Review
        </div>
        
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight max-w-4xl text-slate-900 dark:text-slate-50 leading-[1.15]">
          Analyze Contracts. <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-secondary to-accent">
            Identify Risks in Seconds.
          </span>
        </h1>

        <p className="mt-6 text-lg md:text-xl text-slate-500 dark:text-slate-400 max-w-2xl font-medium leading-relaxed">
          LexiMind AI parses complex legal contracts using state-of-the-art OCR and Retrieval-Augmented Generation to summarize terms, extract obligations, and alert you to risky clauses.
        </p>

        <div className="mt-10 flex flex-col sm:flex-row gap-4 items-center justify-center">
          <Link to="/register" className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-gradient-to-r from-primary to-secondary text-white font-bold shadow-lg shadow-glow-primary hover:opacity-95 transition-all hover:scale-[1.03] flex items-center justify-center gap-2">
            Analyze Your Contract
            <ArrowRight className="h-5 w-5" />
          </Link>
          <Link to="/login" className="w-full sm:w-auto px-8 py-4 rounded-2xl border border-border-light dark:border-border-dark hover:bg-slate-100 dark:hover:bg-slate-800 font-semibold transition-all">
            See Dashboard Demo
          </Link>
        </div>
      </section>

      {/* Dashboard Mockup Preview */}
      <section className="relative px-6 max-w-5xl mx-auto z-10 pb-24">
        <div className="glass-card-light dark:glass-card-dark rounded-2xl shadow-2xl p-4 border border-border-light dark:border-border-dark/60 animate-slide-up">
          <div className="flex items-center justify-between pb-3 border-b border-border-light dark:border-border-dark/40 mb-4 px-2">
            <div className="flex gap-1.5">
              <span className="h-3 w-3 rounded-full bg-red-400"></span>
              <span className="h-3 w-3 rounded-full bg-amber-400"></span>
              <span className="h-3 w-3 rounded-full bg-green-400"></span>
            </div>
            <span className="text-xs font-semibold text-slate-400 select-none">LexiMind SaaS Sandbox</span>
            <div className="w-8"></div>
          </div>
          
          {/* Mock layout structure for immediate wow factor */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 min-h-[300px]">
            <div className="md:col-span-2 rounded-xl bg-slate-100/50 dark:bg-slate-800/40 p-5 flex flex-col gap-4">
              <div className="flex justify-between items-center">
                <div className="h-4 w-40 bg-slate-300 dark:bg-slate-700 rounded-md"></div>
                <div className="h-6 w-16 bg-red-100 dark:bg-red-950/40 rounded-full text-[10px] text-red-500 font-extrabold flex items-center justify-center">Risk: 6.5</div>
              </div>
              <div className="h-2 w-full bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full w-2/3 bg-red-500 rounded-full"></div>
              </div>
              <div className="space-y-2 mt-2">
                <div className="h-3 w-full bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
                <div className="h-3 w-11/12 bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
                <div className="h-3 w-4/5 bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
              </div>
              <div className="mt-auto flex items-center justify-between border-t border-slate-200 dark:border-slate-800 pt-3">
                <div className="flex gap-2">
                  <div className="h-5 w-20 bg-slate-200 dark:bg-slate-700 rounded-md"></div>
                  <div className="h-5 w-24 bg-slate-200 dark:bg-slate-700 rounded-md"></div>
                </div>
                <div className="h-6 w-20 bg-primary/20 rounded-lg text-primary text-[10px] font-bold flex items-center justify-center">View Analysis</div>
              </div>
            </div>
            
            <div className="rounded-xl bg-slate-100/50 dark:bg-slate-800/40 p-5 flex flex-col gap-4">
              <div className="h-4 w-28 bg-slate-300 dark:bg-slate-700 rounded-md"></div>
              <div className="flex-1 space-y-3">
                <div className="flex items-start gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary mt-1.5"></span>
                  <div className="h-3 w-11/12 bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
                </div>
                <div className="flex items-start gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary mt-1.5"></span>
                  <div className="h-3 w-4/5 bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
                </div>
                <div className="flex items-start gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary mt-1.5"></span>
                  <div className="h-3 w-9/12 bg-slate-200 dark:bg-slate-700/60 rounded-md"></div>
                </div>
              </div>
              <div className="h-9 w-full bg-slate-200 dark:bg-slate-700 rounded-xl"></div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature cards Grid */}
      <section className="relative px-6 max-w-7xl mx-auto py-16 border-t border-border-light dark:border-border-dark">
        <h2 className="text-3xl font-extrabold text-center mb-12 text-slate-900 dark:text-slate-50">
          Core Platform Capabilities
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {features.map((feature, i) => (
            <div key={i} className="glass-card-light dark:glass-card-dark p-8 rounded-2xl border border-border-light dark:border-border-dark/60 flex flex-col hover:scale-[1.02] transition-transform duration-300">
              <div className={`p-3 bg-slate-100 dark:bg-slate-800 w-fit rounded-xl mb-6`}>
                <feature.icon className={`h-6 w-6 ${feature.color}`} />
              </div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-slate-50 mb-3">
                {feature.title}
              </h3>
              <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed font-medium">
                {feature.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Footer */}
      <footer className="py-12 border-t border-border-light dark:border-border-dark text-center text-xs text-slate-400 dark:text-slate-500">
        <p>© 2026 LexiMind AI. All rights reserved. Built for secure, production-grade legal intelligence.</p>
      </footer>
    </div>
  );
}
