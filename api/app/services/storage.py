"""Private Supabase Storage helpers used by uploads and document lifecycle routes."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from supabase import ClientOptions, create_client

from app.config import get_setting


class StorageUnavailable(RuntimeError):
    """A private Storage or Supabase Auth operation could not be completed."""


@lru_cache(maxsize=1)
def get_admin_client() -> Any:
    project_url = get_setting("SUPABASE_URL")
    service_key = get_setting("SUPABASE_SERVICE_KEY")
    if not project_url or not service_key:
        raise StorageUnavailable("Supabase service configuration is missing")
    try:
        return create_client(
            project_url,
            service_key,
            options=ClientOptions(auto_refresh_token=False, persist_session=False),
        )
    except Exception as exc:
        raise StorageUnavailable("Supabase service configuration is invalid") from exc


def upload_private_file(bucket: str, path: str, content: bytes, content_type: str) -> None:
    try:
        get_admin_client().storage.from_(bucket).upload(
            path=path,
            file=content,
            file_options={
                "content-type": content_type,
                "cache-control": "3600",
                "upsert": "false",
            },
        )
    except Exception as exc:
        raise StorageUnavailable("Supabase Storage upload failed") from exc


def download_private_file(bucket: str, path: str) -> bytes:
    try:
        return get_admin_client().storage.from_(bucket).download(path)
    except Exception as exc:
        raise StorageUnavailable("Supabase Storage download failed") from exc


def create_private_signed_url(bucket: str, path: str, expires_in: int = 600) -> str:
    if not 1 <= expires_in <= 600:
        raise ValueError("Signed URLs must expire within 10 minutes")
    try:
        result = get_admin_client().storage.from_(bucket).create_signed_url(path, expires_in)
    except Exception as exc:
        raise StorageUnavailable("Supabase Storage could not create a signed URL") from exc
    if isinstance(result, dict):
        signed_url = result.get("signedURL") or result.get("signedUrl") or result.get("signed_url")
    else:
        signed_url = getattr(result, "signed_url", None)
    if not isinstance(signed_url, str) or not signed_url:
        raise StorageUnavailable("Supabase Storage returned no signed URL")
    return signed_url


def remove_private_files(bucket: str, paths: list[str]) -> None:
    if not paths:
        return
    try:
        get_admin_client().storage.from_(bucket).remove(sorted(set(paths)))
    except Exception as exc:
        raise StorageUnavailable("Supabase Storage could not delete files") from exc


def delete_auth_user(user_id: str) -> None:
    try:
        get_admin_client().auth.admin.delete_user(user_id)
    except Exception as exc:
        raise StorageUnavailable("Supabase Auth could not delete the user") from exc
