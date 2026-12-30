"""Uploading and showing pictures. They are kept in the database, so a redeploy does not lose them."""
import io

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from .database import get_db
from .models import Photo

router = APIRouter(prefix="/api/photos")

NO_PHOTO = "/images/no-photo.svg"
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 1000


def to_jpeg(data: bytes) -> bytes:
    """Checks that the file really is a picture and returns a small clean copy of it."""
    bad = HTTPException(422, "Please choose a JPG, PNG or WebP picture")
    try:
        image = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        # A small file can unpack into a huge picture, so the size is checked before reading it.
        if image.width * image.height > MAX_PIXELS:
            raise HTTPException(422, "This picture is too large")
        image = ImageOps.exif_transpose(image).convert("RGBA")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise bad
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    flat = Image.new("RGB", image.size, "white")
    flat.paste(image, mask=image.getchannel("A"))
    output = io.BytesIO()
    # Saving a new copy also drops hidden details, such as where the photo was taken.
    flat.save(output, "JPEG", quality=82, optimize=True)
    return output.getvalue()


def replace_photo(db: Session, upload: UploadFile, old_url: str) -> str:
    """Saves the new picture, removes the one it replaces and returns the new address."""
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The picture must be 5 MB or smaller")
    photo = Photo(data=to_jpeg(data))
    db.add(photo)
    db.flush()
    if old_url.startswith("/api/photos/"):
        old = db.get(Photo, int(old_url.rsplit("/", 1)[1]))
        if old:
            db.delete(old)
    return f"/api/photos/{photo.id}"


@router.get("/{photo_id}")
def show(photo_id: int, db: Session = Depends(get_db)):
    photo = db.get(Photo, photo_id)
    if photo is None:
        raise HTTPException(404, "Picture not found")
    # A changed picture gets a new address, so browsers may keep this one.
    return Response(photo.data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=31536000"})
