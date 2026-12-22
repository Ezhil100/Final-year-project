"""Folder use cases: create, rename, delete and list folders."""

from dataclasses import dataclass

from app.database.models.folder import Folder
from app.errors.app_error import NotFoundError
from app.repositories.folder_repository import FolderRepository
from app.services.document_service import CATEGORY_NAMES


@dataclass(frozen=True)
class FolderSummary:
    folder: Folder
    document_count: int


class FolderService:
    def __init__(self, repository: FolderRepository) -> None:
        self._repository = repository

    def list_folders(self) -> list[FolderSummary]:
        rows = self._repository.list_folders_with_counts()
        if not rows:
            for name in CATEGORY_NAMES:
                self._repository.create_folder(name=name, parent_id=None)
            self._repository.commit()
            rows = self._repository.list_folders_with_counts()
        return [FolderSummary(folder=folder, document_count=count) for folder, count in rows]

    def create_folder(self, name: str, parent_id: str | None) -> FolderSummary:
        if parent_id is not None and self._repository.get_folder(parent_id) is None:
            raise NotFoundError(f"Folder '{parent_id}' was not found")
        folder = self._repository.create_folder(name=name, parent_id=parent_id)
        self._repository.commit()
        return FolderSummary(folder=folder, document_count=0)

    def rename_folder(self, folder_id: str, name: str) -> FolderSummary:
        folder = self._get_or_404(folder_id)
        count = next(
            (
                count
                for item, count in self._repository.list_folders_with_counts()
                if item.id == folder_id
            ),
            0,
        )
        renamed = self._repository.rename_folder(folder, name)
        self._repository.commit()
        return FolderSummary(folder=renamed, document_count=count)

    def delete_folder(self, folder_id: str) -> None:
        folder = self._get_or_404(folder_id)
        self._repository.delete_folder(folder)
        self._repository.commit()

    def _get_or_404(self, folder_id: str) -> Folder:
        folder = self._repository.get_folder(folder_id)
        if folder is None:
            raise NotFoundError(f"Folder '{folder_id}' was not found")
        return folder
