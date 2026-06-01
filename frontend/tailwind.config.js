/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class', // Support toggling dark mode manually
  theme: {
    extend: {
      colors: {
        // Deep modern dark-theme palette
        background: {
          light: '#f8fafc', // slate-50
          dark: '#0b0f19',  // custom deep midnight blue
        },
        card: {
          light: '#ffffff',
          dark: '#111827',  // slate-900 / gray-900
        },
        border: {
          light: '#e2e8f0', // slate-200
          dark: '#1f2937',  // slate-800
        },
        primary: {
          DEFAULT: '#6366f1', // Indigo-500
          light: '#818cf8',
          dark: '#4f46e5',
        },
        secondary: {
          DEFAULT: '#a855f7', // Purple-500
          light: '#c084fc',
          dark: '#9333ea',
        },
        accent: {
          DEFAULT: '#06b6d4', // Cyan-500
          light: '#22d3ee',
          dark: '#0891b2',
        },
        risk: {
          low: '#10b981',      // Emerald-500
          medium: '#f59e0b',   // Amber-500
          high: '#ef4444',     // Red-500
          critical: '#7f1d1d', // Red-900
        }
      },
      fontFamily: {
        sans: ['Outfit', 'Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out forwards',
        'slide-up': 'slideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'pulse-subtle': 'pulseSubtle 2s infinite ease-in-out',
        'float': 'float 3s ease-in-out infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(12px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        pulseSubtle: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-6px)' },
        }
      },
      boxShadow: {
        'glass-light': '0 8px 32px 0 rgba(31, 38, 135, 0.05)',
        'glass-dark': '0 8px 32px 0 rgba(0, 0, 0, 0.37)',
        'glow-primary': '0 0 15px rgba(99, 102, 241, 0.4)',
      }
    },
  },
  plugins: [],
}
