import csv
import io
import zipfile
from datetime import datetime, timezone

from connectors.types import NormalizedPost

MEDIA_TYPE_MAP = {
    "NONE": "text",
    "ARTICLE": "article",
    "IMAGE": "image",
    "VIDEO": "video",
}


def normalize_manual(
    title: str | None,
    content: str,
    post_type: str,
    published_at: datetime,
) -> NormalizedPost:
    return NormalizedPost(
        platform_post_id=None,
        title=title,
        content=content,
        post_type=post_type,
        published_at=published_at,
        url=None,
        thumbnail_url=None,
    )


def parse_zip(zip_bytes: bytes) -> list[NormalizedPost]:
    """Parse a LinkedIn data export ZIP. Returns list of NormalizedPost."""
    try:
        zf_obj = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile:
        raise ValueError("File is not a valid ZIP archive")

    with zf_obj:
        shares_name = next((n for n in zf_obj.namelist() if n.endswith("Shares.csv")), None)
        if not shares_name:
            raise ValueError("No Shares.csv found in LinkedIn export")
        raw = zf_obj.open(shares_name).read().decode("utf-8-sig")

    posts: list[NormalizedPost] = []
    reader = csv.DictReader(io.StringIO(raw))
    for row in reader:
        try:
            pub = datetime.fromisoformat(row.get("Date", "").strip())
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=timezone.utc)
        except ValueError:
            continue

        raw_type = row.get("ShareMediaCategory", "NONE").strip().upper()
        post_type = MEDIA_TYPE_MAP.get(raw_type, "text")
        commentary = row.get("ShareCommentary", "").strip()
        link = row.get("ShareLink", "").strip() or None

        posts.append(NormalizedPost(
            platform_post_id=None,
            title=None,
            content=commentary or None,
            post_type=post_type,
            published_at=pub,
            url=link,
            thumbnail_url=None,
        ))

    return posts
