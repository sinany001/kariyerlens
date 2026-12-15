from datetime import date

from app.services.cv_parser import estimate_experience_months, parse_cv, split_sections
from app.services.job_parser import parse_job
from app.services.skills import find_skills
from app.services.text_utils import detect_language, fold

from .conftest import SAMPLES


def test_fold_handles_turkish_letters():
    assert fold("İngilizce ÇALIŞMA Öğrenmesi") == "ingilizce calisma ogrenmesi"
    assert fold("JavaScript I") == "javascript i"


def test_language_detection():
    assert detect_language((SAMPLES / "cv_tr_ayse.txt").read_text()) == "tr"
    assert detect_language((SAMPLES / "cv_en_mehmet.txt").read_text()) == "en"


def test_skill_aliases_are_bilingual_and_precise():
    tr = find_skills("Makine öğrenmesi ve veri analizi projelerinde Python'da çalıştım.")
    assert {"machine_learning", "data_analysis", "python"} <= tr.keys()
    en = find_skills("JavaScript, C++ and C# developer")
    assert {"javascript", "cpp", "csharp"} <= en.keys()
    assert "java" not in en  # 'JavaScript' must not count as Java
    assert "c" not in en


def test_ambiguous_aliases_need_list_context():
    assert "go" not in find_skills("I will go to the office")
    assert "go" in find_skills("Languages: Python, Go, Rust")


def test_sections_tr_and_en():
    secs = split_sections("Eğitim\nX Üniversitesi\nProjeler\nBir proje\nSkills\nPython")
    assert {"education", "projects", "skills"} <= secs.keys()


def test_experience_months_merges_overlaps():
    text = "Intern 06/2024 - 08/2024\nPart-time 07/2024 - 09/2024\nStajyer Ocak 2025 - Mart 2025"
    assert estimate_experience_months(text, today=date(2026, 1, 1)) == 4 + 3


def test_cv_evidence_levels():
    cv = parse_cv((SAMPLES / "cv_tr_ayse.txt").read_text())
    assert cv["skills"]["react"]["evidence"] == "demonstrated"   # used during internship
    assert cv["skills"]["sql"]["evidence"] == "listed"           # only in the skills list
    assert cv["skills"]["english"]["evidence"] == "supported"    # languages section
    assert cv["education"]["fields"] == ["computing"]
    assert cv["education"]["gpa"] == {"value": 3.21, "scale": 4.0}
    assert "github.com/aysedemir" in cv["contact"]["links"]


def test_job_required_vs_preferred():
    job = parse_job((SAMPLES / "job_en_frontend_intern.txt").read_text())
    assert {"javascript", "react", "html_css", "git"} <= job["required_skills"].keys()
    assert {"typescript", "testing", "ui_ux"} <= job["preferred_skills"].keys()
    tr = parse_job((SAMPLES / "job_tr_data_intern.txt").read_text())
    assert tr["language"] == "tr"
    assert "pytorch" in tr["preferred_skills"] and "python" in tr["required_skills"]


def test_inline_preferred_cue_and_years():
    job = parse_job("Requirements:\n- 2+ years of Python\n- Docker is a plus\n- Kubernetes bilgisi tercih sebebidir")
    assert job["min_years"] == 2
    assert "python" in job["required_skills"]
    assert {"docker", "kubernetes"} <= job["preferred_skills"].keys()


def test_cv_quality_metrics_count_turkish_percentages():
    q = parse_cv((SAMPLES / "cv_tr_ayse.txt").read_text())["quality"]
    assert q["bullet_count"] == 5          # title lines like "Yazılım Stajyeri — ABC, 07/2025 - 09/2025" are not bullets
    assert q["quantified_bullets"] == 3    # "%25", "300+", "4 yeni ekran"; dates don't count


def test_pdf_and_docx_extraction(tmp_path):
    import io
    from docx import Document
    from app.services.document import extract_text

    doc = Document()
    for line in (SAMPLES / "cv_en_mehmet.txt").read_text().splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    assert "Library Management System" in extract_text("cv.docx", buf.getvalue())

    pdf = SAMPLES / "cv_tr_ayse.pdf"
    if pdf.exists():
        assert "Bilgisayar" in extract_text("cv.pdf", pdf.read_bytes())


def test_links_plurals_and_single_letter_languages():
    assert "git" not in find_skills("github.com/mehmet | linkedin.com/in/mehmet | mehmet@git.com")
    assert "rest_api" in find_skills("Integrated REST APIs and microservices")
    assert "microservices" in find_skills("Integrated REST APIs and microservices")
    assert "r" in find_skills("Python, R, SQL")
    assert "r" not in find_skills("R&D department")
    assert "dotnet" in find_skills("ASP.NET Core developer")   # a dotted name is not a link
