#!/usr/bin/env python3
"""K-Rank 사진 출처 수집기 — Wikimedia Commons 에서 **자유 라이선스가 명시된 사진만** 고른다.

`test_krank.py::test_10` 이 요구하는 것과 같은 규칙을 쓴다:
  - `static/photo_credits.json` = `{version:1, credits:[{id, file, author, license, source_url}]}`
  - 각 아티스트의 `photo_url` 은 `/static/artists/<파일명>` 이고 그 파일이 10,000B 초과
  - credit 의 `author`·`license` 가 비어 있지 않고 `source_url` 이 `https://commons.wikimedia.org/wiki/File:` 로 시작

기본은 **모의 실행(dry-run)** 이다. 아무 파일도 쓰지 않고 50명 표만 출력한다.
  python3 scripts/fetch_photo_credits.py                      # 표만 출력
  python3 scripts/fetch_photo_credits.py --only 1,2,3          # 일부만(레이트리밋 때 쪼개서)
  python3 scripts/fetch_photo_credits.py --json out.json       # 표를 JSON 으로 저장
  python3 scripts/fetch_photo_credits.py --download --update-seed   # 2단계 — 진호 님 결정 뒤에만

판정 규칙
  - **confirmed**: 그 아티스트의 위키백과 문서(한국어 → 영어) 대표 이미지가 Commons 에 있고,
    사진(JPEG/PNG/WebP)·10,000B 초과·로고 아님·저작자와 라이선스가 명시된 자유 라이선스일 때만.
  - **review**: 대표 이미지는 못 찾았지만 Commons 검색에 후보가 있는 경우. **자동 채택 금지** —
    동명이인·다른 대상을 물어올 수 있어서다(실제로 `TREASURE` 검색은 중세 은화 사진을 물어왔다).
  - **missing**: 둘 다 없음.

금지: 스톡·검색 이미지로 출처를 꾸미기, Unsplash URL, 라이선스 불명 파일, 로고·비사진.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "seed_data.json"
STATIC = ROOT / "static"
ARTISTS_DIR = STATIC / "artists"
CREDITS = STATIC / "photo_credits.json"

USER_AGENT = "KRankPhotoCredits/1.0 (photo credit verification; https://github.com/jinhohyun/krank)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
KO_API = "https://ko.wikipedia.org/w/api.php"
EN_API = "https://en.wikipedia.org/w/api.php"
SOURCE_PREFIX = "https://commons.wikimedia.org/wiki/File:"

REQUEST_GAP_SECONDS = 0.9   # Wikimedia 예절: 초당 1회 미만
RETRIES = 4

ALLOWED_LICENSE = re.compile(
    r"^(public domain|pd|cc0|cc by( |-sa)?[ -]?\d(\.\d)?( [a-z]{2})?|cc by-sa \d(\.\d)? [a-z]{2})$", re.I
)
NOT_A_PHOTO = re.compile(r"(logo|wordmark|emblem|signature|seal|map|symbol|icon)", re.I)
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
MIN_BYTES = 10_001  # test_10 과 같은 기준(>10,000B)

_LAST_CALL = [0.0]


def _throttle() -> None:
    gap = time.time() - _LAST_CALL[0]
    if gap < REQUEST_GAP_SECONDS:
        time.sleep(REQUEST_GAP_SECONDS - gap)
    _LAST_CALL[0] = time.time()


def api(base: str, params: dict[str, str]) -> dict[str, Any]:
    query = dict(params)
    query["format"] = "json"
    url = base + "?" + urllib.parse.urlencode(query)
    delay = 3.0
    for attempt in range(RETRIES):
        _throttle()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            retry_after = error.headers.get("Retry-After")
            wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
            time.sleep(wait)
            delay *= 2
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("Wikimedia API did not answer after " + str(RETRIES) + " tries: " + url)


def strip_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", "", value or "")
    return re.sub(r"\s+", " ", text).strip()


def lead_image(base: str, title: str) -> str | None:
    payload = api(base, {"action": "query", "prop": "pageimages", "piprop": "name", "redirects": "1", "titles": title})
    for page in payload.get("query", {}).get("pages", {}).values():
        if "missing" in page:
            continue
        name = page.get("pageimage")
        if name:
            return name
    return None


def commons_search(term: str, limit: int = 5) -> list[str]:
    payload = api(
        COMMONS_API,
        {"action": "query", "list": "search", "srsearch": term + " filetype:bitmap", "srnamespace": "6", "srlimit": str(limit)},
    )
    return [hit["title"].split(":", 1)[1] for hit in payload.get("query", {}).get("search", [])]


def image_info(filename: str) -> dict[str, Any] | None:
    payload = api(
        COMMONS_API,
        {"action": "query", "titles": "File:" + filename, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata"},
    )
    for page in payload.get("query", {}).get("pages", {}).values():
        if "missing" in page or "imageinfo" not in page:
            return None
        info = page["imageinfo"][0]
        meta = info.get("extmetadata", {})
        return {
            "filename": filename,
            "bytes": int(info.get("size", 0)),
            "mime": info.get("mime", ""),
            "width": int(info.get("width", 0)),
            "height": int(info.get("height", 0)),
            "url": info.get("url", ""),
            "source_url": info.get("descriptionurl", ""),
            "author": strip_html(meta.get("Artist", {}).get("value", "")),
            "license": strip_html(meta.get("LicenseShortName", {}).get("value", "")),
            "license_url": strip_html(meta.get("LicenseUrl", {}).get("value", "")),
            "description": strip_html(meta.get("ImageDescription", {}).get("value", ""))[:300],
        }
    return None


def rejection_reason(info: dict[str, Any] | None) -> str | None:
    if info is None:
        return "commons-metadata-missing"
    if not info["source_url"].startswith(SOURCE_PREFIX):
        return "not-on-commons"
    if info["mime"] not in ALLOWED_MIME:
        return "not-a-bitmap-photo (" + info["mime"] + ")"
    if NOT_A_PHOTO.search(info["filename"]) or NOT_A_PHOTO.search(info["description"][:120]):
        return "logo-or-non-photo"
    if info["bytes"] <= 10_000:
        return "under-10KB (" + str(info["bytes"]) + "B)"
    if not info["author"]:
        return "author-missing"
    if not ALLOWED_LICENSE.match(info["license"]):
        return "license-not-free (" + (info["license"] or "none") + ")"
    return None


def lead_candidates(artist: dict[str, Any]) -> list[str]:
    """문서 대표 이미지만 — 자동 채택해도 되는 유일한 출처."""
    seen: list[str] = []
    english = artist.get("name_en", "")
    titles = [artist["name"], english]
    if english:
        # 문서 제목이 동명이곡·동명 문서와 겹칠 때 흔한 구분자 두 개만 더 시도한다.
        titles += [english + " (group)", english + " (band)"]
    for name in titles:
        if not name:
            continue
        for base in (KO_API, EN_API):
            try:
                found = lead_image(base, name)
            except RuntimeError:
                continue
            if found and found not in seen:
                seen.append(found)
    return seen


def pick(artist: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    reasons: list[str] = []
    for filename in lead_candidates(artist):
        info = image_info(filename)
        reason = rejection_reason(info)
        if reason is None:
            return info, reasons, []
        reasons.append(filename + ": " + reason)
    return None, reasons, []


def review_candidates(artist: dict[str, Any]) -> list[str]:
    try:
        return commons_search(artist.get("name_en") or artist["name"])
    except RuntimeError:
        return []


def slug(text: str, artist_id: int) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "artist"
    return str(artist_id) + "-" + cleaned[:40]


def extension_for(info: dict[str, Any]) -> str:
    return {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[info["mime"]]


def download(url: str, target: Path) -> int:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return len(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--download", action="store_true", help="사진을 받아 static/artists/ 에 넣고 credits 를 쓴다(2단계, 승인 필요)")
    parser.add_argument("--update-seed", action="store_true", help="seed_data.json 의 photo_url 을 /static/artists/<파일명> 로 바꾼다")
    parser.add_argument("--json", metavar="PATH", help="50명 표를 JSON 으로 저장")
    parser.add_argument("--only", metavar="IDS", help="쉼표로 구분한 아티스트 id 만 처리")
    parser.add_argument("--no-review", action="store_true", help="사진 없는 인물의 Commons 검색 후보 조회를 생략(호출 절약)")
    args = parser.parse_args()

    artists = json.loads(SEED.read_text(encoding="utf-8"))
    if args.only:
        wanted = {int(value) for value in args.only.split(",")}
        artists = [artist for artist in artists if artist["id"] in wanted]

    rows: list[dict[str, Any]] = []
    for artist in artists:
        info, reasons, _ = pick(artist)
        row: dict[str, Any] = {
            "id": artist["id"],
            "name": artist["name"],
            "name_en": artist.get("name_en", ""),
            "status": "confirmed" if info else "missing",
            "file": "",
            "author": "",
            "license": "",
            "source_url": "",
            "bytes": 0,
            "rejected": reasons,
            "review": [],
        }
        if info:
            target_name = slug(artist.get("name_en") or artist["name"], artist["id"]) + extension_for(info)
            row.update(
                {
                    "file": "static/artists/" + target_name,
                    "filename": info["filename"],
                    "author": info["author"],
                    "license": info["license"],
                    "license_url": info["license_url"],
                    "source_url": info["source_url"],
                    "bytes": info["bytes"],
                    "width": info["width"],
                    "height": info["height"],
                }
            )
            if args.download:
                written = download(info["url"], ROOT / row["file"])
                row["downloaded_bytes"] = written
                if written <= MIN_BYTES:
                    row["status"] = "download-too-small"
        elif not args.no_review:
            row["review"] = review_candidates(artist)
            if row["review"]:
                row["status"] = "review"
        rows.append(row)
        print(
            "{id:>2} {name:<18} {status:<10} {license:<14} {file}".format(
                id=row["id"], name=row["name"][:18], status=row["status"], license=row["license"][:14], file=row.get("filename", "")
            ),
            flush=True,
        )

    confirmed = [row for row in rows if row["status"] == "confirmed"]
    print("\n확인 {c} / 전체 {n} · 검토 필요 {r} · 없음 {m}".format(
        c=len(confirmed), n=len(rows),
        r=len([row for row in rows if row["status"] == "review"]),
        m=len([row for row in rows if row["status"] == "missing"])))

    if args.json:
        Path(args.json).write_text(json.dumps({"version": 1, "rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.download:
        credits = {
            "version": 1,
            "credits": [
                {
                    "id": row["id"],
                    "file": row["file"],
                    "author": row["author"],
                    "license": row["license"],
                    "license_url": row.get("license_url", ""),
                    "source_url": row["source_url"],
                }
                for row in confirmed
            ],
        }
        CREDITS.write_text(json.dumps(credits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("wrote", CREDITS.relative_to(ROOT), "credits:", len(credits["credits"]))
        if args.update_seed:
            by_id = {row["id"]: row for row in confirmed}
            for artist in artists:
                row = by_id.get(artist["id"])
                if row:
                    artist["photo_url"] = "/" + row["file"]
            SEED.write_text(json.dumps(artists, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("updated", SEED.relative_to(ROOT), "photo_url for", len(by_id), "artists")
        if len(confirmed) < len(rows):
            print("경고: 사진이 없는 아티스트가 있다 — test_10 은 아직 10/10 이 아니다(진호 님 결정 필요)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
