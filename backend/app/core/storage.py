import os
from typing import Optional
from app.core.config import settings

USE_S3 = getattr(settings, 'STORAGE_DRIVER', '').lower() == 's3'

if USE_S3:
    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except Exception:
        boto3 = None


def upload_file_local(src_path: str, dest_key: str) -> str:
    """Copy file into uploads/exports/<dest_key> and return relative path"""
    storage_root = 'uploads'
    dest_dir = os.path.join(storage_root, 'exports')
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, dest_key)
    # move or copy
    try:
        os.replace(src_path, dest_path)
    except Exception:
        import shutil
        shutil.copy(src_path, dest_path)
    # return relative URL path used by StaticFiles mount
    return f"exports/{dest_key}"


def get_local_file_path(key: str) -> str:
    return os.path.join('uploads', key)


def get_local_download_url(key: str) -> str:
    return f"/uploads/{key}"


def upload_file_s3(src_path: str, dest_key: str) -> str:
    """Upload local file to S3 and return object key"""
    if boto3 is None:
        raise RuntimeError('boto3 is not installed')
    s3 = boto3.client('s3', aws_access_key_id=settings.AWS_ACCESS_KEY_ID, aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY, region_name=getattr(settings, 'AWS_REGION', None))
    bucket = settings.S3_BUCKET_NAME
    try:
        s3.upload_file(src_path, bucket, dest_key)
    except ClientError as e:
        raise
    return dest_key


def get_s3_presigned_url(dest_key: str, expires_in: int = 3600) -> str:
    if boto3 is None:
        raise RuntimeError('boto3 is not installed')
    s3 = boto3.client('s3', aws_access_key_id=settings.AWS_ACCESS_KEY_ID, aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY, region_name=getattr(settings, 'AWS_REGION', None))
    bucket = settings.S3_BUCKET_NAME
    url = s3.generate_presigned_url('get_object', Params={'Bucket': bucket, 'Key': dest_key}, ExpiresIn=expires_in)
    return url


def upload_export(src_path: str, dest_key: str) -> str:
    """Uploads the generated export and returns a download key or path.
    If STORAGE_DRIVER == 's3', uploads to S3 and returns object key. Otherwise returns local relative path under uploads/."""
    if USE_S3:
        return upload_file_s3(src_path, dest_key)
    else:
        return upload_file_local(src_path, dest_key)


def get_download_url(key: str, expires_in: int = 3600) -> str:
    if USE_S3:
        return get_s3_presigned_url(key, expires_in=expires_in)
    else:
        return get_local_download_url(key)
