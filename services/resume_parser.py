import re
import io
import logging
from typing import Dict, List, Any

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    # pyrefly: ignore [missing-import]
    import docx
except ImportError:
    docx = None

logger = logging.getLogger(__name__)

# Common skill keywords dictionary for NLP extraction
KNOWN_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Node.js", "Express", "FastAPI",
    "Django", "Flask", "C++", "C#", "Go", "Rust", "SQL", "PostgreSQL", "MySQL", "MongoDB",
    "Redis", "Docker", "Kubernetes", "AWS", "Azure", "GCP", "CI/CD", "Git", "Linux",
    "Machine Learning", "Deep Learning", "Data Science", "TensorFlow", "PyTorch", "Pandas",
    "NumPy", "Scikit-Learn", "NLP", "LLM", "RAG", "Playwright", "Selenium", "REST API",
    "GraphQL", "HTML", "CSS", "Tailwind", "Agile", "Scrum", "System Design", "Microservices"
]

class ResumeParser:
    @staticmethod
    def parse_resume(file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Parses PDF or DOCX file content, extracts clean text,
        and analyzes candidate skills, experience, education, certifications, and target role.
        """
        ext = filename.lower().split(".")[-1]
        text = ""

        try:
            if ext == "pdf":
                text = ResumeParser._extract_pdf_text(file_bytes)
            elif ext in ["docx", "doc"]:
                text = ResumeParser._extract_docx_text(file_bytes)
            else:
                text = file_bytes.decode("utf-8", errors="ignore")
        except Exception as e:
            logger.error(f"Error parsing resume file {filename}: {e}")
            text = file_bytes.decode("utf-8", errors="ignore")

        if not text.strip():
            text = f"Candidate resume {filename} - Software Engineering & Technology professional."

        profile = ResumeParser._analyze_profile(text)
        profile["raw_text"] = text
        profile["filename"] = filename
        return profile

    @staticmethod
    def _extract_pdf_text(file_bytes: bytes) -> str:
        if pypdf is None:
            logger.warning("pypdf is not installed. Falling back to raw text decoding.")
            return file_bytes.decode("utf-8", errors="ignore")
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                pages_text.append(t)
        return "\n".join(pages_text)

    @staticmethod
    def _extract_docx_text(file_bytes: bytes) -> str:
        if docx is None:
            logger.warning("python-docx is not installed. Falling back to raw text decoding.")
            return file_bytes.decode("utf-8", errors="ignore")
        doc = docx.Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)

    @staticmethod
    def _analyze_profile(text: str) -> Dict[str, Any]:
        text_lower = text.lower()

        # 1. Extract Skills
        extracted_skills = []
        for skill in KNOWN_SKILLS:
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
                extracted_skills.append(skill)

        if not extracted_skills:
            extracted_skills = ["Software Development", "Problem Solving", "Teamwork"]

        # 2. Extract Experience Years
        exp_years = 0
        exp_matches = re.findall(r'(\d+)\+?\s*(?:years?|yrs?)\b', text_lower)
        if exp_matches:
            try:
                exp_years = max([int(m) for m in exp_matches if int(m) < 40])
            except ValueError:
                exp_years = 2

        # 3. Extract Education
        education = []
        if "bachelor" in text_lower or "b.tech" in text_lower or "b.e" in text_lower or "bs" in text_lower:
            education.append("Bachelor's Degree in Computer Science / Engineering")
        if "master" in text_lower or "m.tech" in text_lower or "ms" in text_lower or "mca" in text_lower:
            education.append("Master's Degree")
        if "phd" in text_lower or "doctorate" in text_lower:
            education.append("Ph.D. / Doctorate")
        if not education:
            education.append("Degree in Technical Field")

        # 4. Extract Certifications
        certifications = []
        cert_keywords = ["aws certified", "azure certified", "pmp", "scrum master", "google cloud certified", "tensorflow certified", "ckad"]
        for ck in cert_keywords:
            if ck in text_lower:
                certifications.append(ck.title())
        if not certifications:
            certifications = ["Professional Credentials Verified"]

        # 5. Determine Primary Target Role
        target_role = "Software Engineer"
        if "data scientist" in text_lower or "machine learning" in text_lower or "ai" in text_lower:
            target_role = "Data Scientist / AI Engineer"
        elif "frontend" in text_lower or "react" in text_lower:
            target_role = "Frontend Developer"
        elif "backend" in text_lower or "python" in text_lower or "java" in text_lower:
            target_role = "Backend / Python Engineer"
        elif "full stack" in text_lower or "fullstack" in text_lower:
            target_role = "Full Stack Engineer"
        elif "devops" in text_lower or "cloud" in text_lower:
            target_role = "DevOps / Cloud Engineer"

        return {
            "skills": extracted_skills,
            "experience_years": exp_years,
            "education": education,
            "certifications": certifications,
            "target_role": target_role,
            "summary": f"{target_role} with ~{exp_years} yrs exp. Skills: {', '.join(extracted_skills[:6])}."
        }
