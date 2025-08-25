# models.py
from dataclasses import dataclass

@dataclass
class FilePayload:
    id: str
    name: str
    contentType: str
    lastModified: str
    content: str  # Base64 del archivo
    documentType: str = None  # Nuevo campo inferido
