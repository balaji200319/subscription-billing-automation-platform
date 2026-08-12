import os
import aiofiles
import uuid
from fastapi import UploadFile, HTTPException
from typing import Optional, Iterable
from app.core.config import settings
import asyncio


async def save_upload_file(upload: UploadFile, storage_root: str = 'uploads', prefix: Optional[str] = None, *, max_size: Optional[int] = None, allowed_mimetypes: Optional[Iterable[str]] = None) -> tuple[str, int]:
    """Save UploadFile to disk under storage_root/prefix and return (relative path, size).

    Validates content type and enforces a max size (streamed to disk in chunks).
    Raises HTTPException(400) on validation errors.
    """
    max_size = max_size or settings.FILE_UPLOAD_MAX_SIZE_BYTES
    allowed_mimetypes = list(allowed_mimetypes) if allowed_mimetypes is not None else [m.strip() for m in settings.FILE_UPLOAD_ALLOWED_MIME.split(',') if m.strip()]

    # simple MIME check
    content_type = (upload.content_type or '').lower()
    if allowed_mimetypes and content_type not in allowed_mimetypes:
        raise HTTPException(status_code=400, detail=f"File type '{content_type}' is not allowed")

    os.makedirs(storage_root, exist_ok=True)
    subdir = storage_root
    if prefix:
        subdir = os.path.join(storage_root, prefix)
        os.makedirs(subdir, exist_ok=True)
    uid = uuid.uuid4().hex
    name = f"{uid}_{os.path.basename(upload.filename)}"
    dest_path = os.path.join(subdir, name)

    # stream write in chunks to avoid loading entire file in memory
    total = 0
    chunk_size = 1024 * 64
    try:
        async with aiofiles.open(dest_path, 'wb') as out_file:
            while True:
                chunk = await upload.read(chunk_size)
                if not chunk:
                    break
                total += len(chunk)
                if max_size and total > max_size:
                    # cleanup partial file
                    try:
                        await out_file.close()
                    except Exception:
                        pass
                    try:
                        os.remove(dest_path)
                    except Exception:
                        pass
                    raise HTTPException(status_code=400, detail=f"Uploaded file exceeds maximum allowed size of {max_size} bytes")
                await out_file.write(chunk)
                # yield control to event loop
                await asyncio.sleep(0)
    finally:
        # ensure the underlying SpooledTemporaryFile is reset for potential reuse
        try:
            await upload.close()
        except Exception:
            pass

    # return path relative to storage_root
    rel = os.path.relpath(dest_path, storage_root)
    return os.path.join(prefix or '', rel).replace('\\', '/'), total
