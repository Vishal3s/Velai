import os
import re
from typing import List, Tuple
from pypdf import PdfReader
import docx

COMMON_SKILLS = [
    "Python", "FastAPI", "Flask", "Django", "JavaScript", "TypeScript", "React", "Vue", "Angular",
    "Node.js", "Express", "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Docker", "Kubernetes",
    "AWS", "GCP", "Azure", "Git", "CI/CD", "REST API", "GraphQL", "Machine Learning", "Deep Learning",
    "NLP", "PyTorch", "TensorFlow", "Pandas", "NumPy", "Scikit-Learn", "HTML", "CSS", "Tailwind"
]


def extract_text_from_file(filepath: str) -> str:
    """Extract raw text from PDF, DOCX, or text files."""
    ext = os.path.splitext(filepath)[1].lower()
    text = ""
    try:
        if ext == ".pdf":
            reader = PdfReader(filepath)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        elif ext in [".docx", ".doc"]:
            doc = docx.Document(filepath)
            for para in doc.paragraphs:
                text += para.text + "\n"
        else:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
    except Exception as e:
        text = f"Error extracting text from {os.path.basename(filepath)}: {e}"
    
    return text.strip()


def parse_skills_heuristic(text: str) -> List[str]:
    """Basic keyword matching heuristic for skills extraction."""
    found_skills = []
    text_lower = text.lower()
    for skill in COMMON_SKILLS:
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text_lower):
            found_skills.append(skill)
    return found_skills
