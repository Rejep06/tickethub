from app.core.enums import FileKind
from app.schemas.common import ORMModel


class ExportFileRead(ORMModel):
    kind: FileKind
    original_name: str
    storage_path: str
    mime_type: str | None
    size_bytes: int
