#!/usr/bin/env python3
"""K-Rank 아티스트 사진 반입기 — 2단계(`T-20261206-68` §5 ③안).

1단계(`static/photo_credits.schema.json` · `scripts/fetch_photo_credits.py` · `docs/PHOTO_CREDITS.md`)가
정한 규칙을 그대로 지키면서, **사람이 확정한 50장 목록**(`docs/photo_plan.json`)만 받아 넣는다.

  python3 scripts/build_artist_photos.py fetch      # Commons 메타데이터 조회 → docs/photo_meta.json (쓰기 없음)
  python3 scripts/build_artist_photos.py fetch --only 14,26   # 일부만 다시 조회
  python3 scripts/build_artist_photos.py build      # 썸네일 내려받기·축소 → static/artists/ + static/photo_credits.json
  python3 scripts/build_artist_photos.py build --update-seed  # + seed_data.json photo_url 갱신
  python3 scripts/build_artist_photos.py check      # 네트워크 0 — 파일·credits·시드 정합 검사(CI 용)

규칙(`test_krank.py::test_10` 과 같다)
  - `photo_url` = `/static/artists/<파일>` 이고 그 파일이 10,000B 초과인 실제 JPEG
  - `photo_credits.json` = `{version:1, credits:[{id, file, author, license, source_url}]}` 50건
  - `source_url` 은 `https://commons.wikimedia.org/wiki/File:` 로 시작
  - 라이선스는 PD·CC0·CC BY·CC BY-SA 만. 스톡(Unsplash)·팬 촬영·출처 불명은 쓰지 않는다.

축소본은 원본을 800px 폭 JPEG(q=82)로 다시 인코딩한 **2차적 저작물**이다. 그래서 credits 에
`modified: "resized 800px jpeg q82"` 를 남기고, CC BY-SA 사진은 같은 라이선스를 그대로 적는다.
"""
from __future__ import annotations

import argparse
import hashlib
import io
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
PLAN = ROOT / "docs" / "photo_plan.json"
META = ROOT / "docs" / "photo_meta.json"
SEED = ROOT / "seed_data.json"
ARTISTS_DIR = ROOT / "static" / "artists"
CREDITS = ROOT / "static" / "photo_credits.json"

USER_AGENT = "KRankPhotoCredits/1.0 (photo credit verification; https://github.com/jinhohyun/krank)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SOURCE_PREFIX = "https://commons.wikimedia.org/wiki/File:"
GAP_SECONDS = 0.9
RETRIES = 4
MAX_WIDTH = 800
JPEG_QUALITY = 82
MIN_BYTES = 10_001

ALLOWED_LICENSE = re.compile(
    r"^(public domain|pd|cc0|cc by( |-sa)?[ -]?\d(\.\d)?( [a-z]{2})?|cc by-sa \d(\.\d)? [a-z]{2})$", re.I
)
NOT_A_PHOTO = re.compile(r"(logo|wordmark|emblem|signature|seal|map|symbol|icon)", re.I)
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}

_last = [0.0]


