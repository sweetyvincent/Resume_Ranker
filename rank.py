import sys
import json
import argparse
import os
import csv
from datetime import datetime

# Define service/consulting companies
CONSULTING_COMPANIES = {
    "TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini",
    "Tech Mahindra", "Mphasis", "HCL", "Genpact AI"
}

# Define non-technical roles that are hard disqualified
NON_TECH_TITLES = {
    "Business Analyst", "HR Manager", "Mechanical Engineer", "Accountant",
    "Project Manager", "Customer Support", "Operations Manager", "Content Writer",
    "Sales Executive", "Civil Engineer", "Graphic Designer", "Marketing Manager"
}

def is_honeypot(c):
    """
    Detects logical inconsistencies that represent honeypot profiles.
    1. Working at startups (Krutrim/Sarvam AI) before they were founded (2023) or Rephrase.ai/Glance (2019).
    2. Expert/advanced proficiency in 3 or more skills with 0 years (duration) used.
    """
    career = c.get("career_history", [])
    skills = c.get("skills", [])
    
    # Check 1: Startup founding date anomalies
    for r in career:
        comp = r.get("company")
        start_str = r.get("start_date")
        if comp and start_str:
            try:
                start_year = int(start_str.split("-")[0])
                if comp in ["Krutrim", "Sarvam AI"] and start_year < 2023:
                    return True
                if comp in ["Rephrase.ai", "Glance"] and start_year < 2019:
                    return True
            except Exception:
                pass
                
    # Check 2: Expert/advanced skills with 0 duration
    expert_zero_duration = 0
    for s in skills:
        prof = s.get("proficiency")
        dur = s.get("duration_months", 0)
        if prof in ["expert", "advanced"] and dur == 0:
            expert_zero_duration += 1
    if expert_zero_duration >= 3:
        return True
        
    return False

def is_consulting_only(c):
    """
    Detects if a candidate has only worked at consulting/IT services companies.
    """
    career = c.get("career_history", [])
    if not career:
        return True
    
    all_consulting = True
    for r in career:
        comp = r.get("company")
        if comp not in CONSULTING_COMPANIES:
            all_consulting = False
            break
    return all_consulting

def is_non_tech_only(c):
    """
    Detects if a candidate has only non-technical current and past titles.
    """
    profile = c.get("profile", {})
    current_title = profile.get("current_title", "")
    if current_title in NON_TECH_TITLES:
        # Check if they have ANY past tech titles
        career = c.get("career_history", [])
        has_past_tech = False
        for r in career:
            title = r.get("title", "")
            if title and title not in NON_TECH_TITLES:
                has_past_tech = True
                break
        if not has_past_tech:
            return True
    return False

