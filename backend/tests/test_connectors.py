import pytest
import io
import zipfile
import csv
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from connectors.types import NormalizedPost, get_fetch_params
from models import Tier


# ── get_fetch_params ─────────────────────────────────────────────────────────

def test_free_tier_limit():
    user = MagicMock()
    user.tier = Tier.free
    limit, after = get_fetch_params(user)
    assert limit == 10
    assert after is None


def test_premium_tier_date_filter():
    user = MagicMock()
    user.tier = Tier.premium
    limit, after = get_fetch_params(user)
    assert limit is None
    assert after is not None
    assert (datetime.now(tz=timezone.utc) - after).days >= 179


# ── YouTube connector ─────────────────────────────────────────────────────────

YOUTUBE_CHANNEL_RESPONSE = {
    "items": [{
        "contentDetails": {
            "relatedPlaylists": {"uploads": "UU_test_playlist_id"}
        }
    }]
}

YOUTUBE_PLAYLIST_RESPONSE = {
    "items": [{
        "snippet": {
            "resourceId": {"videoId": "abc123"},
            "title": "My Video Title",
            "description": "Video description here",
            "publishedAt": "2026-01-15T10:00:00Z",
            "thumbnails": {"medium": {"url": "https://img.youtube.com/thumb.jpg"}},
        }
    }],
    "nextPageToken": None,
}


def test_youtube_normalize_post():
    """fetch_posts returns correct NormalizedPost fields from API response."""
    mock_conn = MagicMock()
    mock_conn.user_id = "user-1"
    mock_conn.access_token = "encrypted-token"
    mock_conn.token_expires_at = None

    mock_user = MagicMock()
    mock_user.tier = Tier.free

    mock_db = MagicMock()
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

    with patch("connectors.youtube.decrypt", return_value="real-access-token"), \
         patch("connectors.youtube.httpx") as mock_httpx:

        ch_resp = MagicMock()
        ch_resp.status_code = 200
        ch_resp.json.return_value = YOUTUBE_CHANNEL_RESPONSE

        pl_resp = MagicMock()
        pl_resp.status_code = 200
        pl_resp.json.return_value = YOUTUBE_PLAYLIST_RESPONSE
        pl_resp.raise_for_status = MagicMock()

        stats_resp = MagicMock()
        stats_resp.is_success = True
        stats_resp.json.return_value = {"items": [{"id": "abc123", "statistics": {"viewCount": "1000", "likeCount": "50", "commentCount": "5"}}]}

        mock_httpx.get.side_effect = [ch_resp, pl_resp, stats_resp]
        ch_resp.raise_for_status = MagicMock()

        from connectors.youtube import fetch_posts
        posts = fetch_posts(mock_conn, mock_db)

    assert len(posts) == 1
    p = posts[0]
    assert p.platform_post_id == "abc123"
    assert p.title == "My Video Title"
    assert p.content == "Video description here"
    assert p.post_type == "video"
    assert p.url == "https://www.youtube.com/watch?v=abc123"
    assert p.thumbnail_url == "https://img.youtube.com/thumb.jpg"
    assert p.view_count == 1000
    assert p.like_count == 50
    assert p.comment_count == 5


def test_youtube_free_tier_stops_at_10():
    """Free tier fetches at most 10 posts."""
    mock_conn = MagicMock()
    mock_conn.user_id = "user-1"
    mock_conn.access_token = "enc"
    mock_conn.token_expires_at = None

    mock_user = MagicMock()
    mock_user.tier = Tier.free

    mock_db = MagicMock()
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

    # Build a playlist response with 15 items
    items = []
    for i in range(15):
        items.append({"snippet": {
            "resourceId": {"videoId": f"vid{i}"},
            "title": f"Video {i}",
            "description": "",
            "publishedAt": "2026-01-15T10:00:00Z",
            "thumbnails": {},
        }})
    playlist_resp_15 = {"items": items, "nextPageToken": None}

    with patch("connectors.youtube.decrypt", return_value="token"), \
         patch("connectors.youtube.httpx") as mock_httpx:

        ch_resp = MagicMock()
        ch_resp.status_code = 200
        ch_resp.json.return_value = YOUTUBE_CHANNEL_RESPONSE
        ch_resp.raise_for_status = MagicMock()

        pl_resp = MagicMock()
        pl_resp.status_code = 200
        pl_resp.json.return_value = playlist_resp_15
        pl_resp.raise_for_status = MagicMock()

        stats_resp = MagicMock()
        stats_resp.is_success = True
        stats_resp.json.return_value = {"items": []}

        mock_httpx.get.side_effect = [ch_resp, pl_resp, stats_resp]

        from connectors.youtube import fetch_posts
        posts = fetch_posts(mock_conn, mock_db)

    assert len(posts) == 10


