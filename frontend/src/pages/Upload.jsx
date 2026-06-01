import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDocStore } from '../store/docStore';
import { UploadCloud, File, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';

export default function Upload() {
  const navigate = useNavigate();
  const { uploadDocument, analyzeDocument } = useDocStore();
  const fileInputRef = useRef(null);
  
  const [dragActive, setDragActive] = useState(false);
  const [file, setFile] = useState(null);
  const [progress, setProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStep, setUploadStep] = useState(''); // 'uploading', 'analyzing', 'completed'
  const [error, setError] = useState('');

  const ALLOWED_TYPES = [
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document', // DOCX
    'text/plain',
    'image/png',
    'image/jpeg'
  ];

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const validateFile = (selectedFile) => {
    setError('');
    
    if (!selectedFile) return false;
    
    // Check file size (16MB max)
    if (selectedFile.size > 16 * 1024 * 1024) {
      setError('File is too large. Maximum size allowed is 16MB.');
      return false;
    }

    // Check file extension/type
    if (!ALLOWED_TYPES.includes(selectedFile.type) && !selectedFile.name.endsWith('.docx')) {
      setError('Invalid file format. Supported formats: PDF, DOCX, TXT, PNG, JPG.');
      return false;
    }

    return true;
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (validateFile(droppedFile)) {
        setFile(droppedFile);
      }
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (validateFile(selectedFile)) {
        setFile(selectedFile);
      }
    }
  };

  const handleButtonClick = () => {
    fileInputRef.current.click();
  };

  const handleUploadSubmit = async () => {
    if (!file) return;

    setIsUploading(true);
    setProgress(0);
    setUploadStep('uploading');
    setError('');

    try {
      // 1. Upload File
      const doc = await uploadDocument(file, (percent) => {
        setProgress(percent);
      });

      // 2. Mock Analysis step
      setUploadStep('analyzing');
      await analyzeDocument(doc.id);

      setUploadStep('completed');
      setTimeout(() => {
        navigate(`/documents/${doc.id}`);
      }, 1500);

    } catch (err) {
      setError(err.message || 'Failed to upload document');
      setIsUploading(false);
      setUploadStep('');
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6 select-none">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 dark:text-slate-50">Upload Legal Contract</h1>
        <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400 font-medium">
          Drag and drop your PDF, DOCX, TXT or scanned contract image to trigger structure analysis.
        </p>
      </div>

      <div className="glass-card-light dark:glass-card-dark rounded-2xl border border-border-light dark:border-border-dark p-6 space-y-6">
        
        {error && (
          <div className="rounded-xl bg-red-50 dark:bg-red-950/20 p-4 border border-red-200/50 dark:border-red-900/30 flex items-start gap-3 text-red-700 dark:text-red-400">
            <AlertCircle className="h-5.5 w-5.5 shrink-0" />
            <div className="text-sm font-semibold">{error}</div>
          </div>
        )}

        {!isUploading ? (
          <>
            {/* Drag & Drop Zone */}
            <div
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={handleButtonClick}
              className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
                dragActive 
                  ? 'border-primary bg-primary/5' 
                  : 'border-border-light dark:border-border-dark hover:border-slate-400 dark:hover:border-slate-600'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                className="hidden"
                onChange={handleFileChange}
                accept=".pdf,.docx,.txt,.png,.jpg,.jpeg"
              />
              
              <UploadCloud className="h-12 w-12 text-slate-400 dark:text-slate-500 mx-auto mb-4 animate-pulse-subtle" />
              <p className="text-slate-700 dark:text-slate-300 font-bold text-lg">
                Drag and drop your contract here
              </p>
              <p className="text-slate-400 dark:text-slate-500 text-xs mt-1.5 font-medium">
                PDF, DOCX, TXT, PNG, or JPG (up to 16MB)
              </p>
              <button
                type="button"
                className="mt-6 px-4 py-2.5 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700/80 text-slate-700 dark:text-slate-200 text-sm font-semibold rounded-xl transition-all"
              >
                Browse Files
              </button>
            </div>

            {/* Selected File Card */}
            {file && (
              <div className="flex items-center justify-between p-4 rounded-xl border border-border-light dark:border-border-dark bg-slate-50/50 dark:bg-slate-900/30">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="p-2 bg-primary/15 text-primary rounded-lg shrink-0">
                    <File className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-slate-800 dark:text-slate-100 truncate pr-4">
                      {file.name}
                    </p>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {(file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setFile(null)}
                  className="text-xs text-red-500 hover:underline font-bold px-2 py-1"
                >
                  Remove
                </button>
              </div>
            )}

            <button
              onClick={handleUploadSubmit}
              disabled={!file}
              className="w-full flex items-center justify-center py-3.5 rounded-xl text-white font-bold bg-gradient-to-r from-primary to-secondary shadow-glow-primary hover:opacity-95 disabled:opacity-50 disabled:pointer-events-none transition-all"
            >
              Analyze Contract Terms
            </button>
          </>
        ) : (
          /* Active upload state dashboard */
          <div className="py-8 text-center space-y-6">
            {uploadStep === 'uploading' && (
              <>
                <Loader2 className="h-10 w-10 text-primary animate-spin mx-auto" />
                <div>
                  <h3 className="text-lg font-bold text-slate-800 dark:text-slate-100">Uploading contract...</h3>
                  <p className="text-xs text-slate-400 mt-1">Transferring document files safely to secure storage.</p>
                </div>
                <div className="max-w-xs mx-auto">
                  <div className="w-full bg-slate-200 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                    <div 
                      className="bg-primary h-full transition-all duration-300 rounded-full"
                      style={{ width: `${progress}%` }}
                    ></div>
                  </div>
                  <span className="text-xs text-slate-500 font-extrabold mt-2 block">{progress}%</span>
                </div>
              </>
            )}

            {uploadStep === 'analyzing' && (
              <>
                <div className="relative h-12 w-12 mx-auto">
                  <Loader2 className="h-12 w-12 text-secondary animate-spin absolute top-0 left-0" />
                  <File className="h-6 w-6 text-slate-400 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-slate-800 dark:text-slate-100">Running AI Semantic Audits...</h3>
                  <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto leading-relaxed">
                    Executing OCR text extraction, dividing contract into chunks, and running clause classification.
                  </p>
                </div>
              </>
            )}

            {uploadStep === 'completed' && (
              <>
                <CheckCircle className="h-12 w-12 text-green-500 mx-auto animate-bounce" />
                <div>
                  <h3 className="text-lg font-bold text-slate-800 dark:text-slate-100">Analysis Complete!</h3>
                  <p className="text-xs text-slate-400 mt-1">Redirecting you to document viewer panel.</p>
                </div>
              </>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
