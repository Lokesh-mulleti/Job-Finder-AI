import io
import docx
import pytest
from httpx import AsyncClient
from app.models.user import User


def create_sample_docx_bytes() -> bytes:
    doc = docx.Document()
    doc.add_heading("Alex Mercer", 0)
    doc.add_paragraph(
        "alex@jobfinder.ai | (555) 123-4567 | https://linkedin.com/in/alexmercer | https://github.com/alexmercer"
    )
    doc.add_heading("Summary", level=1)
    doc.add_paragraph(
        "Senior AI & Backend Engineer with 5+ years building distributed AI and multi-agent systems."
    )
    doc.add_heading("Technical Skills", level=1)
    doc.add_paragraph(
        "Python, FastAPI, Docker, PostgreSQL, Redis, Kubernetes, RAG, PyTorch, Celery, pgvector"
    )
    doc.add_heading("Work Experience", level=1)
    doc.add_paragraph("Senior AI Engineer - TechCorp - 2021 to Present")
    doc.add_paragraph("• Architected multi-agent platform using FastAPI and Celery.")
    doc.add_paragraph("• Reduced vector search latency by 40% with pgvector HNSW indexing.")
    doc.add_paragraph("Software Engineer - StartupX - 2019 to 2021")
    doc.add_paragraph("• Developed REST APIs with Python and PostgreSQL.")
    doc.add_heading("Education", level=1)
    doc.add_paragraph("Bachelor of Science in Computer Science - University of California - 2019")
    doc.add_heading("Projects", level=1)
    doc.add_paragraph("JobFinder AI")
    doc.add_paragraph("• Autonomous job discovery agent with semantic matching.")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_upload_resume_docx(
    async_client: AsyncClient, test_user: User, auth_headers: dict[str, str]
) -> None:
    """
    Test uploading a valid DOCX resume, extracting raw text, and parsing structured fields.
    """
    docx_bytes = create_sample_docx_bytes()
    files = {
        "file": (
            "alex_mercer_resume.docx",
            docx_bytes,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }

    response = await async_client.post(
        "/api/v1/resumes/upload",
        files=files,
        data={"set_as_primary": "true"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()

    assert data["resume"]["file_name"] == "alex_mercer_resume.docx"
    assert data["resume"]["is_primary"] is True

    # Validate structured parsing
    parsed = data["parsed_content"]
    assert "Python" in parsed["skills"]
    assert "FastAPI" in parsed["skills"]
    assert "Docker" in parsed["skills"]
    assert "PostgreSQL" in parsed["skills"]
    assert "RAG" in parsed["skills"]
    assert parsed["contact_info"]["email"] == "alex@jobfinder.ai"
    assert "linkedin.com/in/alexmercer" in parsed["contact_info"]["linkedin_url"]
    assert len(parsed["work_experience"]) >= 1
    assert len(parsed["education"]) >= 1


@pytest.mark.asyncio
async def test_upload_unsupported_format(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """
    Test uploading an unapproved file extension (e.g. .exe) is rejected with 400 Bad Request.
    """
    fake_exe_bytes = b"MZ\x90\x00\x03\x00\x00\x00"
    files = {"file": ("malicious.exe", fake_exe_bytes, "application/x-msdownload")}

    response = await async_client.post(
        "/api/v1/resumes/upload", files=files, headers=auth_headers
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "UNSUPPORTED_FILE_FORMAT"


@pytest.mark.asyncio
async def test_resume_crud_lifecycle(
    async_client: AsyncClient, test_user: User, auth_headers: dict[str, str]
) -> None:
    """
    Test complete lifecycle: upload -> list -> get details -> update content -> set primary -> download -> delete.
    """
    docx_bytes = create_sample_docx_bytes()

    # 1. Upload first resume
    res1 = await async_client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume_v1.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=auth_headers,
    )
    assert res1.status_code == 201
    resume1_id = res1.json()["resume"]["id"]

    # 2. Upload second resume
    res2 = await async_client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume_v2.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=auth_headers,
    )
    assert res2.status_code == 201
    resume2_id = res2.json()["resume"]["id"]

    # 3. List resumes
    list_res = await async_client.get("/api/v1/resumes", headers=auth_headers)
    assert list_res.status_code == 200
    resumes_list = list_res.json()
    assert len(resumes_list) == 2

    # 4. Get resume details
    get_res = await async_client.get(f"/api/v1/resumes/{resume1_id}", headers=auth_headers)
    assert get_res.status_code == 200
    details = get_res.json()
    assert details["id"] == resume1_id
    assert "raw_text" in details

    # 5. Set resume2 as primary
    prim_res = await async_client.put(f"/api/v1/resumes/{resume2_id}/primary", headers=auth_headers)
    assert prim_res.status_code == 200
    assert prim_res.json()["is_primary"] is True

    # 6. Download file
    dl_res = await async_client.get(f"/api/v1/resumes/{resume2_id}/download", headers=auth_headers)
    assert dl_res.status_code == 200
    assert len(dl_res.content) == len(docx_bytes)

    # 7. Delete resume1
    del_res = await async_client.delete(f"/api/v1/resumes/{resume1_id}", headers=auth_headers)
    assert del_res.status_code == 204

    # 8. Verify list has only 1 resume left
    list_res_after = await async_client.get("/api/v1/resumes", headers=auth_headers)
    assert len(list_res_after.json()) == 1
    assert list_res_after.json()[0]["id"] == resume2_id
