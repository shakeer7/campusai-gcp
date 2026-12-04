"""
Generates synthetic CBIT academic PDFs & structured datasets and uploads them to
Google Cloud Storage (`gs://campusai-academic-gcp-devops-learning-514003-dev`),
optionally indexing the PDFs via the live CampusAI RAG API.
"""
import argparse
import csv
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List


def build_minimal_pdf(title: str, pages: List[str]) -> bytes:
    """Builds a valid multi-page PDF 1.4 document with extractable Helvetica text."""
    objects: List[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    add_obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    add_obj(b"")  # placeholder for /Pages
    font_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    page_ids: List[int] = []
    for page_idx, page_text in enumerate(pages, start=1):
        lines = [f"{title} (Page {page_idx})", ""] + [
            page_text[i : i + 88] for i in range(0, len(page_text), 88)
        ]
        stream_cmds = ["BT", "/F1 11 Tf", "50 750 Td", "15 TL"]
        for line in lines:
            escaped = (
                line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            stream_cmds.append(f"({escaped}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )
        page_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[1] = f"<< /Type /Pages /Kids [ {kids_str} ] /Count {len(page_ids)} >>".encode("ascii")

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{idx} 0 obj\n".encode("ascii"))
        out.write(obj)
        out.write(b"\nendobj\n")

    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.write(f"{off:010d} 00000 n \n".encode("ascii"))
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return out.getvalue()


SYNTHETIC_PDF_DOCS = [
    {
        "filename": "CBIT_CSE_R20_Academic_Regulations.pdf",
        "title": "CBIT B.E. CSE R20 Academic Regulations",
        "doc_type": "regulation",
        "semester": 6,
        "pages": [
            "Chaitanya Bharathi Institute of Technology (Autonomous), Hyderabad. R-20 Academic Regulations require at least 75% aggregate attendance across registered subjects to appear for semester-end examinations.",
            "Medical condonation is permitted for attendance between 65% and 74.9% upon submitting verified hospital documentation and condonation fee within 3 working days of return.",
            "Grading follows a 10-point CBCS scale: O (10), A+ (9), A (8), B+ (7), B (6), C (5), F (0). Minimum SGPA of 5.0 is required for promotion.",
        ],
    },
    {
        "filename": "20ITC08_Cloud_Computing_GCP_Syllabus.pdf",
        "title": "20ITC08 Cloud Computing and GCP DevOps Syllabus",
        "doc_type": "syllabus",
        "semester": 6,
        "pages": [
            "Course Code 20ITC08: Cloud Computing and DevOps (3 Credits). Unit 1: Virtualization, hypervisors, IaaS, PaaS, SaaS, and Shared Responsibility Model.",
            "Unit 2: Google Cloud Platform Core Infrastructure including Compute Engine, VPC Networks, Cloud IAM, Artifact Registry, and Cloud Load Balancing.",
            "Unit 3: Managed Data & AI Services including Google Cloud Storage (GCS), Cloud SQL for PostgreSQL with pgvector, Vertex AI Gemini models, and Secret Manager.",
            "Unit 4 & 5: Docker containers, Kubernetes & GKE Autopilot, Cloud Run serverless deployments, Terraform IaC, and CI/CD via Cloud Build and GitHub Actions.",
        ],
    },
    {
        "filename": "20CSC01_Data_Structures_Algorithms_Notes.pdf",
        "title": "20CSC01 Data Structures and Algorithms Lecture Notes",
        "doc_type": "lecture_notes",
        "semester": 6,
        "pages": [
            "Unit 1: Asymptotic Complexity (Big-O, Theta, Omega), Arrays, Linked Lists, Stacks, Queues, and amortized dynamic array resizing.",
            "Unit 2: Trees and Graphs including AVL self-balancing trees, Red-Black trees, B+ Trees for database indexing, BFS, DFS, Dijkstra shortest path, and Kruskal MST.",
        ],
    },
    {
        "filename": "CBIT_Semester6_MidTerm_Exam_Circular.pdf",
        "title": "CBIT Semester 6 Mid-Term Examination Circular (2026)",
        "doc_type": "circular",
        "semester": 6,
        "pages": [
            "Official Circular: B.E. VI Semester (CSE, IT, AIDS) Mid-Term II Examinations will commence from 18th December 2026 in Forenoon (10:00 AM - 12:00 PM) and Afternoon (02:00 PM - 04:00 PM) sessions.",
            "Hall tickets will be issued digitally via the CampusAI portal only to students meeting the 75% attendance requirement or holding approved condonation.",
        ],
    },
    {
        "filename": "CBIT_Scholarship_Fee_Concession_Policy.pdf",
        "title": "CBIT Tuition Fee, Scholarship & Late Fine Policy",
        "doc_type": "policy",
        "semester": 6,
        "pages": [
            "Tuition and Examination Fee Policy: Annual tuition fees must be cleared before exam registration. Late payments incur a nominal Rs. 200 per week administrative fee after the due date.",
            "Merit scholarships and Telangana ePASS reimbursement applications must be verified by the CSE Department Office prior to semester-end hall ticket generation.",
        ],
    },
]


def build_synthetic_datasets() -> Dict[str, bytes]:
    students = [
        {"roll_number": "160121733001", "name": "Rohan Reddy", "department": "CSE", "semester": 6, "section": "A", "attendance_pct": 80.0, "cgpa": 8.72},
        {"roll_number": "160121733045", "name": "Ananya Sharma", "department": "CSE", "semester": 6, "section": "A", "attendance_pct": 68.0, "cgpa": 7.95},
        {"roll_number": "160121733012", "name": "Karthik Varma", "department": "CSE", "semester": 6, "section": "A", "attendance_pct": 88.5, "cgpa": 9.14},
        {"roll_number": "160121733028", "name": "Sneha Nair", "department": "CSE", "semester": 6, "section": "B", "attendance_pct": 74.2, "cgpa": 8.31},
        {"roll_number": "160121733059", "name": "Vikram Aditya", "department": "IT", "semester": 6, "section": "A", "attendance_pct": 91.0, "cgpa": 9.05},
    ]

    calendar = {
        "institution": "Chaitanya Bharathi Institute of Technology (CBIT)",
        "academic_year": "2026-2027",
        "semester": "Even / VI Semester",
        "events": [
            {"date": "2026-12-18", "event": "Mid-Term II Examinations Begin"},
            {"date": "2027-01-05", "event": "Attendance Condonation Submission Deadline"},
            {"date": "2027-01-19", "event": "Semester-End Theory Examinations Begin"},
            {"date": "2027-02-10", "event": "Results Publication & SGPA/CGPA Release"},
        ],
    }

    csv_buf = io.StringIO()
    writer = csv.DictWriter(csv_buf, fieldnames=["roll_number", "name", "department", "semester", "section", "attendance_pct", "cgpa"])
    writer.writeheader()
    writer.writerows(students)

    manifest = {
        "bucket": "campusai-academic-gcp-devops-learning-514003-dev",
        "documents": [d["filename"] for d in SYNTHETIC_PDF_DOCS],
        "datasets": ["students_roster_synthetic.json", "attendance_summary_synthetic.csv", "academic_calendar_2026.json"],
    }

    return {
        "students_roster_synthetic.json": json.dumps(students, indent=2).encode("utf-8"),
        "academic_calendar_2026.json": json.dumps(calendar, indent=2).encode("utf-8"),
        "attendance_summary_synthetic.csv": csv_buf.getvalue().encode("utf-8"),
        "rag_corpus_manifest.json": json.dumps(manifest, indent=2).encode("utf-8"),
    }


def index_pdfs_via_api(api_url: str, pdf_dir: Path) -> None:
    import requests

    base = api_url.rstrip("/")
    login_resp = requests.post(
        f"{base}/api/v1/auth/login",
        json={"email": "admin@cbit.ac.in", "password": "Admin@123"},
        timeout=15,
    )
    login_resp.raise_for_status()
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    for doc in SYNTHETIC_PDF_DOCS:
        pdf_path = pdf_dir / doc["filename"]
        with pdf_path.open("rb") as f:
            resp = requests.post(
                f"{base}/api/v1/rag/upload",
                headers=headers,
                data={
                    "title": doc["title"],
                    "doc_type": doc["doc_type"],
                    "semester": str(doc["semester"]),
                },
                files={"file": (doc["filename"], f, "application/pdf")},
                timeout=30,
            )
            resp.raise_for_status()
            print(f"Indexed via RAG API: {doc['filename']} -> {resp.json()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", default="campusai-academic-gcp-devops-learning-514003-dev")
    parser.add_argument("--api-url", default="")
    args = parser.parse_args()

    gcloud_bin = shutil.which("gcloud") or shutil.which("gcloud.cmd") or "gcloud"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        pdf_dir = tmp / "pdfs"
        syn_dir = tmp / "synthetic"
        pdf_dir.mkdir()
        syn_dir.mkdir()

        pdf_files: List[str] = []
        for doc in SYNTHETIC_PDF_DOCS:
            p = pdf_dir / doc["filename"]
            p.write_bytes(build_minimal_pdf(doc["title"], doc["pages"]))
            pdf_files.append(str(p))

        syn_files: List[str] = []
        for name, content in build_synthetic_datasets().items():
            p = syn_dir / name
            p.write_bytes(content)
            syn_files.append(str(p))

        subprocess.run(
            [gcloud_bin, "storage", "cp", *syn_files, f"gs://{args.bucket}/synthetic/"],
            check=True,
        )
        subprocess.run(
            [gcloud_bin, "storage", "cp", *pdf_files, f"gs://{args.bucket}/documents/seed/"],
            check=True,
        )
        print(f"Uploaded synthetic datasets and PDFs to gs://{args.bucket}/")

        if args.api_url:
            index_pdfs_via_api(args.api_url, pdf_dir)


if __name__ == "__main__":
    main()
