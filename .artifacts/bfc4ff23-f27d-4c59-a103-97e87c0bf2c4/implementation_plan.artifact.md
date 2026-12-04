# Implementation Plan - Multi-Microservice Document Processing Platform

A Docker Compose-orchestrated microservices architecture consisting of a central dashboard and three specialized document processing microservices with stateless execution and automatic file cleanup.

## User Review Required

> [!IMPORTANT]
> - **LibreOffice Dependency**: Microservices 2 and 3 require LibreOffice in their Docker containers to accurately convert Word (`.docx`, `.doc`) and PowerPoint (`.pptx`, `.ppt`) documents into PDF format.
> - **Ports Allocation**:
>   - Dashboard / Main Index: Port `8000`
>   - PDF Merger Service: Port `8001`
>   - Document Converter Service: Port `8002`
>   - Universal Merger Service: Port `8003`

## Proposed Changes

### Root & Docker Orchestration
- [NEW] `docker-compose.yml`: Orchestrates all 4 services (Dashboard, PDF Merger, Doc Converter, Universal Merger).
- [NEW] `README.md`: Updated instructions on how to run and use the microservices platform.

### Dashboard (`/dashboard`)
- [NEW] `dashboard/index.html`: Central UI listing all microservices, monitoring their active/inactive status via health checks, and providing interactive testing interfaces.
- [NEW] `dashboard/Dockerfile` & `nginx` or lightweight static/python server to serve the dashboard on port 8000.

### PDF Merger Service (`/pdf-merger-service`)
- [NEW] `pdf-merger-service/Dockerfile`: Python environment with FastAPI and `pypdf`.
- [NEW] `pdf-merger-service/requirements.txt`: FastAPI, uvicorn, pypdf, python-multipart.
- [NEW] `pdf-merger-service/app/main.py`: Endpoint to accept multiple PDF files, merge them in-memory/temp storage, return the merged PDF for download, and clean up temporary files.

### Document Converter Service (`/doc-converter-service`)
- [NEW] `doc-converter-service/Dockerfile`: Python + LibreOffice headless environment.
- [NEW] `doc-converter-service/requirements.txt`: FastAPI, uvicorn, python-multipart.
- [NEW] `doc-converter-service/app/main.py`: Endpoint to convert `.docx`/`.pptx` to `.pdf` using LibreOffice, return the PDF, and clean up.

### Universal Merger Service (`/universal-merger-service`)
- [NEW] `universal-merger-service/Dockerfile`: Python + LibreOffice + `pypdf`.
- [NEW] `universal-merger-service/requirements.txt`: FastAPI, uvicorn, pypdf, python-multipart.
- [NEW] `universal-merger-service/app/main.py`: Accepts mixed files (Word + PPT + PDF), converts Word/PPT to PDF, merges all into a single PDF, returns for download, and cleans up.

## Verification Plan

### Automated / Container Tests
- Run `docker-compose up --build` to verify all containers build and start successfully.
- Check health endpoints for all microservices (`/health`).
- Verify dashboard correctly displays active status of each microservice.

### Manual Verification
- Access `http://localhost:8000` in browser.
- Test PDF bulk merging.
- Test Word/PPT to PDF conversion.
- Test universal merging (Word + PPT + PDF -> single PDF).
- Verify files are downloaded directly and no files are left inside container storage.
