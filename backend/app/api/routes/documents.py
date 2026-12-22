"""Document QA routes: thin HTTP handlers over the document/QA services.

Sync handlers run in FastAPI's threadpool so blocking extraction/parsing
work never stalls the event loop.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import get_document_service, get_folder_service, get_qa_service
from app.dto.common import ErrorResponse
from app.dto.documents import (
    AskRequest,
    AskResponse,
    DocumentListResponse,
    DocumentPreviewResponse,
    DocumentResponse,
    DocumentUpdateRequest,
    FolderCreateRequest,
    FolderListResponse,
    FolderResponse,
    FolderUpdateRequest,
    QueryListResponse,
)
from app.services.document_service import DocumentService
from app.services.folder_service import FolderService
from app.services.qa_service import QaService
from app.transformers.document_transformer import (
    to_ask_response,
    to_document_list_response,
    to_document_response,
    to_folder_list_response,
    to_folder_response,
    to_preview_response,
    to_query_list_response,
)

router = APIRouter(tags=["documents"])


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=201,
    operation_id="uploadDocument",
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def upload_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    file: Annotated[UploadFile, File()],
) -> DocumentResponse:
    data = file.file.read()
    summary = service.create_document(
        filename=file.filename or "upload",
        content_type=file.content_type,
        data=data,
    )
    return to_document_response(summary)


@router.get(
    "/documents",
    response_model=DocumentListResponse,
    operation_id="listDocuments",
    responses={500: {"model": ErrorResponse}},
)
def list_documents(
    service: Annotated[DocumentService, Depends(get_document_service)],
    q: Annotated[str | None, Query(description="Filename search text")] = None,
    category: Annotated[str | None, Query(description="Exact category filter")] = None,
    folder_id: Annotated[str | None, Query(description="Folder filter")] = None,
) -> DocumentListResponse:
    return to_document_list_response(
        service.list_documents(query=q, category=category, folder_id=folder_id)
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    operation_id="getDocument",
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
) -> DocumentResponse:
    return to_document_response(service.get_summary(document_id))


@router.patch(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    operation_id="updateDocument",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def update_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
    request: DocumentUpdateRequest,
) -> DocumentResponse:
    summary = service.update_document(document_id, request.folder_id, request.category)
    return to_document_response(summary)


@router.delete(
    "/documents/{document_id}",
    status_code=204,
    operation_id="deleteDocument",
    responses={404: {"model": ErrorResponse}},
)
def delete_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
) -> Response:
    service.delete_document(document_id)
    return Response(status_code=204)


@router.get(
    "/documents/{document_id}/preview",
    response_model=DocumentPreviewResponse,
    operation_id="previewDocument",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def preview_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
    page: Annotated[int, Query(ge=1)] = 1,
) -> DocumentPreviewResponse:
    preview = service.get_preview(document_id, page)
    return to_preview_response(document_id, preview.filename, preview)


@router.get(
    "/documents/{document_id}/download",
    operation_id="downloadDocument",
    responses={404: {"model": ErrorResponse}},
)
def download_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
) -> FileResponse:
    path, filename, content_type = service.get_download(document_id)
    return FileResponse(path, filename=filename, media_type=content_type)


@router.post(
    "/documents/{document_id}/reindex",
    response_model=DocumentResponse,
    operation_id="reindexDocument",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def reindex_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    document_id: str,
) -> DocumentResponse:
    return to_document_response(service.reindex_document(document_id))


@router.get(
    "/folders",
    response_model=FolderListResponse,
    operation_id="listFolders",
    responses={500: {"model": ErrorResponse}},
)
def list_folders(
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> FolderListResponse:
    return to_folder_list_response(service.list_folders())


@router.post(
    "/folders",
    response_model=FolderResponse,
    status_code=201,
    operation_id="createFolder",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_folder(
    service: Annotated[FolderService, Depends(get_folder_service)],
    request: FolderCreateRequest,
) -> FolderResponse:
    return to_folder_response(service.create_folder(request.name, request.parent_id))


@router.patch(
    "/folders/{folder_id}",
    response_model=FolderResponse,
    operation_id="renameFolder",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def rename_folder(
    service: Annotated[FolderService, Depends(get_folder_service)],
    folder_id: str,
    request: FolderUpdateRequest,
) -> FolderResponse:
    return to_folder_response(service.rename_folder(folder_id, request.name))


@router.delete(
    "/folders/{folder_id}",
    status_code=204,
    operation_id="deleteFolder",
    responses={404: {"model": ErrorResponse}},
)
def delete_folder(
    service: Annotated[FolderService, Depends(get_folder_service)],
    folder_id: str,
) -> Response:
    service.delete_folder(folder_id)
    return Response(status_code=204)


@router.get(
    "/queries",
    response_model=QueryListResponse,
    operation_id="listQueries",
    responses={500: {"model": ErrorResponse}},
)
def list_queries(
    service: Annotated[QaService, Depends(get_qa_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> QueryListResponse:
    return to_query_list_response(service.list_recent_queries(limit=limit))


@router.post(
    "/ask",
    response_model=AskResponse,
    operation_id="askQuestion",
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def ask_question(
    service: Annotated[QaService, Depends(get_qa_service)],
    request: AskRequest,
) -> AskResponse:
    result = service.ask_question(request.question, request.document_id)
    return to_ask_response(result)
