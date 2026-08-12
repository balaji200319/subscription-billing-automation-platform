from app.celery_app import celery_app
import os
import time
from datetime import datetime, timedelta

@celery_app.task(name='cleanup_old_exports')
def cleanup_old_exports(days: int = 7):
    """Delete files under uploads/exports older than `days`"""
    try:
        root = os.path.join('uploads', 'exports')
        if not os.path.exists(root):
            return {'deleted': 0}
        cutoff = datetime.utcnow() - timedelta(days=days)
        deleted = 0
        for fname in os.listdir(root):
            path = os.path.join(root, fname)
            try:
                m = datetime.utcfromtimestamp(os.path.getmtime(path))
                if m < cutoff:
                    os.remove(path)
                    deleted += 1
            except Exception:
                pass
        return {'deleted': deleted}
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
