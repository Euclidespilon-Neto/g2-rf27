import hashlib
import os
import tempfile
import warnings
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.shared.dependencies import get_current_user


router = APIRouter(prefix="/profile", tags=["Perfil"])
MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_SOURCE_PIXELS = 20_000_000
PHOTO_SIZE = (256, 256)
ALLOWED_TYPES = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


def get_photo_directory() -> Path:
    return Path(settings.PROFILE_PHOTOS_DIR)


def photo_path(directory: Path, user_id: str) -> Path:
    filename = hashlib.sha256(user_id.encode("utf-8")).hexdigest() + ".webp"
    return directory / filename


def prepare_photo(contents: bytes, content_type: str | None) -> bytes:
    expected_format = ALLOWED_TYPES.get(content_type or "")
    if expected_format is None or not contents:
        raise HTTPException(status_code=422, detail="Envie uma imagem JPG, PNG ou WebP válida.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(contents)) as image:
                if image.format != expected_format or image.width * image.height > MAX_SOURCE_PIXELS:
                    raise ValueError("Formato ou dimensões inválidos")
                image.load()
                oriented = ImageOps.exif_transpose(image)
                has_alpha = "A" in oriented.getbands() or "transparency" in oriented.info
                converted = oriented.convert("RGBA" if has_alpha else "RGB")
                resized = ImageOps.fit(converted, PHOTO_SIZE, method=Image.Resampling.LANCZOS)
                output = BytesIO()
                resized.save(output, format="WEBP", quality=85)
                return output.getvalue()
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombWarning):
        raise HTTPException(status_code=422, detail="Envie uma imagem JPG, PNG ou WebP válida.") from None


@router.get("/photo")
def get_my_photo(
    current_user: dict = Depends(get_current_user),
    directory: Path = Depends(get_photo_directory),
):
    path = photo_path(directory, current_user["user_id"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Foto de perfil não encontrada.")
    return FileResponse(path, media_type="image/webp", headers={"Cache-Control": "private, no-store"})


@router.put("/photo", status_code=204)
async def upload_my_photo(
    photo: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    directory: Path = Depends(get_photo_directory),
):
    try:
        contents = await photo.read(MAX_FILE_SIZE + 1)
    finally:
        await photo.close()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="A foto deve ter no máximo 2 MB.")
    prepared = prepare_photo(contents, photo.content_type)

    temporary_path = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=directory, prefix=".photo-", suffix=".tmp", delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(prepared)
        os.replace(temporary_path, photo_path(directory, current_user["user_id"]))
    except OSError:
        raise HTTPException(status_code=503, detail="Não foi possível salvar a foto.") from None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return Response(status_code=204)


@router.delete("/photo", status_code=204)
def delete_my_photo(
    current_user: dict = Depends(get_current_user),
    directory: Path = Depends(get_photo_directory),
):
    try:
        photo_path(directory, current_user["user_id"]).unlink(missing_ok=True)
    except OSError:
        raise HTTPException(status_code=503, detail="Não foi possível remover a foto.") from None
    return Response(status_code=204)
