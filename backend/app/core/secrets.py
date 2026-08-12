import os

def get_secret(name: str, default: str = None) -> str:
    # Primary source: environment
    val = os.environ.get(name)
    if val:
        return val
    # Future: add AWS SSM or Vault integration if boto3/hvac available
    try:
        import boto3
        ssm = boto3.client('ssm')
        resp = ssm.get_parameter(Name=name, WithDecryption=True)
        return resp['Parameter']['Value']
    except Exception:
        pass
    return default
