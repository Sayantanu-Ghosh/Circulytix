# CircuLytix v2 ♻️
**Advanced AI-Driven Circular Economy LCA & MFA Platform**

CircuLytix v2 is a modern, production-grade application for predicting and analyzing the environmental impact of material flows in the metallurgy sector. By integrating Machine Learning (XGBoost) with Explainable AI (SHAP), Life Cycle Assessment (LCA), NetworkX-based Material Flow Analysis (MFA), and TOPSIS Multi-Criteria Decision Analysis (MCDA), it enables robust, data-driven sustainability strategies.

---

## ⚡ Features
- **Explainable Predictions:** Two-stage XGBoost model predicts Energy, Water, and CO₂ emissions with detailed feature importance computed via SHAP.
- **Material Flow Analysis (MFA):** NetworkX-powered directed graph generation with automated mass-balance validation and Material Circularity Indicator (MCI) scoring.
- **Uncertainty Quantification:** Monte Carlo simulations dynamically perturb input constraints to provide percentile-based confidence intervals on environmental impacts.
- **Scenario Comparison:** Evaluate and rank multiple circular/linear strategies simultaneously using the TOPSIS algorithm based on user-weighted criteria.
- **Full-Stack Architecture:** 
  - **Backend**: High-performance FastAPI server, async MongoDB persistence.
  - **Frontend**: Next.js App Router featuring a premium Glassmorphic UI with dynamic charting and animations.
  - **Dockerized Base**: Instant deployment via defined container setups.

## 🚀 Quickstart

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for local frontend dev)
- Python 3.10+ (for local backend dev)

### Using Docker (Recommended)
This will start MongoDB, the FastAPI backend, and the Next.js frontend.
1. Clone the repository and navigate to the root directory.
2. Ensure you copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Boot the environment:
   ```bash
   docker-compose up --build
   ```
4. Access the application:
   - Frontend: [http://localhost:3000](http://localhost:3000)
   - Backend API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Local Development Setup

#### Backend
```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
# Train the model (requires Dataset.csv or loads from existing project path)
python -m app.ml.train_xgboost

# Start backend
uvicorn app.main:app --reload --port 8000
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## 🏗️ Technical Stack
- **AI / ML Core**: Scikit-Learn, XGBoost, SHAP, Joblib
- **Scientific Computing**: Numpy, Pandas, Scipy, NetworkX
- **Backend API**: FastAPI, Pydantic, Motor (MongoDB Async Driver)
- **Frontend App**: Next.js (React), Typescript, TailwindCSS (Vanilla Extracted), Axios
- **Database**: MongoDB

## ⚖️ License
This software is provided under the [MIT License](LICENSE).

---
*CircuLytix v2 — Sustainable Materials Intelligence*
