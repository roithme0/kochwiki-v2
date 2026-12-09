from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal
from urllib.parse import urlsplit, urlunsplit

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.infrastructure.storage.config import MAX_OBJECT_KEY_UTF8_BYTES, StorageSettings

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class StorageUnavailable(Exception):
    pass


class StorageObjectTooLarge(Exception):
    pass


@dataclass(frozen=True)
class PresignedTransfer:
    url: str = field(repr=False)
    method: Literal["PUT", "GET"]
    expires_in: int


@dataclass(frozen=True)
class StoredObject:
    size: int
    content_type: str | None
    etag: str


class Storage:
    def __init__(self, config: StorageSettings, *, bucket: str) -> None:
        if (
            not bucket
            or bucket != bucket.strip()
            or any(character in bucket for character in "/\\?#")
        ):
            raise ValueError("Invalid storage bucket")
        self._bucket = bucket
        sdk_config = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=5,
            read_timeout=15,
            retries={"total_max_attempts": 1},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        )
        session = boto3.session.Session(
            aws_access_key_id=config.access_key_id.get_secret_value(),
            aws_secret_access_key=config.secret_access_key.get_secret_value(),
            region_name=config.region,
        )
        self._internal: S3Client = session.client(
            "s3",
            endpoint_url=config.endpoint_url,
            config=sdk_config,
        )
        self._signer: S3Client = session.client(
            "s3",
            endpoint_url=config.public_origin,
            config=sdk_config,
        )

    def close(self) -> None:
        self._internal.close()
        self._signer.close()

    def presign_upload(self, key: str, *, expires_in: int = 300) -> PresignedTransfer:
        return self._presign(key, "PUT", expires_in)

    def presign_download(self, key: str, *, expires_in: int = 300) -> PresignedTransfer:
        return self._presign(key, "GET", expires_in)

    def image_handoff(self, key: str) -> str:
        signed = urlsplit(self.presign_download(key).url)
        if (
            not re.fullmatch(
                r"(?:[A-Za-z0-9.\-]+|\[[0-9A-Fa-f:.]+\])(?::[0-9]+)?",
                signed.netloc,
            )
            or not signed.path.startswith("/storage/")
            or not signed.query
            or any(c in signed.path + signed.query for c in "\r\n#")
        ):
            raise StorageUnavailable("Invalid signed storage target")
        return f"/_image/{signed.netloc}?{signed.path[8:]}?{signed.query}"

    def _presign(
        self,
        key: str,
        method: Literal["PUT", "GET"],
        expires_in: int,
    ) -> PresignedTransfer:
        self._validate_key(key)
        if (
            isinstance(expires_in, bool)
            or not isinstance(expires_in, int)
            or not 1 <= expires_in <= 3600
        ):
            raise ValueError(
                "Storage URL expiry must be an integer between 1 and 3600 seconds"
            )
        try:
            signed = self._signer.generate_presigned_url(
                "put_object" if method == "PUT" else "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expires_in,
                HttpMethod=method,
            )
        except (BotoCoreError, ClientError):
            raise StorageUnavailable("Storage URL signing failed") from None
        parsed = urlsplit(signed)
        url = urlunsplit(
            (parsed.scheme, parsed.netloc, "/storage" + parsed.path, parsed.query, "")
        )
        return PresignedTransfer(url=url, method=method, expires_in=expires_in)

    def inspect(self, key: str) -> StoredObject | None:
        self._validate_key(key)
        try:
            response = self._internal.head_object(Bucket=self._bucket, Key=key)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return None
            raise StorageUnavailable("Storage object inspection failed") from None
        except BotoCoreError:
            raise StorageUnavailable("Storage object inspection failed") from None
        return StoredObject(
            size=response["ContentLength"],
            content_type=response.get("ContentType"),
            etag=response["ETag"],
        )

    def delete(self, key: str) -> None:
        self._validate_key(key)
        try:
            self._internal.delete_object(Bucket=self._bucket, Key=key)
        except (BotoCoreError, ClientError):
            raise StorageUnavailable("Storage object deletion failed") from None

    def read(self, key: str, *, max_bytes: int) -> bytes | None:
        self._validate_key(key)
        if (
            isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int)
            or max_bytes < 1
        ):
            raise ValueError("Storage read limit must be positive")
        try:
            response = self._internal.get_object(Bucket=self._bucket, Key=key)
            body = response["Body"]
            try:
                if response["ContentLength"] > max_bytes:
                    raise StorageObjectTooLarge()
                data = body.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise StorageObjectTooLarge()
                if len(data) != response["ContentLength"]:
                    raise StorageUnavailable("Storage object read was incomplete")
                return data
            finally:
                body.close()
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return None
            raise StorageUnavailable("Storage object read failed") from None
        except (BotoCoreError, OSError):
            raise StorageUnavailable("Storage object read failed") from None

    def write(self, key: str, data: bytes, *, content_type: str) -> None:
        self._validate_key(key)
        try:
            self._internal.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
        except (BotoCoreError, ClientError):
            raise StorageUnavailable("Storage object write failed") from None

    @staticmethod
    def _validate_key(key: str) -> None:
        if (
            not key
            or len(key.encode("utf-8")) > MAX_OBJECT_KEY_UTF8_BYTES
            or any(ord(character) < 32 or ord(character) == 127 for character in key)
            or any(part in {"", ".", ".."} for part in key.split("/"))
            or "\\" in key
        ):
            raise ValueError("Invalid storage object key")