def api(params: dict[str, str]) -> dict[str, Any]:
    gap = time.time() - _last[0]
    if gap < GAP_SECONDS:
        time.sleep(GAP_SECONDS - gap)
    _last[0] = time.time()
    url = COMMONS_API + "?" + urllib.parse.urlencode(dict(params, format="json"))
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    delay = 3.0
    for _ in range(RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            wait = error.headers.get("Retry-After")
            time.sleep(float(wait) if wait and wait.isdigit() else delay)
            delay *= 2
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("Wikimedia API did not answer: " + url)


def strip_html(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", value or "")).strip()


def image_info(filename: str) -> dict[str, Any] | None:
    payload = api(
        {
            "action": "query",
            "titles": "File:" + filename,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": str(MAX_WIDTH * 2),
        }
    )
    for page in payload.get("query", {}).get("pages", {}).values():
        if "missing" in page or "imageinfo" not in page:
            return None
        info = page["imageinfo"][0]
        meta = info.get("extmetadata", {})
        return {
            "commons_file": filename,
            "bytes": int(info.get("size", 0)),
            "mime": info.get("mime", ""),
            "width": int(info.get("width", 0)),
            "height": int(info.get("height", 0)),
            "url": info.get("url", ""),
            "thumb_url": info.get("thumburl", ""),
            "source_url": info.get("descriptionurl", ""),
            "author": strip_html(meta.get("Artist", {}).get("value", "")),
            "license": strip_html(meta.get("LicenseShortName", {}).get("value", "")),
            "license_url": strip_html(meta.get("LicenseUrl", {}).get("value", "")),
            "description": strip_html(meta.get("ImageDescription", {}).get("value", ""))[:300],
        }
    return None


def rejection(info: dict[str, Any] | None) -> str | None:
    if info is None:
        return "commons-metadata-missing"
    if not info["source_url"].startswith(SOURCE_PREFIX):
        return "not-on-commons"
    if info["mime"] not in ALLOWED_MIME:
        return "not-a-bitmap-photo (" + info["mime"] + ")"
    if NOT_A_PHOTO.search(info["commons_file"]) or NOT_A_PHOTO.search(info["description"][:120]):
        return "logo-or-non-photo"
    if info["bytes"] <= 10_000:
        return "under-10KB (" + str(info["bytes"]) + "B)"
    if not info["author"]:
        return "author-missing"
    if not ALLOWED_LICENSE.match(info["license"]):
        return "license-not-free (" + (info["license"] or "none") + ")"
    if not info["thumb_url"]:
        return "no-thumbnail-url"
    return None


def slug(text: str, artist_id: int) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "artist"
    return "{:02d}-{}".format(artist_id, cleaned[:40])


def load_plan() -> list[dict[str, Any]]:
    return json.loads(PLAN.read_text(encoding="utf-8"))


def load_meta() -> dict[str, Any]:
    if META.is_file():
        return json.loads(META.read_text(encoding="utf-8"))
    return {"version": 1, "fetched_at": "", "rows": []}


def fetch(only: set[int] | None) -> int:
    plan = load_plan()
    meta = load_meta()
    rows = {int(row["id"]): row for row in meta.get("rows", [])}
    failures = 0
    for item in plan:
        if only and int(item["id"]) not in only:
            continue
        info = image_info(item["commons_file"])
        reason = rejection(info)
        row = dict(info or {"commons_file": item["commons_file"]})
        row.update({"id": int(item["id"]), "artist": item["name"], "why": item.get("why", ""), "rejected": reason})
        rows[int(item["id"])] = row
        state = "OK " if reason is None else "FAIL " + reason
        print("{:>2} {:<18} {:<34} {}".format(item["id"], item["name"][:18], (row.get("license") or "-")[:34], state), flush=True)
        if reason:
            failures += 1
    meta = {"version": 1, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": [rows[key] for key in sorted(rows)]}
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", META.relative_to(ROOT), "rows:", len(rows), "failures:", failures)
    return 1 if failures else 0


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def encode_jpeg(raw: bytes) -> bytes:
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as image:
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[3])
        picture = background
        if picture.width > MAX_WIDTH:
            height = round(picture.height * MAX_WIDTH / picture.width)
            picture = picture.resize((MAX_WIDTH, height), Image.LANCZOS)
        out = io.BytesIO()
        picture.save(out, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        return out.getvalue()


def build(update_seed: bool) -> int:
    plan = load_plan()
    meta = load_meta()
    rows = {int(row["id"]): row for row in meta.get("rows", [])}
    seed_rows = {int(artist["id"]): artist for artist in json.loads(SEED.read_text(encoding="utf-8"))}
    credits: list[dict[str, Any]] = []
    failures: list[str] = []
    ARTISTS_DIR.mkdir(parents=True, exist_ok=True)
    for item in plan:
        artist_id = int(item["id"])
        row = rows.get(artist_id)
        if not row or row.get("rejected"):
            failures.append("{} {} — {}".format(artist_id, item["name"], (row or {}).get("rejected", "no metadata")))
            continue
        english = (seed_rows.get(artist_id) or {}).get("name_en") or item["name"]
        name = slug(english, artist_id)
        target = ARTISTS_DIR / (name + ".jpg")
        raw = download(row["thumb_url"])
        image = encode_jpeg(raw)
        target.write_bytes(image)
        if len(image) <= MIN_BYTES:
            failures.append("{} {} — encoded under 10KB".format(artist_id, item["name"]))
            continue
        credits.append(
            {
                "id": artist_id,
                "artist": item["name"],
                "file": "static/artists/" + target.name,
                "author": row["author"],
                "license": row["license"],
                "license_url": row.get("license_url", ""),
                "source_url": row["source_url"],
                "commons_file": row["commons_file"],
                "modified": "resized {}px jpeg q{}".format(MAX_WIDTH, JPEG_QUALITY),
                "sha256": hashlib.sha256(image).hexdigest(),
                "bytes": len(image),
            }
        )
        print("{:>2} {:<18} {:>7}B  {}".format(artist_id, item["name"][:18], len(image), target.name), flush=True)

    if failures:
        print("\n중단 — 아래 {}건이 규칙을 통과하지 못했습니다:".format(len(failures)), file=sys.stderr)
        for line in failures:
            print("  " + line, file=sys.stderr)
        print("static/photo_credits.json 은 쓰지 않았습니다.", file=sys.stderr)
        return 2

    CREDITS.write_text(json.dumps({"version": 1, "credits": credits}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\nwrote", CREDITS.relative_to(ROOT), "credits:", len(credits))
    render_page(credits)

    if update_seed:
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        by_id = {row["id"]: row for row in credits}
        updated = 0
        for artist in seed:
            row = by_id.get(int(artist["id"]))
            if row:
                artist["photo_url"] = "/" + row["file"]
                updated += 1
        SEED.write_text(json.dumps(seed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("updated", SEED.relative_to(ROOT), "photo_url for", updated, "artists")
    return 0


def html_escape(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_page(credits: list[dict[str, Any]]) -> None:
    """`methodology.html` 의 PHOTO_CREDITS 구역을 credits 로 다시 쓴다(JS 0 · 색인 가능)."""
    page = ROOT / "static" / "methodology.html"
    text = page.read_text(encoding="utf-8")
    begin = "<!-- PHOTO_CREDITS:BEGIN"
    end = "<!-- PHOTO_CREDITS:END -->"
    start = text.find(begin)
    stop = text.find(end)
    if start < 0 or stop < 0 or stop < start:
        raise SystemExit("methodology.html 에 PHOTO_CREDITS 표식이 없습니다")
    start_line_end = text.find("\n", start) + 1
    items = []
    for row in credits:
        license_link = row.get("license_url") or "https://creativecommons.org/licenses/"
        items.append(
            '        <li><a class="text-slate-300 hover:text-pink-400" href="{source}" rel="noopener nofollow">{artist}</a>'
            " · {author} · <a class=\"text-slate-500 hover:text-pink-400\" href=\"{license_url}\" rel=\"noopener nofollow\">{license}</a></li>".format(
                source=html_escape(row["source_url"]),
                artist=html_escape(row.get("artist") or row.get("id")),
                author=html_escape(row["author"]),
                license_url=html_escape(license_link),
                license=html_escape(row["license"]),
            )
        )
    block = [
        "    <section id=\"photoCredits\" class=\"bg-slate-900/90 border border-slate-800 rounded-3xl p-8 space-y-4 shadow-2xl\">",
        '      <h2 class="text-xl font-bold text-slate-100">📷 사진 출처 · Photo credits</h2>',
        '      <p class="text-xs text-slate-400 leading-relaxed">',
        "        아티스트 사진 50장은 Wikimedia Commons 에서 <strong>자유 라이선스(Public domain · CC0 · CC BY · CC BY-SA)</strong>로",
        "        공개된 파일만 골라 800px JPEG 로 줄여 씁니다. 아래에 아티스트 · 저작자 · 라이선스 · 원본 주소를 적습니다.",
        "        사진은 인물 소개용이며 K-Score 계산에 쓰이지 않습니다.",
        "      </p>",
        '      <ul class="grid grid-cols-1 gap-x-6 gap-y-1.5 text-[11px] leading-relaxed text-slate-400 sm:grid-cols-2">',
        "\n".join(items),
        "      </ul>",
        "    </section>",
    ]
    page.write_text(text[:start_line_end] + "\n".join(block) + "\n    " + text[stop:], encoding="utf-8")
    print("wrote methodology.html photo credits:", len(credits))


def check() -> int:
    """네트워크 0 — 저장소 안의 파일·credits·시드가 서로 맞는지만 본다."""
    problems: list[str] = []
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    credits_payload = json.loads(CREDITS.read_text(encoding="utf-8")) if CREDITS.is_file() else {"credits": []}
    credits = credits_payload.get("credits", [])
    by_id = {int(row["id"]): row for row in credits}
    if len(seed) != 50:
        problems.append("seed artists = {}".format(len(seed)))
    if len(credits) != 50:
        problems.append("credits = {}".format(len(credits)))
    seen_files: dict[str, int] = {}
    for artist in seed:
        artist_id = int(artist["id"])
        row = by_id.get(artist_id)
        if row is None:
            problems.append("{} {} — credit missing".format(artist_id, artist.get("name")))
            continue
        url = artist.get("photo_url", "")
        if not url.startswith("/static/artists/"):
            problems.append("{} — photo_url not local: {}".format(artist_id, url))
            continue
        path = ROOT / url.lstrip("/")
        if not path.is_file():
            problems.append("{} — file missing: {}".format(artist_id, url))
            continue
        size = path.stat().st_size
        if size <= 10_000:
            problems.append("{} — file {}B <= 10KB".format(artist_id, size))
        if path.read_bytes()[:2] != b"\xff\xd8":
            problems.append("{} — not a JPEG: {}".format(artist_id, url))
        if url in seen_files:
            problems.append("{} — photo_url shared with {}".format(artist_id, seen_files[url]))
        seen_files[url] = artist_id
        for key in ("author", "license", "source_url"):
            if not str(row.get(key, "")).strip():
                problems.append("{} — credit {} empty".format(artist_id, key))
        if not str(row.get("source_url", "")).startswith(SOURCE_PREFIX):
            problems.append("{} — source not on commons: {}".format(artist_id, row.get("source_url")))
    for name in ("logo", "wordmark"):
        for path in ARTISTS_DIR.glob("*"):
            if name in path.name.lower():
                problems.append("non-photo file in static/artists: " + path.name)
    print("credits:", len(credits), "• files:", len(list(ARTISTS_DIR.glob("*"))) if ARTISTS_DIR.is_dir() else 0,
          "• total bytes:", sum(p.stat().st_size for p in ARTISTS_DIR.glob("*")) if ARTISTS_DIR.is_dir() else 0)
    if problems:
        print("\nFAIL — {}건".format(len(problems)), file=sys.stderr)
        for line in problems:
            print("  " + line, file=sys.stderr)
        return 1
    print("OK — 50명 사진·출처·시드 정합")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    fetch_parser = sub.add_parser("fetch", help="Commons 메타데이터 조회")
    fetch_parser.add_argument("--only", metavar="IDS")
    build_parser = sub.add_parser("build", help="썸네일 내려받기·축소·credits 작성")
    build_parser.add_argument("--update-seed", action="store_true")
    sub.add_parser("page", help="methodology.html 사진 출처 구역만 다시 그린다(내려받기 없 음)")
    sub.add_parser("check", help="네트워크 0 정합 검사")
    args = parser.parse_args()

    if args.command == "fetch":
        only = {int(value) for value in args.only.split(",")} if args.only else None
        return fetch(only)
    if args.command == "build":
        return build(args.update_seed)
    if args.command == "page":
        render_page(json.loads(CREDITS.read_text(encoding="utf-8"))["credits"])
        return 0
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
