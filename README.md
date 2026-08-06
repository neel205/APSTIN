# APSTIN — Arithmetic Problem-Solving Tool for Intelligent Numbers

APSTIN is a production-quality intelligent mathematics web application designed to solve arithmetic, algebra, calculus, matrices, geometry, trigonometry, and statistics problems while providing step-by-step educational explanations and dynamic 2D graph visualizations.

---

## 🏗️ Project Architecture & Layout

```text
APSTIN/
├── app.py                      # Flask Application Entry Point
├── config.py                   # Application Configuration & Environment Settings
├── requirements.txt            # Python Dependencies & Packages
├── README.md                   # Project Overview & Architecture Guide
├── .gitignore                  # Git Version Control Exclusions
├── database/                   # Database Connections & SQLAlchemy Setup
│   └── db.py
├── models/                     # Database Models & Schemas
│   └── history.py              # History & Analytics Database Model
├── routes/                     # Application Blueprints & Endpoints
│   ├── __init__.py
│   ├── api_routes.py          # /api/solve, /api/history, /api/stats
│   └── main_routes.py         # /, /dashboard, /history, /about, /settings
├── services/                   # Business Logic & Service Controllers
│   ├── __init__.py
│   ├── graph_service.py       # Plotly Graph Generation Service
│   ├── history_service.py     # History Recording & Deduplication Logic
│   └── parser_service.py      # Category Detection & Routing Controller
├── solver/                     # Mathematical Solver Modules (16 Topics)
│   ├── __init__.py
│   ├── algebra.py             # Polynomials, Equations, Factoring, Expansion
│   ├── arithmetic.py          # Numeric Calculations & Order of Operations
│   ├── boolean_algebra.py     # Logic Gates, Truth Values & Boolean Rules
│   ├── calculus.py            # Integrals, Derivatives, Limits
│   ├── complex_numbers.py     # Real & Imaginary Number Operations
│   ├── coordinate_geometry.py # Slopes, Distance & Line Equations
│   ├── finance.py             # Interest Calculations & Financial Math
│   ├── geometry.py            # Area, Volume & Geometric Formulas
│   ├── matrices.py            # Matrix Addition, Multiplication, Det, Inv
│   ├── number_theory.py       # Primes, GCD, LCM, Divisibility
│   ├── sequences.py           # Arithmetic & Geometric Series
│   ├── sets.py                # Set Union, Intersection & Difference
│   ├── statistics.py          # Mean, Median, Variance, Std Deviation
│   ├── trigonometry.py        # Trig Functions, Identities & Degrees
│   ├── units.py               # Unit Transformations & Conversions
│   └── vectors.py             # Vector Dot & Cross Products
├── utils/                      # Utilities & Error Classes
│   ├── errors.py              # Custom Exception Classes
│   └── helpers.py             # SymPy Safe Parsing & LaTeX Formatters
├── static/                     # Static Web Assets
│   ├── css/                   # Global Design System (Dark Theme & Glassmorphism)
│   ├── js/                    # Math Input, Solver API & History UI Scripts
│   └── images/                # Favicon, Logo & Icon Assets
├── templates/                  # Jinja2 HTML Page Views
│   ├── components/            # Reusable UI Blocks (Math Keyboard)
│   ├── index.html             # Home Landing Page
│   ├── dashboard.html         # Workspace Solver Interface
│   ├── history.html           # Solution History & Analytics
│   ├── about.html             # About APSTIN & Development Team
│   ├── settings.html          # Application Settings & Customization
│   └── ...
├── tests/                      # Automated Pytest Test Suite
│   ├── __init__.py
│   ├── test_routes.py         # API & Routing Unit Tests
│   └── test_solver.py         # Mathematical Engine Tests
├── docs/                       # Project Documentation & Formatting Reports
│   └── Matrix_Solution_Formatting_Report.docx
└── scripts/                    # Developer Helper Scripts & Scratch Tools
    ├── fix_parser.py
    ├── migrate_db.py
    └── scratch/               # One-Off Developer Scratch Scripts
```

---

## ⚡ Quick Start

1. **Clone the repository and enter directory**:
   ```bash
   git clone https://github.com/jaydevsondha03/APSTIN.git
   cd APSTIN
   ```

2. **Set up virtual environment & install dependencies**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Run the local development server**:
   ```bash
   python app.py
   # Or: flask run
   ```

4. **Run unit tests**:
   ```bash
   python -m pytest tests/
   ```
