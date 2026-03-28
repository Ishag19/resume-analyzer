import PyPDF2

def analyze_resume(file):
    try:
        text = ""

        pdf = PyPDF2.PdfReader(file)

        for page in pdf.pages:
            text += page.extract_text() or ""

        text = text.lower()

        # -------- SKILLS --------
        skills = [
            "python", "java", "c++", "html", "css",
            "javascript", "flask", "sql", "machine learning"
        ]

        found_skills = [skill for skill in skills if skill in text]

        score = len(found_skills) * 10

        # -------- JOB MATCHING --------
        job_map = {
            "python": "Backend Developer",
            "flask": "Web Developer",
            "html": "Frontend Developer",
            "css": "Frontend Developer",
            "javascript": "Frontend Developer",
            "sql": "Data Analyst",
            "machine learning": "ML Engineer",
            "java": "Software Engineer",
            "c++": "Software Engineer"
        }

        matched_jobs = list(set([job_map[s] for s in found_skills if s in job_map]))

        # -------- SUGGESTIONS (FIXED LOGIC) --------
        suggestions = []

        if len(found_skills) < 3:
            suggestions.append("Add more technical skills")

        if "projects" not in text:
            suggestions.append("Add projects section")

        if "experience" not in text:
            suggestions.append("Add experience section")

        # ✅ IF GOOD RESUME
        if score >= 80:
            suggestions = ["Great resume! Keep it up 🚀"]

        # fallback
        if not suggestions:
            suggestions.append("Improve formatting and add more details")

        return {
            "score": min(score, 100),
            "skills": found_skills,
            "jobs": matched_jobs,
            "suggestions": suggestions
        }

    except Exception as e:
        print("ERROR:", e)

        return {
            "score": 0,
            "skills": [],
            "jobs": [],
            "suggestions": ["Error analyzing resume"]
        }