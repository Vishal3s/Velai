# Job Agent v2.0 🚀

An automated multi-portal job scraper, AI application agent, and **Google Gemini API** resume matcher built with FastAPI and SQLAlchemy.

---

## 🌟 Key Features

- **Multi-Portal Job Scraping**: Aggregates job opportunities concurrently from **LinkedIn**, **Indeed**, **Naukri**, and **RemoteOK**.
- **Gemini API Resume Matching**: Evaluates candidate resumes against target job descriptions using Google Gemini AI, producing structured fit scores, skill gap analysis, and tailored cover letter openings.
- **Automated Application Assistant**: Generates customized application packages, tailored cover letters, and application checklists.
- **RESTful API & Auth**: JWT-authenticated user management, job bookmarking, and alert subscriptions.
- **Robust Environment Handling**: SQLite fallback for effortless local testing alongside PostgreSQL support.

---

## 📁 Project Architecture

```
job_agent/
├── app/
│   ├── main.py                 # FastAPI app entrypoint & lifespan
│   ├── config.py               # Settings & Gemini API key management
│   ├── database.py             # DB connection & SQLite fallback engine
│   ├── models/
│   │   ├── domain.py           # User, Job, Resume, Application, Subscription ORM models
│   │   └── schemas.py          # Pydantic request/response schemas
│   ├── api/v1/
│   │   ├── auth.py             # User registration & JWT authentication
│   │   ├── jobs.py             # Multi-portal scraping & job management
│   │   ├── resume.py           # Resume upload & Gemini API matching
│   │   └── subscriptions.py    # Notification subscriptions
│   ├── scrapers/               # Standardized scraper engines (LinkedIn, Indeed, Naukri, RemoteOK)
│   └── services/
│       ├── gemini_matcher.py   # AI Resume matching engine (Google Gemini API)
│       ├── resume_parser.py    # PDF/DOCX text & skill extraction
│       ├── email_service.py    # Email notifications
│       └── apply_agent.py      # Application package generator
├── tests/                      # Pytest automated test suite
├── uploads/                    # Resume uploads directory
├── requirements.txt            # Python dependencies
└── run.py                      # Local dev launcher script
```

---

## 🔑 Environment Setup & Gemini API Key

Ensure your `.env` file in the project root includes your `GEMINI_API_KEY`:

```env
# Gemini API Key for AI Resume Matching & Reasoning
GEMINI_API_KEY=your_actual_gemini_api_key_here

# Database Settings
DATABASE_URL=postgresql://job_user:job_password@localhost:5432/job_agent_db
SECRET_KEY=your-jwt-secret-key
```

---

## 🚀 Running the Application

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch Server**:
   ```bash
   python run.py
   ```
   Or via Uvicorn:
   ```bash
   uvicorn app.main:app --reload
   ```

3. **Interactive API Documentation**:
   Open browser at: `http://127.0.0.1:8000/docs`

---

## 🧪 Running Automated Tests

Run pytest across all test modules:
```bash
pytest
```
