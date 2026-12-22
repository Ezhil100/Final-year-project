"""Document repository: the only layer that touches the database.

Methods flush but never commit — the service owns the transaction boundary.
SQLAlchemy failures are translated into DatabaseError with the cause chained.
"""

import struct

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.database.models.document import Chunk, ChunkEmbedding, Document
from app.errors.app_error import DatabaseError


class DocumentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_document(
        self,
        filename: str,
        content_type: str | None,
        size_bytes: int,
        page_count: int | None,
        chunks: list[tuple[str, int | None]],
        embeddings: list[list[float]] | None = None,
        embedding_model_name: str = "",
        document_id: str | None = None,
        storage_path: str | None = None,
        category: str = "General Documents",
        folder_id: str | None = None,
    ) -> Document:
        chunk_models = [
            Chunk(chunk_index=index, text=text, page_number=page_number)
            for index, (text, page_number) in enumerate(chunks)
        ]
        if embeddings is not None:
            for chunk_model, vector in zip(chunk_models, embeddings, strict=True):
                chunk_model.embedding_record = ChunkEmbedding(
                    dim=len(vector),
                    model_name=embedding_model_name,
                    vector=struct.pack(f"<{len(vector)}f", *vector),
                )
        document = Document(
            id=document_id,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            page_count=page_count,
            category=category,
            folder_id=folder_id,
            storage_path=storage_path,
            chunks=chunk_models,
        )
        try:
            self._session.add(document)
            self._session.flush()
            self._session.refresh(document)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save the document") from exc
        return document

    def list_documents(
        self,
        query: str | None = None,
        category: str | None = None,
        folder_id: str | None = None,
    ) -> list[Document]:
        statement = (
            select(Document)
            .options(selectinload(Document.chunks))
            .order_by(Document.created_at.desc())
        )
        if query:
            statement = statement.where(Document.filename.ilike(f"%{query}%"))
        if category:
            statement = statement.where(func.lower(Document.category) == category.lower())
        if folder_id:
            statement = statement.where(Document.folder_id == folder_id)
        try:
            return list(self._session.scalars(statement).all())
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not list documents") from exc

    def update_document(
        self, document: Document, folder_id: str | None, category: str | None
    ) -> Document:
        if folder_id is not None:
            document.folder_id = folder_id
        if category is not None:
            document.category = category
        try:
            self._session.flush()
            self._session.refresh(document)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not update the document") from exc
        return document

    def delete_document(self, document: Document) -> None:
        try:
            self._session.delete(document)
            self._session.flush()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not delete the document") from exc

    def replace_document_content(
        self,
        document: Document,
        chunks: list[tuple[str, int | None]],
        embeddings: list[list[float]] | None,
        embedding_model_name: str,
        page_count: int | None,
    ) -> Document:
        try:
            for old_chunk in list(document.chunks):
                self._session.delete(old_chunk)
            self._session.flush()
            new_chunks = [
                Chunk(chunk_index=index, text=text, page_number=page_number)
                for index, (text, page_number) in enumerate(chunks)
            ]
            if embeddings is not None:
                for chunk_model, vector in zip(new_chunks, embeddings, strict=True):
                    chunk_model.embedding_record = ChunkEmbedding(
                        dim=len(vector),
                        model_name=embedding_model_name,
                        vector=struct.pack(f"<{len(vector)}f", *vector),
                    )
            document.chunks = new_chunks
            document.page_count = page_count
            self._session.flush()
            self._session.refresh(document)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not re-index the document") from exc
        return document

    def get_document(self, document_id: str) -> Document | None:
        statement = (
            select(Document)
            .options(selectinload(Document.chunks))
            .where(Document.id == document_id)
        )
        try:
            return self._session.scalars(statement).first()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not load the document") from exc

    def list_chunks(self, document_id: str | None) -> list[Chunk]:
        statement = (
            select(Chunk)
            .options(selectinload(Chunk.document), selectinload(Chunk.embedding_record))
            .order_by(Chunk.document_id, Chunk.chunk_index)
        )
        if document_id is not None:
            statement = statement.where(Chunk.document_id == document_id)
        try:
            chunks = list(self._session.scalars(statement).all())
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not load document chunks") from exc
        for chunk in chunks:
            self._session.expunge(chunk)
        return chunks

    def commit(self) -> None:
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save changes") from exc
