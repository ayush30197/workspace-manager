import os
import ibm_boto3
from ibm_botocore.client import Config, BaseClient

IBM_ENDPOINT = "http://127.0.0.1:9000"
IBM_ACCESS_KEY = ""
IBM_SECRET_KEY = ""
IBM_BUCKET = "ayush-test-bucket"


def get_s3_client() :
    return ibm_boto3.client(
        "s3",
        aws_access_key_id=IBM_ACCESS_KEY,
        aws_secret_access_key=IBM_SECRET_KEY,
        endpoint_url=IBM_ENDPOINT,
        config=Config(signature_version="s3v4")
    )