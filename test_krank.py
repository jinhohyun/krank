"""Comprehensive Unit & Integration Tests for K-Rank (50 Artists & Global i18n)"""

import unittest
import json
from pathlib import Path
from fastapi.testclient import TestClient

from app import app
from database import init_db, get_db
from scoring import calculate_kscore, calculate_tier

class TestKRankGlobal(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    def setUp(self):
        # Clear cheer logs for predictable anti-duplicate tests
        conn = get_db()
        with conn:
            conn.execute("DELETE FROM cheer_logs")
            conn.execute("DELETE FROM post_logs")
            conn.execute("DELETE FROM fan_discussions")
        conn.close()

    def test_01_scoring_algorithm(self):
        stats = {
            "music_stream": 100.0,
            "album_sales": 100.0,
            "youtube_views": 100.0,
            "sns_growth": 100.0,
            "google_buzz": 100.0,
            "fandom_power": 100.0
        }
        score = calculate_kscore(stats)
        self.assertEqual(score, 100.0)
        self.assertEqual(calculate_tier(score), "S+")

    def test_02_50_artists_database_integrity(self):
        conn = get_db()
        with conn:
            cur = conn.cursor()
            rows = cur.execute("SELECT COUNT(*) FROM artists").fetchone()
            self.assertEqual(rows[0], 50, "Database should contain exactly 50 production artists")

    def test_03_api_artists_filtering_and_sorting(self):
        res = self.client.get("/api/artists?sort=music")
        self.assertEqual(res.status_code, 200)
        artists = res.json()
        self.assertEqual(len(artists), 50)
        self.assertGreaterEqual(artists[0]["stats"]["music_stream"], artists[-1]["stats"]["music_stream"])

        # Generation Filter Test
        res_gen = self.client.get("/api/artists?gen=5세대")
        self.assertEqual(res_gen.status_code, 200)
        gen5_artists = res_gen.json()
        self.assertTrue(all(a["generation"] == "5세대" for a in gen5_artists))

    def test_04_anti_duplicate_cheer_prevention(self):
        # 1st Cheer
        res1 = self.client.post("/api/artists/1/cheer")
        self.assertEqual(res1.status_code, 200)
        self.assertIn("krank_vid", res1.cookies)

        # 2nd Duplicate Cheer attempt (same client/cookie)
        res2 = self.client.post("/api/artists/1/cheer", cookies=res1.cookies)
        self.assertEqual(res2.status_code, 409)

    def test_05_methodology_page_serving(self):
        res = self.client.get("/methodology")
        self.assertEqual(res.status_code, 200)
        self.assertIn("K-Score 6-Axis Formula & Methodology", res.text)

    def test_06_feedback_submission(self):
        res = self.client.post("/api/feedback", json={
            "category": "기능제안",
            "content": "K-Rank global i18n support is awesome!",
            "email": "global@example.com"
        })
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "success")

    def test_07_discussion_rate_limit(self):
        """공개 토론 도배 방지: 10분 5건까지, 6번째는 429."""
        for i in range(5):
            res = self.client.post("/api/artists/1/discussions", json={
                "author": "팬", "content": f"응원합니다 {i}"
            })
            self.assertEqual(res.status_code, 200, res.text)
        res = self.client.post("/api/artists/1/discussions", json={
            "author": "팬", "content": "여섯번째"
        })
        self.assertEqual(res.status_code, 429)
        self.assertIn("Retry-After", res.headers)

    def test_08_discussion_validation_and_tag_strip(self):
        """200자 상한·태그 제거: 저장 전에 서버가 정규화한다."""
        too_long = self.client.post("/api/artists/2/discussions", json={"content": "x" * 201})
        self.assertEqual(too_long.status_code, 400)

        res = self.client.post("/api/artists/2/discussions", json={
            "author": "<b>팬</b>", "content": "<script>alert(1)</script>안녕"
        })
        self.assertEqual(res.status_code, 200, res.text)
        conn = get_db()
        row = conn.execute(
            "SELECT author, content FROM fan_discussions WHERE artist_id = 2 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        conn.close()
        self.assertNotIn("<", row["author"])
        self.assertNotIn("<", row["content"])
        self.assertEqual(row["content"], "alert(1)안녕")

    def test_09_discussion_unknown_artist_404(self):
        res = self.client.post("/api/artists/99999/discussions", json={"content": "응원"})
        self.assertEqual(res.status_code, 404)

    def test_10_artist_photo_files_and_credits(self):
        conn = get_db()
        with conn:
            rows = conn.execute("SELECT id, photo_url FROM artists ORDER BY id").fetchall()
        self.assertEqual(len(rows), 50, "Database should still contain 50 artists")

        credits_path = Path("static") / "photo_credits.json"
        self.assertTrue(credits_path.is_file(), "photo credits file is missing")
        credits = json.loads(credits_path.read_text(encoding="utf-8")).get("credits", [])
        self.assertEqual(len(credits), 50, "Every artist needs a photo credit")

        for row in rows:
            url = row["photo_url"] or ""
            self.assertTrue(url.startswith("/static/artists/"), url)
            relative = url.split("?")[0].lstrip("/")
            path = Path(relative)
            self.assertTrue(path.is_file(), relative)
            self.assertGreater(path.stat().st_size, 10000, relative)

        for credit in credits:
            self.assertTrue(credit.get("author"), "author missing for " + str(credit.get("id")))
            self.assertTrue(credit.get("license"), "license missing for " + str(credit.get("id")))
            source = str(credit.get("source_url", ""))
            self.assertTrue(source.startswith("https://commons.wikimedia.org/wiki/File:"), source)

    def test_11_photo_credits_regression(self):
        """2단계 반입 뒤 회귀 — 출처·용량·중복·스톡 잔존을 저장소 안에서만 검사한다(T-20261206-99).

        test_10 은 "50장이 있고 출처가 붙었다"까지만 본다. 이 테스트는 그 뒤에 조용히
        되돌아가기 쉬운 것들을 고정한다: Unsplash 스톡 URL 복귀, 원본 대용량 커밋,
        같은 사진 재사용, 파일과 credits 불일치, 자유 라이선스 밖 표기.
        """
        import hashlib
        import re

        allowed = re.compile(
            r"^(public domain|pd|cc0|cc by( |-sa)?[ -]?\d(\.\d)?( [a-z]{2})?|cc by-sa \d(\.\d)? [a-z]{2})$",
            re.I,
        )
        seed = json.loads(Path("seed_data.json").read_text(encoding="utf-8"))
        credits = json.loads((Path("static") / "photo_credits.json").read_text(encoding="utf-8"))["credits"]

        self.assertEqual(len(seed), 50, "seed must keep 50 artists")
        self.assertEqual(len(credits), 50, "one credit per artist")
        self.assertEqual(sorted(int(c["id"]) for c in credits), list(range(1, 51)), "credit ids must be 1..50 once each")
        self.assertEqual(sorted(int(a["id"]) for a in seed), list(range(1, 51)), "artist ids must be 1..50 once each")

        by_id = {int(c["id"]): c for c in credits}
        files = {}
        for artist in seed:
            url = str(artist.get("photo_url", ""))
            self.assertTrue(url.startswith("/static/artists/"), "stock or remote photo_url survived: " + url)
            self.assertNotIn("unsplash", url.lower())
            path = Path(url.lstrip("/"))
            self.assertTrue(path.is_file(), url)
            size = path.stat().st_size
            self.assertGreater(size, 10_000, url)
            self.assertLess(size, 600_000, "original committed instead of resized: " + url)
            self.assertEqual(path.read_bytes()[:2], b"\xff\xd8", "not a JPEG: " + url)
            self.assertNotIn(url, files, "two artists share one photo: " + url)
            files[url] = int(artist["id"])

            credit = by_id[int(artist["id"])]
            self.assertEqual(credit.get("file"), url.lstrip("/"), "credit file must match photo_url")
            self.assertTrue(allowed.match(str(credit.get("license", ""))), credit.get("license"))
            self.assertNotRegex(str(credit.get("author", "")), r"^\s*$", "author empty")
            self.assertTrue(str(credit.get("source_url", "")).startswith("https://commons.wikimedia.org/wiki/File:"))
            if "sha256" in credit:
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), credit["sha256"], "file changed under credits: " + url)

        self.assertEqual(len(files), 50, "50 distinct photo files")
        self.assertEqual(len(list((Path("static") / "artists").glob("*.jpg"))), 50, "no orphan photo files")

        # CC BY 의무 — 저작자·라이선스·원본 주소가 사용자에게 닿아야 한다(방법론 페이지에 정적 렌더)
        page = (Path("static") / "methodology.html").read_text(encoding="utf-8")
        for credit in credits:
            self.assertIn(credit["source_url"], page, "attribution not on methodology page: " + str(credit["id"]))
            self.assertIn(credit["author"], page)
        self.assertIn('id="photoCredits"', page)

if __name__ == "__main__":
    unittest.main()
