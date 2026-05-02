import io

from mutagen import File as MutagenFile
from mutagen.mp4 import MP4, MP4Cover

try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False


def strip_audio_tags(file_path: str) -> dict[str, int]:
    audio = MutagenFile(file_path, easy=False)
    if audio is None:
        return {"removed": 0}

    removed = 0

    if isinstance(audio, MP4):
        removed = _strip_mp4_tags(audio)
    else:
        if audio.tags:
            removed = len(audio.tags)
            audio.delete()
            audio.save()

    return {"removed": removed}


def _strip_mp4_tags(audio: MP4) -> int:
    if not audio.tags:
        return 0

    removed = len(audio.tags.keys())
    audio.delete()
    audio.save()
    return removed


def strip_cover_art_exif(file_path: str) -> bool:
    if not PILLOW_AVAILABLE:
        return False

    audio = MutagenFile(file_path, easy=False)
    if not isinstance(audio, MP4) or not audio.tags:
        return False

    cover_tag = audio.tags.get("covr")
    if not cover_tag:
        return False

    cleaned_covers = []
    for cover in cover_tag:
        clean_cover = _clean_image_bytes(bytes(cover))
        if clean_cover:
            fmt = MP4Cover.FORMAT_PNG if bytes(cover)[:4] == b"\x89PNG" else MP4Cover.FORMAT_JPEG
            cleaned_covers.append(MP4Cover(clean_cover, imageformat=fmt))
        else:
            cleaned_covers.append(cover)

    audio.tags["covr"] = cleaned_covers
    audio.save()
    return True


def _clean_image_bytes(image_bytes: bytes) -> bytes | None:
    if not PILLOW_AVAILABLE:
        return None

    try:
        img = Image.open(io.BytesIO(image_bytes))
        clean_img = Image.new(img.mode, img.size)
        clean_img.putdata(list(img.getdata()))

        output = io.BytesIO()
        clean_img.save(output, format=img.format or "JPEG")
        return output.getvalue()
    except Exception:
        return None