def test_youtube_refresh_token_called_in_fetch(monkeypatch):
    """fetch_posts calls refresh_token_if_needed before using the token."""
    mock_conn = MagicMock()
    mock_conn.user_id = "user-1"
    mock_conn.access_token = "enc"
    mock_conn.token_expires_at = None

    mock_user = MagicMock()
    mock_user.tier = Tier.free
    mock_db = MagicMock()
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

    refresh_calls = []

    def fake_refresh(conn, db):
        refresh_calls.append(True)
        return conn

    with patch("connectors.youtube.refresh_token_if_needed", side_effect=fake_refresh), \
         patch("connectors.youtube.decrypt", return_value="token"), \
         patch("connectors.youtube.httpx") as mock_httpx:

        ch_resp = MagicMock()
        ch_resp.status_code = 200
        ch_resp.json.return_value = YOUTUBE_CHANNEL_RESPONSE
        ch_resp.raise_for_status = MagicMock()

        pl_resp = MagicMock()
        pl_resp.status_code = 200
        pl_resp.json.return_value = YOUTUBE_PLAYLIST_RESPONSE
        pl_resp.raise_for_status = MagicMock()

        stats_resp = MagicMock()
        stats_resp.is_success = True
        stats_resp.json.return_value = {"items": []}

        mock_httpx.get.side_effect = [ch_resp, pl_resp, stats_resp]

        from connectors.youtube import fetch_posts
        fetch_posts(mock_conn, mock_db)

    assert len(refresh_calls) == 1, "refresh_token_if_needed must be called exactly once"


# ── Instagram connector ───────────────────────────────────────────────────────

IG_MEDIA_RESPONSE = {
    "data": [
        {
            "id": "ig_reel_1",
            "caption": "Check out this reel!",
            "media_type": "VIDEO",
            "media_product_type": "REELS",
            "timestamp": "2026-01-20T12:00:00+0000",
            "permalink": "https://www.instagram.com/reel/abc/",
            "thumbnail_url": "https://cdn.instagram.com/thumb.jpg",
        },
        {
            "id": "ig_image_1",
            "caption": "A great photo",
            "media_type": "IMAGE",
            "media_product_type": "FEED",
            "timestamp": "2026-01-18T10:00:00+0000",
            "permalink": "https://www.instagram.com/p/xyz/",
            "thumbnail_url": None,
        },
    ],
    "paging": {},
}


def test_instagram_normalize_posts():
    mock_conn = MagicMock()
    mock_conn.user_id = "user-1"
    mock_conn.access_token = "enc"
    mock_conn.token_expires_at = None
    mock_conn.platform_user_id = "ig_user_123"

    mock_user = MagicMock()
    mock_user.tier = Tier.free

    mock_db = MagicMock()
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

    with patch("connectors.instagram.decrypt", return_value="real-ig-token"), \
         patch("connectors.instagram.httpx") as mock_httpx:

        ig_resp = MagicMock()
        ig_resp.status_code = 200
        ig_resp.json.return_value = IG_MEDIA_RESPONSE
        ig_resp.raise_for_status = MagicMock()
        mock_httpx.get.return_value = ig_resp

        from connectors.instagram import fetch_posts
        posts = fetch_posts(mock_conn, mock_db)

    assert len(posts) == 2
    assert posts[0].post_type == "reel"
    assert posts[0].platform_post_id == "ig_reel_1"
    assert posts[1].post_type == "image"
    assert posts[1].platform_post_id == "ig_image_1"


# ── LinkedIn ZIP parser ───────────────────────────────────────────────────────

def make_linkedin_zip(rows: list[dict]) -> bytes:
    """Helper: build a LinkedIn export ZIP with Shares.csv."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        csv_buf = io.StringIO()
        writer = csv.DictWriter(csv_buf, fieldnames=["Date", "ShareLink", "ShareCommentary", "ShareMediaCategory"])
        writer.writeheader()
        writer.writerows(rows)
        zf.writestr("Shares.csv", csv_buf.getvalue())
    return buf.getvalue()


def test_linkedin_zip_parse():
    rows = [
        {"Date": "2026-01-10T09:00:00", "ShareLink": "https://lnkd.in/abc", "ShareCommentary": "My post", "ShareMediaCategory": "NONE"},
        {"Date": "2026-01-11T10:00:00", "ShareLink": "", "ShareCommentary": "Article share", "ShareMediaCategory": "ARTICLE"},
    ]
    zip_bytes = make_linkedin_zip(rows)

    from connectors.linkedin import parse_zip
    posts = parse_zip(zip_bytes)

    assert len(posts) == 2
    assert posts[0].content == "My post"
    assert posts[0].post_type == "text"
    assert posts[0].url == "https://lnkd.in/abc"
    assert posts[1].post_type == "article"
    assert posts[1].platform_post_id is None


def test_linkedin_zip_missing_csv_raises():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("other.csv", "data")
    from connectors.linkedin import parse_zip
    with pytest.raises(ValueError, match="No Shares.csv"):
        parse_zip(buf.getvalue())


def test_linkedin_zip_bad_file_raises():
    from connectors.linkedin import parse_zip
    with pytest.raises(ValueError, match="valid ZIP"):
        parse_zip(b"not a zip file")
