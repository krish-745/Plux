#!/usr/bin/env python3
"""Check that Silo supports the S3 operations Langfuse needs, using the Langfuse service key.

Usage: S3_ENDPOINT=http://127.0.0.1:9000 python silo/s3-compat-test.py
Reads SILO_LANGFUSE_ACCESS_KEY / SILO_LANGFUSE_SECRET_KEY from the environment (load .env first).
Exits non-zero on the first unexpected result. Uses only synthetic data.
"""
import os
import sys
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

ENDPOINT = os.environ.get("S3_ENDPOINT", "http://127.0.0.1:9000")
s3 = boto3.client(
    "s3",
    endpoint_url=ENDPOINT,
    region_name="auto",
    aws_access_key_id=os.environ["SILO_LANGFUSE_ACCESS_KEY"],
    aws_secret_access_key=os.environ["SILO_LANGFUSE_SECRET_KEY"],
    config=Config(s3={"addressing_style": "path"}, signature_version="s3v4",
                  retries={"max_attempts": 1}),
)
B = "langfuse-events"
P = f"compat-test/{uuid.uuid4().hex}/"
failed = 0


def check(name, fn):
    global failed
    try:
        fn()
        print(f"PASS  {name}")
    except Exception as e:  # noqa: BLE001
        failed += 1
        print(f"FAIL  {name}: {type(e).__name__}: {e}")


def denied(fn):
    try:
        fn()
    except ClientError as e:
        if e.response["Error"]["Code"] in ("AccessDenied", "Forbidden", "403"):
            return
        raise
    raise AssertionError("expected AccessDenied, but the call succeeded")


def t_put():
    s3.put_object(Bucket=B, Key=P + "a.json", Body=b'{"synthetic": true}')


def t_get():
    body = s3.get_object(Bucket=B, Key=P + "a.json")["Body"].read()
    assert body == b'{"synthetic": true}', body


def t_list_v2():
    for i in range(5):
        s3.put_object(Bucket=B, Key=f"{P}page/{i}.json", Body=b"{}")
    keys, token = [], None
    pages = 0
    while True:
        kw = dict(Bucket=B, Prefix=P + "page/", MaxKeys=2)
        if token:
            kw["ContinuationToken"] = token
        r = s3.list_objects_v2(**kw)
        pages += 1
        keys += [o["Key"] for o in r.get("Contents", [])]
        if not r.get("IsTruncated"):
            break
        token = r["NextContinuationToken"]
    assert len(keys) == 5 and pages == 3, (len(keys), pages)


def t_delete():
    s3.delete_object(Bucket=B, Key=P + "a.json")
    try:
        s3.head_object(Bucket=B, Key=P + "a.json")
    except ClientError as e:
        assert e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound")
        return
    raise AssertionError("object still exists after delete")


def t_multi_delete():
    keys = [{"Key": f"{P}page/{i}.json"} for i in range(5)]
    r = s3.delete_objects(Bucket=B, Delete={"Objects": keys, "Quiet": False})
    assert len(r.get("Deleted", [])) == 5 and not r.get("Errors"), r
    left = s3.list_objects_v2(Bucket=B, Prefix=P).get("KeyCount", 0)
    assert left == 0, left


def t_multipart():
    part = b"x" * (5 * 1024 * 1024)
    key = P + "multipart.bin"
    up = s3.create_multipart_upload(Bucket=B, Key=key)
    parts = []
    for n in (1, 2):
        r = s3.upload_part(Bucket=B, Key=key, PartNumber=n, UploadId=up["UploadId"], Body=part)
        parts.append({"ETag": r["ETag"], "PartNumber": n})
    s3.complete_multipart_upload(Bucket=B, Key=key, UploadId=up["UploadId"],
                                 MultipartUpload={"Parts": parts})
    assert s3.head_object(Bucket=B, Key=key)["ContentLength"] == 10 * 1024 * 1024
    s3.delete_object(Bucket=B, Key=key)


def t_path_style():
    # The request URL must be <endpoint>/<bucket>/<key>, not <bucket>.<host>.
    url = s3.generate_presigned_url("get_object", Params={"Bucket": B, "Key": P + "x"})
    assert url.startswith(f"{ENDPOINT}/{B}/"), url


def t_export_write():
    k = f"langfuse-exports/compat-{uuid.uuid4().hex}.txt"
    s3.put_object(Bucket="team-data", Key=k, Body=b"synthetic export")
    s3.get_object(Bucket="team-data", Key=k)  # needed for presigned download links


check("put", t_put)
check("get", t_get)
check("ListObjectsV2 (prefix + pagination)", t_list_v2)
check("delete", t_delete)
check("multi-object delete", t_multi_delete)
check("multipart upload", t_multipart)
check("path-style addressing", t_path_style)
check("write team-data/langfuse-exports/", t_export_write)
check("DENY write team-data outside exports",
      lambda: denied(lambda: s3.put_object(Bucket="team-data", Key="notes.txt", Body=b"x")))
check("DENY delete in team-data/langfuse-exports/",
      lambda: denied(lambda: s3.delete_object(Bucket="team-data", Key="langfuse-exports/.keep")))
check("DENY create bucket", lambda: denied(lambda: s3.create_bucket(Bucket=f"x-{uuid.uuid4().hex[:8]}")))
# MinIO/Silo semantics: ListBuckets without s3:ListAllMyBuckets returns only buckets the key
# has some grant on (verified: an extra bucket stays invisible). Assert exactly that.
def t_bucket_list_scoped():
    names = sorted(b["Name"] for b in s3.list_buckets()["Buckets"])
    assert names == ["langfuse-events", "team-data"], names


check("ListBuckets scoped to granted buckets", t_bucket_list_scoped)
check("DENY list team-data outside exports",
      lambda: denied(lambda: s3.list_objects_v2(Bucket="team-data")))

print(f"\n{'ALL PASS' if not failed else f'{failed} FAILED'}")
sys.exit(1 if failed else 0)
