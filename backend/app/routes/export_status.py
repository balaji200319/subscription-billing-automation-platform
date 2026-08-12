from fastapi import APIRouter, Depends, HTTPException
from app.celery_app import celery_app
from app.core.storage import get_download_url, USE_S3

router = APIRouter(prefix="/api/v1/customers/export-xlsx", tags=["customers_exports"]) 


@router.get('/status/{task_id}')
async def export_status(task_id: str):
    """Query task status and return download URL when ready."""
    result = celery_app.AsyncResult(task_id)
    state = result.state
    if state == 'PENDING' or state == 'STARTED':
        return {"status": state}
    if state == 'FAILURE':
        info = str(result.result)
        return {"status": "failed", "msg": f"Task failed: {info}"}
    # SUCCESS
    res = result.result
    if not isinstance(res, dict):
        return {"status": "failed", "msg": "Unexpected task result format"}
    if res.get('status') != 'ok':
        return {"status": res.get('status') or 'failed', "msg": res.get('msg') or 'task error'}
    key = res.get('key')
    if not key:
        return {"status": "failed", "msg": 'missing key'}
    # if S3, return presigned URL; if local, return path served at /uploads/<key>
    url = get_download_url(key)
    return {"status": "ready", "download_url": url, "key": key}
