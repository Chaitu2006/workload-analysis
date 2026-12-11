# Public Service Workload Narrative Assistant

An AI-powered government analytics web application built with **Flask**, **Pandas**, **NumPy**, **Chart.js**, **Bootstrap 5**, **SQLite**, and **ReportLab** that analyzes public service department workload datasets and generates verified, human-readable narrative reports and downloadable PDF documents.

---

## Key Features

1. **Home Overview (`/`)** — Project introduction, architecture overview, main features, and 4-step workflow.
2. **Analytics Dashboard (`/dashboard`)** — Live KPIs (Total Received, Completed, Pending, Completion %) and interactive Chart.js visualizations computed dynamically from SQLite.
3. **Data Upload & Validation (`/upload`)** — Drag-and-drop CSV (`.csv`) and Excel (`.xlsx`, `.xls`) upload with strict Pandas validation, row-level error messages, dataset preview, and SQLite dataset history.
4. **Workload Analysis (`/analysis`)** — Department-level completion rates, pending shares, processing times, composite Workload Pressure Score, and automatic detection of **Overloaded** departments.
5. **AI Narrative Assistant (`/narrative`)** — Generates structured narrative summaries grounded strictly in verified Pandas/NumPy statistics. Includes a built-in offline **Verified Local NLG Engine** plus optional **Hugging Face Transformers**, **Hugging Face Inference API**, **OpenAI**, and **Google Gemini** integrations.
6. **Report Generation & PDF Export (`/reports`)** — Detailed report preview, SQLite report archive, and downloadable multi-section PDF reports with embedded bar charts.

---

## Project Folder Structure

```text
public-service-workload-assistant/
│
├── app.py                      # Main Flask application & REST API routes
├── config.py                   # Configuration & optional AI API keys
├── requirements.txt            # Python dependencies
├── README.md                   # Installation & usage documentation
├── .env.example                # Optional environment variables template
│
├── data/
│   └── sample_workload.csv     # Sample public service dataset
│
├── instance/                   # SQLite database (auto-created at runtime)
├── uploads/                    # Uploaded CSV/Excel files (auto-created at runtime)
│
├── services/
│   ├── __init__.py
│   ├── database.py             # SQLite schema & CRUD operations
│   ├── data_processor.py       # Pandas & NumPy validation and metrics engine
│   ├── ai_narrative.py         # Verified AI narrative generation engine
│   └── pdf_generator.py        # ReportLab PDF builder with embedded charts
│
├── static/
│   ├── css/
│   │   └── style.css           # Blue & white government dashboard theme
│   └── js/
│       ├── main.js             # Shared navigation, API client & toast utilities
│       ├── dashboard.js        # Dashboard KPIs & Chart.js charts
│       ├── upload.js           # File dropzone, validation errors & dataset history
│       ├── analysis.js         # Overload detection & comparison charts
│       ├── narrative.js        # AI narrative generator UI
│       └── reports.js          # Report creation, preview & PDF download
│
└── templates/
    ├── base.html               # Responsive sidebar layout & Bootstrap 5 shell
    ├── index.html              # 1. Home Page
    ├── dashboard.html          # 2. Dashboard
    ├── upload.html             # 3. Data Upload
    ├── analysis.html           # 4. Workload Analysis
    ├── narrative.html          # 5. AI Narrative Assistant
    └── reports.html            # 6. Report Generation
```

---

## Sample Dataset Format

`data/sample_workload.csv`:

```csv
Department,Received,Completed,Pending,Processing_Days
Health,500,400,100,3
Revenue,700,550,150,5
Education,400,350,50,2
Transport,600,450,150,6
Municipal,800,600,200,7
```

**Expected Executive Narrative Output for Sample Data:**
> *"During the reporting period, 3,000 applications were received. A total of 2,350 applications were completed, while 650 applications remain pending. The analysis identifies Municipal as the department with the highest pending workload. Additional attention may be required to improve processing efficiency."*

---

## How to Install and Run

### 1. Prerequisites
- Python 3.10 or higher (`python --version`)
- `pip` package manager

### 2. Navigate to the Project Folder
```bash
cd public-service-workload-assistant
```

### 3. Create & Activate a Virtual Environment (Recommended)

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

*(Optional)* To run local Hugging Face Transformers pipelines (`google/flan-t5-base`):
```bash
pip install transformers torch
```

### 5. Run the Flask Server
```bash
python app.py
```

Open your browser and visit:
`http://127.0.0.1:5000`

---

## Optional AI API Configuration

By default, the **Verified Local NLG Engine** works 100% offline with zero external API keys.
If you want to connect Hugging Face Inference API, OpenAI, or Google Gemini:
1. Copy `.env.example` to `.env`.
2. Add your token (`HF_API_TOKEN`, `OPENAI_API_KEY`, or `GEMINI_API_KEY`), or enter it directly in the **AI Narrative Assistant** page.
