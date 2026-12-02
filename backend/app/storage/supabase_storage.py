"""Supabase Storage over its REST API, using the server-only service key. Bucket is private."""

from urllib.parse import quote

import httpx

from app.storage.base import StorageError

_TIMEOUT = httpx.Timeout(30.0, connect=10.0)


class SupabaseStorage:
    def __init__(self, supabase_url: str, service_key: str, bucket: str) -> None:
        self.base = f"{supabase_url.rstrip('/')}/storage/v1"
        self.bucket = bucket
        self.headers = {"apikey": service_key}
        # Legacy service_role keys are JWTs and also go in Authorization.
        # New-style `sb_secret_...` keys are sent only as `apikey`.
        if not service_key.startswith("sb_"):
            self.headers["Authorization"] = f"Bearer {service_key}"

    def _object_url(self, path: str) -> str:
        return f"{self.base}/object/{self.bucket}/{quote(path)}"

    async def _request(
        self,
        method: str,
        url: str,
        *,
        extra_headers: dict[str, str] | None = None,
        content: bytes | None = None,
        json: object = None,
    ) -> httpx.Response:
        headers = {**self.headers, **(extra_headers or {})}
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                response = await client.request(
                    method, url, headers=headers, content=content, json=json
                )
        except httpx.HTTPError as exc:
            raise StorageError("Could not reach file storage") from exc
        if response.status_code >= 400:
            # Status only: response bodies can echo object paths.
            raise StorageError(f"Storage request failed (HTTP {response.status_code})")
        return response

    async def upload(self, path: str, data: bytes, content_type: str) -> None:
        await self._request(
            "POST",
            self._object_url(path),
            content=data,
            extra_headers={"Content-Type": content_type, "x-upsert": "false"},
        )

    async def download(self, path: str) -> bytes:
        return (await self._request("GET", self._object_url(path))).content

    async def delete(self, path: str) -> None:
        await self._request(
            "DELETE", f"{self.base}/object/{self.bucket}", json={"prefixes": [path]}
        )

    async def signed_url(self, path: str, expires_in: int) -> str:
        response = await self._request(
            "POST",
            f"{self.base}/object/sign/{self.bucket}/{quote(path)}",
            json={"expiresIn": expires_in},
        )
        signed = response.json().get("signedURL")
        if not signed:
            raise StorageError("Storage did not return a signed URL")
        return f"{self.base}{signed}"
