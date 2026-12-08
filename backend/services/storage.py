import os
import re
import warnings
from io import BytesIO
from pathlib import Path
from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.api.errors import APIError

ALLOWED = {"image/jpeg": ("jpg", b"\xff\xd8\xff", "JPEG"), "image/png": ("png", b"\x89PNG\r\n\x1a\n", "PNG"), "image/webp": ("webp", b"RIFF", "WEBP")}
MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 20_000_000


def validate_image(data, content_type):
    if content_type not in ALLOWED or not data or len(data) > MAX_BYTES:
        raise APIError("invalid_upload", "Upload a JPEG, PNG, or WebP image up to 8 MB.", 400)
    _extension, signature, expected_format = ALLOWED[content_type]
    if not data.startswith(signature) or (content_type == "image/webp" and data[8:12] != b"WEBP"):
        raise APIError("invalid_upload", "The file contents do not match the selected image type.", 400)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=[expected_format]) as source:
                source.verify()
            with Image.open(BytesIO(data), formats=[expected_format]) as source:
                if source.width * source.height > MAX_PIXELS or getattr(source, "n_frames", 1) != 1:
                    raise APIError("invalid_upload", "Images must be static and no larger than 20 megapixels.", 400)
                source.load()
                image = ImageOps.exif_transpose(source)
                if expected_format == "JPEG":
                    image = image.convert("RGB")
                output = BytesIO()
                save_options = {"format": expected_format}
                if expected_format == "JPEG": save_options.update(quality=88, optimize=True)
                if expected_format == "WEBP": save_options.update(quality=88, method=4)
                if expected_format == "PNG": save_options.update(optimize=True)
                image.save(output, **save_options)
                sanitized = output.getvalue()
                if not sanitized or len(sanitized) > MAX_BYTES:
                    raise APIError("invalid_upload", "The processed image exceeds the 8 MB limit.", 400)
                return sanitized
    except APIError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError, SyntaxError, EOFError) as error:
        raise APIError("invalid_upload", "The selected file is not a valid supported image.", 400) from error


def _backend():
    return current_app.config.get("STORAGE_BACKEND", os.getenv("STORAGE_BACKEND", "local" if os.getenv("FLASK_ENV") == "development" else "r2"))


def _local_root():
    return Path(current_app.config.get("LOCAL_MEDIA_DIR", os.getenv("LOCAL_MEDIA_DIR", "backend/.local_uploads"))).resolve()


def _key(scope, content_type):
    import uuid
    return f"{scope}/{uuid.uuid4().hex}.{ALLOWED[content_type][0]}"


def put_image(data, content_type, scope):
    data = validate_image(data, content_type)
    key = _key(scope, content_type)
    if _backend() == "local":
        target = _local_root() / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    elif _backend() == "r2":
        client = r2_client()
        client.put_object(Bucket=os.environ["R2_BUCKET"], Key=key, Body=data, ContentType=content_type)
    else:
        raise APIError("storage_not_configured", "Configure STORAGE_BACKEND as local or r2.", 503)
    return key


def r2_client():
    required = ("R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_ENDPOINT_URL")
    if not all(os.getenv(item) for item in required):
        raise APIError("storage_not_configured", "Cloudflare R2 credentials are not configured.", 503)
    try:
        import boto3
    except ImportError as error:
        raise APIError("storage_dependency_missing", "Install the backend storage requirements before uploading files.", 503) from error
    return boto3.client("s3", endpoint_url=os.environ["R2_ENDPOINT_URL"], aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"], aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"], region_name="auto")


def read_public(key):
    _validate_key(key)
    if _backend() == "local":
        path = _local_root() / key
        try: return path.read_bytes()
        except FileNotFoundError as error: raise APIError("media_not_found", "Image not found.", 404) from error
    if not key.startswith("vehicles/"):
        raise APIError("media_not_found", "Image not found.", 404)
    client = r2_client()
    try: return client.get_object(Bucket=os.environ["R2_BUCKET"], Key=key)["Body"].read()
    except Exception as error: raise APIError("media_not_found", "Image not found.", 404) from error


def read_private(key):
    _validate_key(key)
    if key.startswith("vehicles/"):
        raise APIError("invalid_media_scope", "This is not a private attachment.", 400)
    if _backend() == "local":
        path = _local_root() / key
        try: return path.read_bytes()
        except FileNotFoundError as error: raise APIError("media_not_found", "Attachment not found.", 404) from error
    client = r2_client()
    try: return client.get_object(Bucket=os.environ["R2_BUCKET"], Key=key)["Body"].read()
    except Exception as error: raise APIError("media_not_found", "Attachment not found.", 404) from error


def _validate_key(key):
    if not isinstance(key, str) or not re.fullmatch(r"(?:vehicles/[a-f0-9]{32}|rentals/[a-f0-9]{32}/[a-f0-9]{32})\.(?:jpg|png|webp)", key):
        raise APIError("media_not_found", "Image not found.", 404)
