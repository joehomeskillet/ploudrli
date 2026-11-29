"""Source contract for the shared recording ingestion pipeline.

:func:`coerce_source` normalises Werkzeug ``FileStorage`` uploads and other
objects that implement the structural :class:`RecordingSource` protocol.
"""

from typing import Protocol


class RecordingSource(Protocol):
    """The minimal read/copy contract the ingestion pipeline relies on."""

    @property
    def filename(self) -> str:
        """Original filename of the source (used for MIME/extension hints)."""

    def seek(self, offset: int, whence: int = 0) -> int:
        ...

    def tell(self) -> int:
        ...

    def save(self, destination: str) -> None:
        """Copy the full source bytes into ``destination`` (a filesystem path)."""


class FileStorageSource:
    """Adapter around a Werkzeug ``FileStorage`` (the HTTP upload case)."""

    def __init__(self, file_storage):
        self._file = file_storage

    @property
    def filename(self) -> str:
        return getattr(self._file, 'filename', '') or ''

    def seek(self, offset, whence=0):
        return self._file.seek(offset, whence)

    def tell(self):
        return self._file.tell()

    def save(self, destination):
        self._file.save(destination)


_SOURCE_ATTRS = ('filename', 'seek', 'tell', 'save')


def _has_source_contract(candidate):
    return all(hasattr(candidate, attr) for attr in _SOURCE_ATTRS)


def coerce_source(uploaded_file=None, source=None):
    """Return a :class:`RecordingSource` for either input form.

    ``source`` (an adapter) wins when given; otherwise a raw ``FileStorage``
    is wrapped in :class:`FileStorageSource`.  Returns ``None`` if neither is
    provided, so callers can keep their existing "no file" handling.

    The check is deliberately explicit rather than
    ``isinstance(obj, RecordingSource)``: runtime-checkable Protocols treat
    data members inconsistently across Python versions, and a raw
    ``FileStorage`` must always be wrapped so the seam stays uniform.
    """
    candidate = source if source is not None else uploaded_file
    if candidate is None:
        return None
    if isinstance(candidate, FileStorageSource):
        return candidate
    if _has_source_contract(candidate):
        # A raw FileStorage (or any duck-typed source) is wrapped so every
        # caller sees the same adapter, on every supported Python version.
        return FileStorageSource(candidate)
    kind = 'source' if source is not None else 'uploaded_file'
    raise TypeError(f'unsupported {kind} type: {type(candidate)!r}')
