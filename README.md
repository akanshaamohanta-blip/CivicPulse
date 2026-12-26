# CivicPulse – AI-Powered Civic Complaint Management System

CivicPulse is an AI-powered civic complaint management platform designed to classify public complaints, identify duplicate reports, track recurring civic issues and prioritize problems based on urgency and community impact.

## Features

- **Complaint Classification:** Automatically classifies complaints into Water, Roads, Electricity and Sanitation using Sentence Transformers and Logistic Regression.
- **Duplicate Detection:** Identifies similar unresolved complaints using FAISS similarity search.
- **Location-Based Matching:** Checks geographical proximity within 300 metres when exact complaint locations are available.
- **Urgency Detection:** Uses keyword-based rules and complaint duration to identify high-priority issues.
- **Priority Scoring:** Ranks issues based on urgency, number of reports and days open.
- **Issue Tracking:** Maintains complaint history and supports status updates.
- **Recurring Issue Detection:** Identifies frequently reported problems by area and category over a configurable time period.
- **Interactive Dashboard:** Displays complaint statistics, unresolved issues, priority rankings and recurring problem trends.

## Technology Stack

- Python
- Streamlit
- FastAPI
- Sentence Transformers
- Scikit-learn (Logistic Regression)
- FAISS
- SQLite

## System Architecture

CivicPulse follows a modular client-server architecture:

**Streamlit Frontend → FastAPI Backend → NLP Processing → Database**

### Project Structure

| File | Description |
|---|---|
| `app.py` | Streamlit frontend |
| `api.py` | FastAPI backend |
| `service.py` | Complaint processing, duplicate detection and priority calculation |
| `nlp.py` | Text classification, urgency detection and semantic similarity |
| `db.py` | Database operations |
| `config.py` | Application configuration |
| `sample_data.py` | Sample complaint data |

## Priority Calculation

Each unresolved issue receives a priority score out of 100:

- Urgency: Up to 40 points
- Number of reports: Up to 40 points
- Days open: Up to 20 points

Resolved issues receive a priority score of zero.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/CivicPulse.git
cd CivicPulse
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

Start the FastAPI backend in one terminal:

```bash
uvicorn api:app --reload
```

Start the Streamlit frontend in another terminal:

```bash
streamlit run app.py
```

*Note: The FastAPI command assumes the application instance in `api.py` is named `app`. Adjust it if your implementation uses a different name.*

## Future Enhancements

- Multilingual complaint classification.
- Advanced urgency prediction.
- Real-time notifications for critical civic issues.
- Improved geospatial analytics.
- Administrative dashboards and role-based access.

## Objective

To improve civic issue reporting and management through natural language processing, semantic duplicate detection and intelligent priority-based issue tracking.