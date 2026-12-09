"""Upload handling: content is checked, names are random, images are re-encoded."""
import io
import secrets

from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000


class UploadError(Exception):
    pass


def _read(storage):
    data = storage.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise UploadError("size")
    return data


def _reencode(data, max_side):
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ("JPEG", "PNG", "WEBP"):
            raise UploadError("type")
        img = ImageOps.exif_transpose(img)
        img.thumbnail((max_side, max_side))
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")
        out = io.BytesIO()
        img.save(out, "WEBP", quality=84)
        return out.getvalue()
    except UploadError:
        raise
    except Exception as exc:
        raise UploadError("type") from exc


def put_blob(db, name, mime, data, private=False):
    db.execute("INSERT INTO file_blobs (name, private, mime, data) VALUES ($1, $2, $3, $4)", name, private, mime, data)


def get_blob(db, name, private=False):
    return db.one("SELECT mime, data FROM file_blobs WHERE private=$1 AND name=$2", private, name)


def delete_blob(db, name, private=False):
    db.execute("DELETE FROM file_blobs WHERE private=$1 AND name=$2", private, name)


def save_public_image(storage, db, max_side=1600):
    name = secrets.token_hex(16) + ".webp"
    put_blob(db, name, "image/webp", _reencode(_read(storage), max_side))
    return name


def prepare_attachments(files, limit=4):
    """Validate everything first so a bad file never leaves a half-saved request."""
    prepared = []
    for f in [f for f in files if f and f.filename][:limit]:
        data = _read(f)
        if data[:5] == b"%PDF-":
            ext, mime = "pdf", "application/pdf"
        else:
            data, ext, mime = _reencode(data, 2000), "webp", "image/webp"
        prepared.append((secrets.token_hex(16) + "." + ext, f.filename[:120], mime, data))
    return prepared


def store_attachments(db, prepared, owner_type, owner_id):
    for stored, original, mime, data in prepared:
        put_blob(db, stored, mime, data, private=True)
        db.insert("attachments", {"owner_type": owner_type, "owner_id": owner_id, "stored_name": stored,
                                  "original_name": original, "mime": mime})
