from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from app.config import Settings
from app.ml.model_loader import ModelArtifactError
from app.resume_processing.pdf_extractor import (
    MAX_UPLOAD_BYTES,
    EmptyPDFError,
    PDFProcessingError,
    PDFTooLargeError,
)
from app.schemas.resume import ResumeAnalysisResponse
from app.schemas.ats import ATSCheckResponse
from app.services.ats_service import analyze_ats_resume
from app.services.resume_service import analyze_resume as analyze_resume_service

router = APIRouter(tags=["resume analysis"])


@router.post("/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    file: Annotated[UploadFile, File(description="PDF resume, up to 5 MB")],
) -> ResumeAnalysisResponse:
    return await analyze_uploaded_resume(file)


async def analyze_uploaded_resume(file: UploadFile) -> ResumeAnalysisResponse:
    pdf_content = await _read_pdf_upload(file)
    try:
        result = await run_in_threadpool(
            analyze_resume_service,
            file.filename,
            pdf_content,
        )
        return ResumeAnalysisResponse(**result)
    except PDFTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except EmptyPDFError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PDFProcessingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (FileNotFoundError, ModelArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


async def analyze_ats_uploaded_resume(
    file: UploadFile,
    settings: Settings,
) -> ATSCheckResponse:
    pdf_content = await _read_pdf_upload(file)
    try:
        return await run_in_threadpool(
            analyze_ats_resume,
            file.filename,
            pdf_content,
            settings,
        )
    except EmptyPDFError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PDFProcessingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


async def _read_pdf_upload(file: UploadFile) -> bytes:
    try:
        if file.size is not None and file.size > MAX_UPLOAD_BYTES:
            raise PDFTooLargeError("PDF exceeds the 5 MB upload limit.")
        pdf_content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(pdf_content) > MAX_UPLOAD_BYTES:
            raise PDFTooLargeError("PDF exceeds the 5 MB upload limit.")
        return pdf_content
    except PDFTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    finally:
        await file.close()
