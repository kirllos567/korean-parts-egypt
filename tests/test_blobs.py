"""Uploaded files are stored in the database (no persistent disk needed)."""
import io

from PIL import Image

from conftest import pid


def jpeg(colour="red"):
    out = io.BytesIO()
    Image.new("RGB", (40, 40), colour).save(out, "JPEG")
    out.seek(0)
    return out


def test_product_image_roundtrip_and_removal(admin, db, shop):
    p = pid(db, 1)
    base = f"/en/admin/products/{p}"
    admin.post(base + "/images", {"images": [(jpeg(), "a.jpg")]}, content_type="multipart/form-data")
    url = db.val("SELECT url FROM product_images WHERE product_id=$1", p)
    assert url.startswith("/media/")
    anonymous = shop.get(url)
    assert anonymous.status_code == 200 and anonymous.mimetype == "image/webp"
    assert Image.open(io.BytesIO(anonymous.data)).format == "WEBP"
    assert db.val("SELECT count(*) FROM file_blobs WHERE private=false") == 1
    assert shop.get("/media/does-not-exist.webp").status_code == 404


def test_private_attachment_is_not_public(admin, db, shop):
    from app.services import files
    files.put_blob(db, "secret.webp", "image/webp", b"x", private=True)
    assert shop.get("/media/secret.webp").status_code == 404
    assert files.get_blob(db, "secret.webp", private=True)["data"] == b"x"
