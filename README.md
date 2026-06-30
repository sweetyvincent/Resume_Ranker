# Redrob Intelligent Candidate Discovery & Ranking System

This repository contains the complete implementation for the **Intelligent Candidate Discovery & Ranking Challenge** by **Team Antigravity**.

Our solution ranks a pool of 100,000 candidates for the *Senior AI/ML Engineer (Intelligence Layer)* role at Redrob, using a highly optimized, two-stage hybrid scoring engine.

---

## 🚀 Two-Stage Pipeline Architecture

### 1. Stage 1: Hard Filters (Anomalies & Traps)
- **Honeypot Filter**: Evaluates profiles for logical contradictions (e.g., candidates claiming experience at startups before they were founded, or having 3+ expert/advanced skills with 0 duration months). Excludes exactly **98 honeypots**.
- **Consulting-Only Trap**: Excludes candidates who have worked exclusively at consulting firms (TCS, Infosys, Wipro, etc.).
- **Non-Technical Filter**: Skips candidates whose current and historical roles are strictly non-technical (e.g., HR, Accountant, Marketing Manager).

### 2. Stage 2: Hybrid Scoring Engine
For the remaining technical candidates, we compute a weighted composite score:
- **Technical Fit (50% weight)**: Semantic and lexical keyword matching for vector search and NLP/ML skills, plus title alignment. Candidates with CV/Speech/Robotics backgrounds and no retrieval/NLP exposure are penalized (tech score * 0.1).
- **Experience Fit (20% weight)**: Evaluates total years of experience (ideal range 5-9 years, peak at 6-8) and product company experience.
- **Behavioral Signals (30% weight)**: Dynamically weights notice period (preferring <= 30 days), platform activity (penalizing inactivity > 180 days), and engagement rates.

### 📝 Dynamic & Factual Reasoning
Generates 1-2 sentences of factual, rank-consistent reasoning for each candidate in the top 100, referencing their exact skills, experience years, notice period, and past employers.

---

## 🛠️ Installation and Setup

### 1. Prerequisites
- Python 3.8+ (tested on Python 3.11)
- Pip

### 2. Install Dependencies
Run the following command to install the required dependencies:
```bash
pip install -r requirements.txt
```

---

## 💻 How to Run

### 1. Run the Candidate Ranker
To process the candidates dataset and generate the ranked shortlist CSV file:
```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```
- **Runtime**: ~18 seconds for all 100,000 candidates.
- **Memory Footprint**: < 80 MB RAM (utilizes streaming generator).

### 2. Generate Slide Decks
To build the explanatory presentation slide decks in PDF and PowerPoint formats:
```bash
# Generate PDF Slide Deck
python generate_pdf.py

# Generate PowerPoint Slide Deck
python generate_pptx.py
```

---

## 📁 Repository Structure

- `rank.py`: Core candidate filtering, ranking, and reasoning script.
- `generate_pdf.py`: Script to generate `approach_deck.pdf` using ReportLab.
- `generate_pptx.py`: Script to generate `approach_deck.pptx` using `python-pptx`.
- `requirements.txt`: Python package requirements.
- `submission_metadata.yaml`: Metadata file containing team and compute info.
- `team_antigravity.csv`: The final validated top 100 candidate shortlist.
- `approach_deck.pptx`: The widescreen PowerPoint slide deck.
- `approach_deck.pdf`: The PDF slide deck.
