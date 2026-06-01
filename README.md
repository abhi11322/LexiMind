# LexiMind AI — Intelligent Contract Analysis Assistant

LexiMind AI is a Retrieval-Augmented Generation (RAG) powered web application designed to help legal professionals and individuals analyze, summarize, and extract insights from legal contracts and lease agreements.

---

## 🚀 Key Features

* **Secure Authentication**: JWT-based signup, login, and session management with protected dashboard routing.
* **Document Management**: PDF upload, page-by-page text extraction, and metadata indexing.
* **RAG-Powered Q&A**: Factual, grounded answers with supporting explanations and precise page-number citations.
* **Chronological Executive Summaries**: Flowing narrative overviews summarizing contract purpose, party obligations, financial commitments, and rules.
* **Categorized Risk Auditing**: Contract risk scanning classified under *Detected Risks*, *Potential Risks*, and *Clauses Not Detected In Retrieved Context*.
* **Vague Query Routing & Rewriting**: Automatically catches vague queries (e.g. `"what"`, `"explain"`) to provide helpful instructions, and rewrites conversational queries (e.g., `"How much do I pay?"` $\rightarrow$ `"What is the monthly rent amount?"`) to optimize vector search accuracy.
* **Calibrated Confidence Scoring**: Dynamic evaluation of answer quality based on maximum vector similarity scores, matched chunk count, and citation verification.
* **Robust Multi-Database Backend**: Dual support for SQLite development and production-ready PostgreSQL integration.

---

## 🛠️ Technology Stack

### Backend
* **Core**: Python, Flask
* **ORM / Database**: Flask-SQLAlchemy, SQLite (default dev), PostgreSQL (production)
* **AI & Search**: Qdrant (Vector DB), OpenAI API, Google Gemini API, Sentence-Transformers (Embeddings)

### Frontend
* **Core**: React, Vite, JavaScript
* **Styling**: Tailwind CSS
* **Networking**: Axios (configured with Vite API proxy to bypass CORS)

---

## 📦 Installation & Setup

### Backend Setup
1. Navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the `backend/` directory using `.env.example` as a template, adding your database connection string and API keys.
5. Run the Flask server:
   ```bash
   python -m backend.app
   ```

### Frontend Setup
1. Navigate to the frontend folder:
   ```bash
   cd ../frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Start the Vite dev server:
   ```bash
   npm run dev
   ```
4. Access the web app at `http://localhost:5173` (or the port specified in your console).
