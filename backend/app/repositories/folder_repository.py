"""Folder repository: database access for folders only. Flushes, never commits."""

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.models.document import Document
from app.database.models.folder import Folder
from app.errors.app_error import DatabaseError


class FolderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_folder(self, name: str, parent_id: str | None) -> Folder:
        folder = Folder(name=name, parent_id=parent_id)
        try:
            self._session.add(folder)
            self._session.flush()
            self._session.refresh(folder)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not create the folder") from exc
        return folder

    def list_folders_with_counts(self) -> list[tuple[Folder, int]]:
        statement = (
            select(Folder, func.count(Document.id))
            .outerjoin(Document, Document.folder_id == Folder.id)
            .group_by(Folder.id)
            .order_by(Folder.created_at)
        )
        try:
            rows = self._session.execute(statement).all()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not list folders") from exc
        return [(folder, int(count)) for folder, count in rows]

    def get_folder(self, folder_id: str) -> Folder | None:
        try:
            return self._session.get(Folder, folder_id)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not load the folder") from exc

    def get_folder_by_name(self, name: str) -> Folder | None:
        statement = select(Folder).where(func.lower(Folder.name) == name.lower())
        try:
            return self._session.scalars(statement).first()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not load the folder") from exc

    def rename_folder(self, folder: Folder, name: str) -> Folder:
        folder.name = name
        try:
            self._session.flush()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not rename the folder") from exc
        return folder

    def delete_folder(self, folder: Folder) -> None:
        try:
            self._session.delete(folder)
            self._session.flush()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not delete the folder") from exc

    def commit(self) -> None:
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save changes") from exc