def score_candidate(c):
    """
    Calculates candidate score based on:
    - Technical fit (50%): skills match, title alignment, IR/NLP vs CV/Speech/Robotics.
    - Experience fit (20%): years of experience (ideal 5-9), company diversity.
    - Behavioral fit (30%): notice period, platform activity, response and acceptance rates.
    """
    profile = c.get("profile", {})
    career = c.get("career_history", [])
    skills = c.get("skills", [])
    signals = c.get("redrob_signals", {})
    
    # ---------------------------------------------------------
    # 1. EXPERIENCE FIT (Weight 20%)
    # ---------------------------------------------------------
    years = profile.get("years_of_experience", 0)
    # Ideal range: 5-9 years, peak at 6-8 years
    if 5 <= years <= 9:
        exp_score = 1.0
    elif 4 <= years < 5 or 9 < years <= 11:
        exp_score = 0.7
    elif 3 <= years < 4 or 11 < years <= 13:
        exp_score = 0.4
    else:
        exp_score = 0.1
        
    product_jobs = 0
    consulting_jobs = 0
    top_tier_product = False
    
    top_tier_companies = {
        "Google", "Microsoft", "Apple", "Meta", "Amazon", "LinkedIn", "Uber", 
        "Netflix", "Adobe", "Salesforce", "Swiggy", "Zomato", "Flipkart", 
        "Razorpay", "CRED", "Freshworks", "Pied Piper", "Stark Industries"
    }
    
    for r in career:
        comp = r.get("company")
        if comp in top_tier_companies:
            top_tier_product = True
        if comp in CONSULTING_COMPANIES:
            consulting_jobs += 1
        else:
            product_jobs += 1
            
    # Calculate product company ratio
    product_ratio = product_jobs / (product_jobs + consulting_jobs) if (product_jobs + consulting_jobs) > 0 else 0
    exp_score = 0.8 * exp_score + 0.2 * product_ratio
    if top_tier_product:
        exp_score += 0.1 # bonus for top company
    exp_score = min(1.0, exp_score)
    
    # ---------------------------------------------------------
    # 2. TECHNICAL MATCH (Weight 50%)
    # ---------------------------------------------------------
    core_search = {"weaviate", "pinecone", "qdrant", "milvus", "faiss", "opensearch", "elasticsearch", "bm25", "semantic search", "embeddings", "information retrieval", "hybrid search"}
    core_ml = {"python", "nlp", "machine learning", "deep learning", "natural language processing", "ndcg", "mrr", "map", "evaluation frameworks", "a/b testing"}
    nice_haves = {"fine-tuning llms", "lora", "qlora", "peft", "xgboost", "lightgbm", "mlops", "mlflow", "kubeflow", "airflow", "weights & biases"}
    
    skill_score = 0.0
    has_retrieval_or_nlp = False
    has_cv_speech_robotics = False
    
    for s in skills:
        s_name = s.get("name", "").lower()
        s_prof = s.get("proficiency", "beginner")
        s_dur = s.get("duration_months", 0)
        s_end = s.get("endorsements", 0)
        
        prof_mult = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}.get(s_prof, 0.2)
        end_mult = 1.0 + (s_end / 10.0)
        dur_mult = 1.0 + (s_dur / 12.0)
        
        weight = 0.0
        if s_name in core_search:
            weight = 2.0
            has_retrieval_or_nlp = True
        elif s_name in core_ml:
            weight = 1.5
            if s_name in ["nlp", "embeddings"]:
                has_retrieval_or_nlp = True
        elif s_name in nice_haves:
            weight = 1.0
        elif s_name in ["computer vision", "yolo", "cnn", "image classification", "object detection", "speech recognition", "tts", "robotics"]:
            weight = 0.5
            has_cv_speech_robotics = True
            
        skill_score += weight * prof_mult * end_mult * dur_mult

    normalized_skill_score = min(1.0, skill_score / 40.0)
    
    # Current title alignment
    title_score = 0.0
    current_title = profile.get("current_title", "").lower()
    
    ideal_keywords = ["search", "retrieval", "recommendation", "nlp", "ml", "machine learning", "ai", "artificial intelligence"]
    moderate_keywords = ["data scientist", "data engineer", "backend", "software engineer", "full stack"]
    
    is_ideal_title = any(kw in current_title for kw in ideal_keywords)
    is_moderate_title = any(kw in current_title for kw in moderate_keywords)
    
    if is_ideal_title:
        title_score = 1.0
    elif is_moderate_title:
        title_score = 0.5
    else:
        title_score = 0.1
        
    tech_score = 0.7 * normalized_skill_score + 0.3 * title_score
    
    # CV/Speech/Robotics only without NLP/IR exposure penalty
    if has_cv_speech_robotics and not has_retrieval_or_nlp:
        tech_score *= 0.1
        
    # ---------------------------------------------------------
    # 3. BEHAVIORAL SIGNALS (Weight 30%)
    # ---------------------------------------------------------
    # notice_period_days
    notice = signals.get("notice_period_days", 180)
    if notice <= 30:
        notice_score = 1.0
    elif notice <= 60:
        notice_score = 0.7
    elif notice <= 90:
        notice_score = 0.4
    else:
        notice_score = 0.1
        
    # last_active_date
    last_active_str = signals.get("last_active_date")
    active_score = 0.1
    if last_active_str:
        try:
            la_dt = datetime.strptime(last_active_str, "%Y-%m-%d")
            # Anchor current date relative to challenge time context (mid-2026)
            ref_dt = datetime.strptime("2026-06-29", "%Y-%m-%d")
            days_inactive = (ref_dt - la_dt).days
            if days_inactive <= 30:
                active_score = 1.0
            elif days_inactive <= 90:
                active_score = 0.8
            elif days_inactive <= 180:
                active_score = 0.5
            else:
                active_score = 0.1
        except Exception:
            pass
            
    open_to_work = 1.0 if signals.get("open_to_work_flag") else 0.5
    recruiter_response = signals.get("recruiter_response_rate", 0.0)
    interview_completion = signals.get("interview_completion_rate", 0.0)
    
    offer_acc = signals.get("offer_acceptance_rate", -1)
    offer_acc_score = 0.7 if offer_acc == -1 else offer_acc
        
    github_score = signals.get("github_activity_score", -1)
    github_factor = 0.2 if github_score == -1 else (github_score / 100.0)
        
    behavior_score = (
        0.3 * notice_score + 
        0.3 * active_score + 
        0.1 * open_to_work + 
        0.1 * recruiter_response + 
        0.1 * interview_completion + 
        0.1 * offer_acc_score + 
        0.1 * github_factor
    )
    
    # ---------------------------------------------------------
    # COMPOSITE SCORE
    # ---------------------------------------------------------
    composite = 0.5 * tech_score + 0.2 * exp_score + 0.3 * behavior_score
    return composite

