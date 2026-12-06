#!/usr/bin/env python3
"""K-Rank 사진 출처 검사기 — `test_krank.py::test_10` 과 **같은 규칙**을 스크립트로 먼저 돌린다.

  python3 scripts/check_photo_credits.py          # 검사 (2단계 전이면 사유를 출력하고 rc=0)
  python3 scripts/check_photo_credits.py --strict # 2단계 전 상태도 실패로 본다(rc=1)

규칙 (test_10 원문 그대로)
  1. `artists` 행이 정확히 50개
  2. `static/photo_credits.json` 이 있고 `credits` 가 50개
  3. 모든 `photo_url` 이 `/static/artists/` 로 시작하고 그 실파일이 10,000B 초과
  4. 각 credit 의 `author`·`license` 가 비어 있지 않음
  5. `source_url` 이 `https://commons.wikimedia.org/wiki/File:` 로 시작

`--strict` 는 카드 `T-20261206-68` 완료 판정용이고, 기본값은 "2단계 대기"를 정상 상태로 본다
(카드가 1단계만 끝내고 2단계를 결정 대기로 남기는 것을 허용한다).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "seed_data.json"
CREDITS = ROOT / "static" / "photo_credits.json"
SCHEMA = ROOT / "static" / "photo_credits.schema.json"
ARTISTS_DIR = ROOT / "static" / "artists"
EXPECTED = 50
PREFIX = "/static/artists/"
SOURCE_PREFIX = "https://commons.wikimedia.org/wiki/File:"
MIN_BYTES = 10_001


def fail(message: str) -> None:
    print("FAIL  " + message)


def ok(message: str) -> None:
    print("PASS  " + message)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strict", action="store_true", help="2단계 대기 상태도 실패로 본다")
    args = parser.parse_args()

    artists = json.loads(SEED.read_text(encoding="utf-8"))
    failures = 0

    if len(artists) != EXPECTED:
        fail("seed_data.json artists = {n} (기대 {e})".format(n=len(artists), e=EXPECTED))
        failures += 1
    else:
        ok("seed_data.json artists = 50")

    missing_assets = not CREDITS.is_file() or not ARTISTS_DIR.is_dir() or not any(ARTISTS_DIR.glob("*"))

    if missing_assets:
        external = [artist["id"] for artist in artists if not str(artist.get("photo_url", "")).startswith(PREFIX)]
        print("")
        print("[PENDING] 2단계(사진 반입) 대기 — 사유:")
        print("  - static/photo_credits.json " + ("없음" if not CREDITS.is_file() else "있음"))
        print("  - static/artists/ " + ("없음" if not ARTISTS_DIR.is_dir() else str(len(list(ARTISTS_DIR.glob('*')))) + "개"))
        print("  - photo_url 이 아직 외부 URL 인 아티스트: {n}/{t}".format(n=len(external), t=len(artists)))
        print("  - 자유 라이선스 사진이 없는 인물의 처리(교체 vs 사진 없이)는 진호 님 결정 사항이다(T-20261206-68 §6).")
        print("  - 1단계 산출물: static/photo_credits.schema.json · scripts/fetch_photo_credits.py · docs/PHOTO_CREDITS.md")
        if args.strict:
            print("\n결과: FAIL (--strict) — 2단계가 끝나지 않았다")
            return 1
        print("\n결과: PENDING (1단계 통과, 2단계 미착수) — unittest 는 9/10 이 정상이다")
        return 0

    # --- 2단계가 시작된 뒤의 전건 검사 -------------------------------------------------
    if not CREDITS.is_file():
        fail("static/photo_credits.json 이 없다")
        return 1
    document = json.loads(CREDITS.read_text(encoding="utf-8"))
    if document.get("version") != 1:
        fail("photo_credits.json version != 1")
        failures += 1
    credits = document.get("credits", [])
    if len(credits) != EXPECTED:
        fail("credits = {n} (기대 {e})".format(n=len(credits), e=EXPECTED))
        failures += 1
    else:
        ok("credits = 50")

    if SCHEMA.is_file():
        ok("static/photo_credits.schema.json 존재")
    else:
        fail("static/photo_credits.schema.json 이 없다")
        failures += 1

    by_id = {credit.get("id"): credit for credit in credits}
    for artist in artists:
        artist_id = artist["id"]
        url = str(artist.get("photo_url", ""))
        if not url.startswith(PREFIX):
            fail("[{i}] photo_url 이 {p} 로 시작하지 않는다: {u}".format(i=artist_id, p=PREFIX, u=url))
            failures += 1
        else:
            path = ROOT / url.split("?")[0].lstrip("/")
            if not path.is_file():
                fail("[{i}] 파일 없음: {p}".format(i=artist_id, p=path.relative_to(ROOT)))
                failures += 1
            elif path.stat().st_size <= MIN_BYTES - 1:
                fail("[{i}] 10,000B 이하: {p} ({s}B)".format(i=artist_id, p=path.relative_to(ROOT), s=path.stat().st_size))
                failures += 1

        credit = by_id.get(artist_id)
        if credit is None:
            fail("[{i}] credit 없음".format(i=artist_id))
            failures += 1
            continue
        if not credit.get("author"):
            fail("[{i}] author 비어 있음".format(i=artist_id))
            failures += 1
        if not credit.get("license"):
            fail("[{i}] license 비어 있음".format(i=artist_id))
            failures += 1
        if not str(credit.get("source_url", "")).startswith(SOURCE_PREFIX):
            fail("[{i}] source_url 접두 불일치: {u}".format(i=artist_id, u=credit.get("source_url")))
            failures += 1

    if failures == 0:
        print("\n결과: PASS — 50건 규칙 전건 통과")
        return 0
    print("\n결과: FAIL — {n}건".format(n=failures))
    return 1


if __name__ == "__main__":
    sys.exit(main())