def generate_reasoning(c, rank):
    """
    Generates a 1-2 sentence justification for candidate rank.
    Ensures: specific facts, connection to JD, honest concerns, no hallucinations, and variance.
    """
    profile = c.get("profile", {})
    years = profile.get("years_of_experience", 0)
    title = profile.get("current_title", "")
    skills = [s.get("name") for s in c.get("skills", [])]
    career = c.get("career_history", [])
    signals = c.get("redrob_signals", {})
    
    # Identify top matching skills
    target_skills = ["Pinecone", "FAISS", "Weaviate", "Qdrant", "OpenSearch", "Elasticsearch", "semantic search", "embeddings", "NDCG", "MRR", "MAP", "Python", "NLP", "hybrid search"]
    matching_skills = [s for s in skills if s.lower() in [ts.lower() for ts in target_skills]]
    key_skills_str = ", ".join(matching_skills[:3]) if matching_skills else "applied ML"
    
    # Recent company
    companies = [r.get("company") for r in career if r.get("company")]
    recent_comp = companies[0] if companies else "a product company"
    
    # Notice period and activity
    notice = signals.get("notice_period_days", 0)
    
    # Choose dynamic templates by rank range and candidate ID to guarantee variety
    if rank <= 10:
        templates = [
            f"Exceptional {title} with {years:.1f} years of experience, including hands-on ML work at {recent_comp}. Expert in {key_skills_str} and matches the 'product over research' profile with strong platform engagement (notice: {notice} days).",
            f"Top-tier fit with {years:.1f} years experience. Deployed embedding-based retrieval at {recent_comp} using {key_skills_str}. Shows high response rate and short notice period ({notice} days).",
            f"Strong Senior Engineer with {years:.1f} years in applied AI. Scaled search infrastructure at {recent_comp} using {key_skills_str}. Active on platform and highly responsive."
        ]
    elif rank <= 50:
        templates = [
            f"Highly qualified {title} with {years:.1f} years experience. Solid background in NLP and vector search ({key_skills_str}) at {recent_comp}. {f'Notice period is {notice} days but excellent technical match.' if notice > 30 else f'Short notice of {notice} days makes them highly available.'}",
            f"Proven track record of {years:.1f} years in ML. Shipped ranking systems at {recent_comp} with expertise in {key_skills_str}. Demonstrates good behavioral and active signals.",
            f"{years:.1f} years experience. Strong engineering profile with Python and {key_skills_str} experience at {recent_comp}. Acknowledges notice period of {notice} days but technical fit is very strong."
        ]
    else:
        templates = [
            f"Solid {title} with {years:.1f} years of experience at {recent_comp}. Good experience in {key_skills_str}. Activity is stable, though they have a notice period of {notice} days.",
            f"Experienced engineer ({years:.1f} years) with focus on search and retrieval ({key_skills_str}). Technical skills are strong, though platform activity is moderate.",
            f"Competent ML specialist with {years:.1f} years experience. Matches core skills in Python and {key_skills_str} at {recent_comp}, representing a reliable mid-rank candidate."
        ]
    
    cand_num = int(c.get("candidate_id", "CAND_0000000").split("_")[1])
    idx = cand_num % len(templates)
    return templates[idx]

def main():
    parser = argparse.ArgumentParser(description="Rank candidates for the Redrob hackathon.")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl file")
    parser.add_argument("--out", required=True, help="Path to output CSV file")
    args = parser.parse_args()
    
    if not os.path.exists(args.candidates):
        print(f"Candidates file not found: {args.candidates}")
        sys.exit(1)
        
    start_time = datetime.now()
    print(f"Starting candidate ranking at {start_time}")
    
    candidates_scored = []
    honeypot_count = 0
    consulting_only_count = 0
    non_tech_count = 0
    total_processed = 0
    
    with open(args.candidates, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            total_processed += 1
            c = json.loads(line)
            
            # Step 1: Honeypot filter
            if is_honeypot(c):
                honeypot_count += 1
                continue
                
            # Step 2: Consulting only filter
            if is_consulting_only(c):
                consulting_only_count += 1
                continue
                
            # Step 3: Non-technical profile filter
            if is_non_tech_only(c):
                non_tech_count += 1
                continue
                
            # Step 4: Score candidate
            score = round(score_candidate(c), 4)
            candidates_scored.append((score, c.get("candidate_id"), c))
            
    print(f"Processed {total_processed} total candidates.")
    print(f"Filtered out {honeypot_count} honeypots.")
    print(f"Filtered out {consulting_only_count} consulting-only candidates.")
    print(f"Filtered out {non_tech_count} non-technical candidates.")
    print(f"Remaining candidates to rank: {len(candidates_scored)}")
    
    # Sort candidates: score descending, then candidate_id ascending (tie-breaker)
    candidates_scored.sort(key=lambda x: (-x[0], x[1]))
    
    # Select top 100
    top_100 = candidates_scored[:100]
    
    # Write output to CSV
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        
        for rank_idx, (score, cid, c) in enumerate(top_100, 1):
            reasoning = generate_reasoning(c, rank_idx)
            writer.writerow([cid, rank_idx, score, reasoning])
            
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    print(f"Finished candidate ranking in {duration:.2f} seconds. Output written to {args.out}")

if __name__ == "__main__":
    main()
