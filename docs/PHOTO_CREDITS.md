# K-Rank 사진 출처 — 50명 목록표와 반입 절차 (`T-20261206-68` 1단계 → `T-20261206-99` 2단계 완료)

> **2단계 완료(2026-12-06)** — `static/artists/` 50장 · `static/photo_credits.json` 50건 · `seed_data.json` `photo_url` 50/50 로컬 · `test_krank` **11/11**.
> 1단계가 정한 규칙(공식 문서 대표 이미지 · Commons · 자유 라이선스 · 10KB 초과 · 로고 아님)은 그대로이고, 사진이 없던 4명(14·26·34·50)은 §4에서 사람이 파일을 지정했다.
> 측정 2026-12-06 · Wikimedia Commons API(`action=query&prop=imageinfo&iiprop=extmetadata`) 실조회.
> 코드: `scripts/build_artist_photos.py`(반입·검사) · `scripts/fetch_photo_credits.py`(1단계 수집) · `scripts/check_photo_credits.py`(1단계 검증) · `docs/photo_plan.json`(확정한 50장) · `docs/photo_meta.json`(조회 원장) · `static/photo_credits.schema.json`

## 1. 지금 상태

| 항목 | 값 |
| --- | --- |
| `test_krank.py` | **11/11** (`test_10` 통과 · `test_11` 신규) |
| `static/photo_credits.json` | **50건** — 저작자 26명 · 출처 URL 50개 모두 다름 |
| `static/artists/` | **50장 · 3,594,457B(3.6MB)** · 최소 39,853B · 최대 145,981B · 평균 71,889B |
| `seed_data.json` 50명 `photo_url` | **50/50 `/static/artists/…jpg`** (Unsplash 0) |
| 라이선스 | CC BY 3.0 36 · CC BY 4.0 10 · CC BY 2.0 2 · Public domain 1 · **CC BY-SA 2.0 kr 1**(47 선미) |
| 사진 출처 표시 | `static/methodology.html` 의 `#photoCredits` 구역에 50건 정적 렌더(JS 0) |

`test_10` 은 "파일만 만들어 통과"시킬 수 없다 — 실제 사진 50장(각 10,000B 초과)과 `photo_url` 변경이 함께 필요하다. 2단계에서 둘 다 했고, 원본(최대 13MB PNG)을 그대로 커밋하지 않고 **800px JPEG(q=82)** 로 줄여 넣었다. 줄인 사본은 2차적 저작물이라 credits 에 `modified` 를 남겼고, CC BY-SA 사진은 같은 라이선스를 그대로 표기한다.

## 2. 판정 규칙 (스크립트가 강제하는 것)

1. 그 아티스트의 **위키백과 문서(한국어 → 영어 → `<이름> (group)`/`(band)`)의 대표 이미지**만 자동 채택한다. 전문 검색 결과는 채택하지 않는다 — 아래 §4 참조.
2. 그 파일이 **Commons 에 있어야** 한다(`descriptionurl` 이 `https://commons.wikimedia.org/wiki/File:`).
3. 사진(JPEG/PNG/WebP) · **10,000B 초과** · 파일명·설명에 `logo`/`wordmark`/`symbol` 등이 없어야 한다.
4. `extmetadata` 의 `Artist`(저작자)와 `LicenseShortName`(라이선스)이 채워져 있고, 라이선스가 **PD·CC0·CC BY·CC BY-SA** 여야 한다.
5. 위 조건을 전부 통과한 것만 `confirmed`. 검색에만 있는 후보는 `review`(사람 확인), 나머지는 `missing`.

## 3. 50명 목록표

| id | 아티스트 | 상태 | Commons 파일 | 저작자 | 라이선스 | 크기(B) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 방탄소년단 | ✅ 확인 | [BTS_during_a_White_House_press_conference_May_31,_2022_(cropped).jpg](https://commons.wikimedia.org/wiki/File:BTS_during_a_White_House_press_conference_May_31,_2022_(cropped).jpg) | The White House | Public domain | 494,294 |
| 2 | BLACKPINK | ✅ 확인 | [Blackpink_Coachella_2023_02_(cropped).jpg](https://commons.wikimedia.org/wiki/File:Blackpink_Coachella_2023_02_(cropped).jpg) | @aanglerrr (aang) | CC BY 4.0 | 1,017,016 |
| 3 | NewJeans | ✅ 확인 | [NewJeans_2023_MelonMusicAwards_composite.jpg](https://commons.wikimedia.org/wiki/File:NewJeans_2023_MelonMusicAwards_composite.jpg) | TenAsia | CC BY 3.0 | 2,989,320 |
| 4 | Stray Kids | ✅ 확인 | [Stray_Kids_at_Incheon_Airport,_May_3,_2024.png](https://commons.wikimedia.org/wiki/File:Stray_Kids_at_Incheon_Airport,_May_3,_2024.png) | 티비텐 | CC BY 3.0 | 10,605,147 |
| 5 | 세븐틴 | ✅ 확인 | [Seventeen_Carat_Land_24.jpg](https://commons.wikimedia.org/wiki/File:Seventeen_Carat_Land_24.jpg) | Seventeen | CC BY 3.0 | 131,960 |
| 6 | aespa | ✅ 확인 | [Aespa_10.jpg](https://commons.wikimedia.org/wiki/File:Aespa_10.jpg) | David Lee | CC BY 2.0 | 8,922,359 |
| 7 | IVE | ✅ 확인 | [Ive_at_the_40th_Golden_Disc_Awards,_January_10,_2026_(2).png](https://commons.wikimedia.org/wiki/File:Ive_at_the_40th_Golden_Disc_Awards,_January_10,_2026_(2).png) | K-POPIT 케이팝잇 | CC BY 4.0 | 5,356,582 |
| 8 | TWICE | ✅ 확인 | [Twice_260618.jpg](https://commons.wikimedia.org/wiki/File:Twice_260618.jpg) | K-POPIT 케이팝잇 | CC BY 4.0 | 322,646 |
| 9 | ENHYPEN | ✅ 확인 | [ENHYPEN_at_EVERGREEN_ENERGY_2023.png](https://commons.wikimedia.org/wiki/File:ENHYPEN_at_EVERGREEN_ENERGY_2023.png) | K-POPIT 케이팝잇 | CC BY 3.0 | 734,011 |
| 10 | LE SSERAFIM | ✅ 확인 | [르세라핌(LE_SSERAFIM)_뮤직뱅크_출근길,_비주얼_파라다이스_LE_SSERAFIM_Music_Bank_(4K)_03.png](https://commons.wikimedia.org/wiki/File:%EB%A5%B4%EC%84%B8%EB%9D%BC%ED%95%8C(LE_SSERAFIM)_%EB%AE%A4%EC%A7%81%EB%B1%85%ED%81%AC_%EC%B6%9C%EA%B7%BC%EA%B8%B8,_%EB%B9%84%EC%A3%BC%EC%96%BC_%ED%8C%8C%EB%9D%BC%EB%8B%A4%EC%9D%B4%EC%8A%A4_LE_SSERAFIM_Music_Bank_(4K)_03.png) | https://www.youtube.com/@_TV10 | CC BY 3.0 | 6,336,011 |
| 11 | 투모로우바이투게더 | ✅ 확인 | [Tomorrow_X_Together_at_a_Dior_event,_April_18,_2025.png](https://commons.wikimedia.org/wiki/File:Tomorrow_X_Together_at_a_Dior_event,_April_18,_2025.png) | K-POPIT 케이팝잇 | CC BY 3.0 | 3,367,884 |
| 12 | (여자)아이들 | ✅ 확인 | [20241130_(G)I-dle_MMA_2024_Red_Carpet.jpg](https://commons.wikimedia.org/wiki/File:20241130_(G)I-dle_MMA_2024_Red_Carpet.jpg) | K-POPIT 케이팝잇 | CC BY 3.0 | 2,162,661 |
| 13 | 에이티즈 | ✅ 확인 | [220728_에이티즈_ATEEZ.png](https://commons.wikimedia.org/wiki/File:220728_%EC%97%90%EC%9D%B4%ED%8B%B0%EC%A6%88_ATEEZ.png) | K-POPIT 케이팝잇 | CC BY 3.0 | 2,325,061 |
| 14 | ZEROBASEONE | ✅ 반입 | [230513 ZEROBASEONE (ZB1).jpg](https://commons.wikimedia.org/wiki/File:230513_ZEROBASEONE_(ZB1).jpg) | K-POPIT 케이팝잇 | CC BY 3.0 | 709,449 |
| 15 | 라이즈 | ✅ 확인 | [Riize_at_the_2024_Melon_Music_Awards-2.png](https://commons.wikimedia.org/wiki/File:Riize_at_the_2024_Melon_Music_Awards-2.png) | TenAsia | CC BY 3.0 | 4,533,064 |
| 16 | TWS | ✅ 확인 | [TWS_at_the_2024_Melon_Music_Awards.png](https://commons.wikimedia.org/wiki/File:TWS_at_the_2024_Melon_Music_Awards.png) | TenAsia | CC BY 3.0 | 5,143,679 |
| 17 | 아일릿 | ✅ 확인 | [Illit_in_January_2026.png](https://commons.wikimedia.org/wiki/File:Illit_in_January_2026.png) | https://www.youtube.com/@_TV10 | CC BY 4.0 | 915,827 |
| 18 | 베이비몬스터 | ✅ 확인 | [BabyMonster_at_SBS_Radio_on_20240428.jpg](https://commons.wikimedia.org/wiki/File:BabyMonster_at_SBS_Radio_on_20240428.jpg) | SBS Radio | CC BY 3.0 | 126,310 |
| 19 | NMIXX | ✅ 확인 | [11092026_NMIXX_Airport_Departure_3.jpg](https://commons.wikimedia.org/wiki/File:11092026_NMIXX_Airport_Departure_3.jpg) | K-POPIT 케이팝잇 | CC BY 4.0 | 298,946 |
| 20 | Red Velvet | ✅ 확인 | [레드벨벳(Red_Velvet)_케이콘_재팬_2024_레드카펫_KCON_JAPAN_2024_(1).jpg](https://commons.wikimedia.org/wiki/File:%EB%A0%88%EB%93%9C%EB%B2%A8%EB%B2%B3(Red_Velvet)_%EC%BC%80%EC%9D%B4%EC%BD%98_%EC%9E%AC%ED%8C%AC_2024_%EB%A0%88%EB%93%9C%EC%B9%B4%ED%8E%AB_KCON_JAPAN_2024_(1).jpg) | TV10 | CC BY 3.0 | 1,653,460 |
| 21 | EXO | ✅ 확인 | [Exo_monster_160618_suwon.png](https://commons.wikimedia.org/wiki/File:Exo_monster_160618_suwon.png) | https://www.youtube.com/user/ma… | CC BY 3.0 | 1,883,021 |
| 22 | 아이유 | ✅ 확인 | [IU_at_the_Estée_Lauder_launch_event,_26_February_2026_(10).png](https://commons.wikimedia.org/wiki/File:IU_at_the_Est%C3%A9e_Lauder_launch_event,_26_February_2026_(10).png) | 티비텐 | CC BY 4.0 | 714,786 |
| 23 | 태연 | ✅ 확인 | [230609_Kim_Tae_Yeon_(김태연).png](https://commons.wikimedia.org/wiki/File:230609_Kim_Tae_Yeon_(%EA%B9%80%ED%83%9C%EC%97%B0).png) | K-POPIT 케이팝잇 | CC BY 3.0 | 1,585,551 |
| 24 | DAY6 | ✅ 확인 | [180628_Day6.jpg](https://commons.wikimedia.org/wiki/File:180628_Day6.jpg) | Nine Stars | CC BY 3.0 | 392,296 |
| 25 | QWER | ✅ 확인 | [251025_QWER.jpg](https://commons.wikimedia.org/wiki/File:251025_QWER.jpg) | 티비텐 TV10 | CC BY 4.0 | 374,740 |
| 26 | KISS OF LIFE | ✅ 반입 | [KISS OF LIFE at Lose Yourself showcase.png](https://commons.wikimedia.org/wiki/File:KISS_OF_LIFE_at_Lose_Yourself_showcase.png) | https://www.youtube.com/@_TV10 | CC BY 3.0 | 2,403,096 |
| 27 | BOYNEXTDOOR | ✅ 확인 | [230602_BOYNEXTDOOR_(보이넥스트도어).jpg](https://commons.wikimedia.org/wiki/File:230602_BOYNEXTDOOR_(%EB%B3%B4%EC%9D%B4%EB%84%A5%EC%8A%A4%ED%8A%B8%EB%8F%84%EC%96%B4).jpg) | K-POPIT 케이팝잇 | CC BY 3.0 | 423,900 |
| 28 | FIFTY FIFTY | ✅ 확인 | [Fifty_Fifty_2024_Billboard_K_Power_100.png](https://commons.wikimedia.org/wiki/File:Fifty_Fifty_2024_Billboard_K_Power_100.png) | K-POPIT 케이팝잇 | CC BY 3.0 | 4,320,728 |
| 29 | NCT 127 | ✅ 확인 | [181012_NCT127_KBS_'뮤직뱅크'_리허설_출근길_직캠_영상_02.png](https://commons.wikimedia.org/wiki/File:181012_NCT127_KBS_%27%EB%AE%A4%EC%A7%81%EB%B1%85%ED%81%AC%27_%EB%A6%AC%ED%97%88%EC%84%A4_%EC%B6%9C%EA%B7%BC%EA%B8%B8_%EC%A7%81%EC%BA%A0_%EC%98%81%EC%83%81_02.png) | 뉴스인스타 (News In Star) | CC BY 3.0 | 10,396,011 |
| 30 | NCT DREAM | ✅ 확인 | [NCT_Dream_at_MMA_2023.jpg](https://commons.wikimedia.org/wiki/File:NCT_Dream_at_MMA_2023.jpg) | K-POPIT 케이팝잇 (TV Ten) | CC BY 3.0 | 119,105 |
| 31 | 샤이니 | ✅ 확인 | [(Marie_Claire_Korea)_We,_SHINee_-_Video_46s.jpg](https://commons.wikimedia.org/wiki/File:(Marie_Claire_Korea)_We,_SHINee_-_Video_46s.jpg) | Marie Claire Korea | CC BY 3.0 | 247,452 |
| 32 | ITZY | ✅ 확인 | [251110_ITZY.png](https://commons.wikimedia.org/wiki/File:251110_ITZY.png) | 티비텐 TV10 | CC BY 4.0 | 5,792,886 |
| 33 | STAYC | ✅ 확인 | [STAYC_Metamorphic_Showcase_240701.jpg](https://commons.wikimedia.org/wiki/File:STAYC_Metamorphic_Showcase_240701.jpg) | 티비텐 | CC BY 3.0 | 763,947 |
| 34 | TREASURE | ✅ 반입 | [20230806 TREASURE (트레저).jpg](https://commons.wikimedia.org/wiki/File:20230806_TREASURE_(%ED%8A%B8%EB%A0%88%EC%A0%80).jpg) | SBS Radio | CC BY 3.0 | 1,129,103 |
| 35 | CRAVITY | ✅ 확인 | [Cravity_at_Ara_Serie_in_May_2020.png](https://commons.wikimedia.org/wiki/File:Cravity_at_Ara_Serie_in_May_2020.png) | 아이돌라이브TV - ARATV | CC BY 3.0 | 978,126 |
| 36 | Kep1er | ✅ 확인 | [Kep1er_Nov'24_(cropped).png](https://commons.wikimedia.org/wiki/File:Kep1er_Nov%2724_(cropped).png) | 티비텐 | CC BY 3.0 | 4,804,945 |
| 37 | GOT7 | ✅ 확인 | [Got7_cheering_video_for_JYPE_16th_audition_01.jpg](https://commons.wikimedia.org/wiki/File:Got7_cheering_video_for_JYPE_16th_audition_01.jpg) | JYPAudition | CC BY 3.0 | 235,658 |
| 38 | 몬스타엑스 | ✅ 확인 | [MonstaX_in_Golden_Disc_Awards_2019.jpg](https://commons.wikimedia.org/wiki/File:MonstaX_in_Golden_Disc_Awards_2019.jpg) | Newsen [뉴스엔 김기태 기자] | CC BY 3.0 | 501,301 |
| 39 | BTOB | ✅ 확인 | [BTOB打歌舞台昌燮高喊No_War_全網淚目狂讚真男人.png](https://commons.wikimedia.org/wiki/File:BTOB%E6%89%93%E6%AD%8C%E8%88%9E%E5%8F%B0%E6%98%8C%E7%87%AE%E9%AB%98%E5%96%8ANo_War_%E5%85%A8%E7%B6%B2%E6%B7%9A%E7%9B%AE%E7%8B%82%E8%AE%9A%E7%9C%9F%E7%94%B7%E4%BA%BA.png) | PlayIN | CC BY 3.0 | 1,080,732 |
| 40 | MAMAMOO | ✅ 확인 | [Mamamoo_(55536524090).jpg](https://commons.wikimedia.org/wiki/File:Mamamoo_(55536524090).jpg) | David Lee | CC BY 4.0 | 4,475,266 |
| 41 | 오마이걸 | ✅ 확인 | [Oh_My_Girl_at_Golden_Hourglass_showcase_on_250723_(1).png](https://commons.wikimedia.org/wiki/File:Oh_My_Girl_at_Golden_Hourglass_showcase_on_250723_(1).png) | 티비텐 | CC BY 3.0 | 1,337,066 |
| 42 | Dreamcatcher | ✅ 확인 | [Dreamcatcher_-_Royal_Ontario_Museum_(40194857691).jpg](https://commons.wikimedia.org/wiki/File:Dreamcatcher_-_Royal_Ontario_Museum_(40194857691).jpg) | Thomas Quine | CC BY 2.0 | 13,228,538 |
| 43 | tripleS | ✅ 확인 | [TripleS_250512.jpg](https://commons.wikimedia.org/wiki/File:TripleS_250512.jpg) | K-POPIT 케이팝잇 | CC BY 3.0 | 570,258 |
| 44 | KATSEYE | ✅ 확인 | [Katseye_at_Wango_Tango_2025_(cropped).jpg](https://commons.wikimedia.org/wiki/File:Katseye_at_Wango_Tango_2025_(cropped).jpg) | Warmtoned | CC BY 4.0 | 1,388,466 |
| 45 | MEOVV | ✅ 확인 | [Meovv_250512.jpg](https://commons.wikimedia.org/wiki/File:Meovv_250512.jpg) | TV Ten | CC BY 3.0 | 330,862 |
| 46 | AKMU | ✅ 확인 | [160505_AKMU_01.png](https://commons.wikimedia.org/wiki/File:160505_AKMU_01.png) | https://www.youtube.com/user/ma… | CC BY 3.0 | 1,627,055 |
| 47 | 선미 | ✅ 확인 | [Wonder_Girls080103_4R.jpg](https://commons.wikimedia.org/wiki/File:Wonder_Girls080103_4R.jpg) | (주)소희만두 | CC BY-SA 2.0 kr | 205,177 |
| 48 | ASTRO | ✅ 확인 | [Astro_in_Sept_2017.png](https://commons.wikimedia.org/wiki/File:Astro_in_Sept_2017.png) | tenasia10 | CC BY 3.0 | 2,060,913 |
| 49 | KARD | ✅ 확인 | [190412_카드.jpg](https://commons.wikimedia.org/wiki/File:190412_%EC%B9%B4%EB%93%9C.jpg) | NINE STARS | CC BY 3.0 | 206,057 |
| 50 | TEMPEST | ✅ 반입 | [230907 Tempest.jpg](https://commons.wikimedia.org/wiki/File:230907_Tempest.jpg) | K-POPIT 케이팝잇 | CC BY 3.0 | 642,879 |

범례: ✅ 확인 = 문서 대표 이미지 + 자유 라이선스 + 10,000B 초과 · ✅ 반입 = 2단계에서 사람이 지정해 저장소에 넣은 4명(14·26·34·50). 원본 크기는 Commons 원본 기준이고, 저장소에는 800px JPEG 축소본(50장 3.6MB)만 들어간다.

## 4. 검토 4명 — 2단계에서 이렇게 확정했다

| id | 아티스트 | 확정 파일 | 근거(사람 확인) | 라이선스 |
| --- | --- | --- | --- | --- |
| 14 | ZEROBASEONE | `230513 ZEROBASEONE (ZB1).jpg` | 문서 대표 이미지가 없어 검색 후보 중 **분류가 `Zerobaseone`** 이고 설명이 "Group ZEROBASEONE left for Tokyo … KCON Japan 2023" 인 공항 출국 사진을 골랐다. 다른 후보(`20250224 03.png`)는 3.3MB 로만 커서 제외 | CC BY 3.0 |
| 26 | KISS OF LIFE | `KISS OF LIFE at Lose Yourself showcase.png` | 분류 `Kiss of Life in 2024` · 설명 "KISS OF LIFE at Lose Yourself showcase" — 그룹 쇼케이스 사진 | CC BY 3.0 |
| 34 | TREASURE | `20230806 TREASURE (트레저).jpg` | 1단계 검색 1순위는 **중세 은화 유물**이었다(동명이인 사고). 분류가 `Treasure (musical group)` 인 SBS Radio 사진으로 교체 | CC BY 3.0 |
| 50 | TEMPEST | `230907 Tempest.jpg` | 검색에는 로댕 조각 《The Tempest》·셰익스피어 삽화가 온다. 분류가 `TEMPEST` 이고 설명이 "Tempest at 2023 Brand of the Year Awards" 인 밴드 사진으로 교체 | CC BY 3.0 |

- 4명 모두 **자유 라이선스 사진이 있었다** → 인물 교체(①안)·사진 없이(②안)를 쓰지 않았다. 50명·50장·출처를 그대로 지켰다.
- 34·50 은 자동 채택 금지 규칙이 실제로 동명이인 사고를 막은 사례다(1단계 §4 기록 그대로).

## 5. 반입 절차 (다시 돌릴 때)

```bash
# 0) 확정 목록 = docs/photo_plan.json (50행: id · name · commons_file · why)
python3 scripts/build_artist_photos.py fetch            # Commons 메타 조회 → docs/photo_meta.json (규칙 위반이면 rc=1)
python3 scripts/build_artist_photos.py build --update-seed   # 800px JPEG 생성 → static/artists/ · credits · 시드 · 방법론 페이지
python3 scripts/build_artist_photos.py check            # 네트워크 0 정합 검사(파일·credits·시드·해시·중복)
python3 scripts/check_photo_credits.py --strict         # 1단계 검사기(test_10 과 같은 규칙)
python3 -m unittest test_krank -v                       # 11/11
```

- `fetch` 는 **메타데이터만** 본다(쓰기 0). 규칙(Commons · 자유 라이선스 · 사진 · 10KB 초과 · 로고 아님 · 저작자 있음)을 하나라도 못 넘으면 그 행을 `rejected` 로 남기고 rc=1.
- `build` 는 rejected 가 하나라도 있으면 **아무것도 쓰지 않고** rc=2 로 멈춘다(절반만 들어간 상태를 만들지 않는다).
- `build` 가 쓰는 것: `static/artists/<id>-<slug>.jpg` · `static/photo_credits.json` · (`--update-seed`) `seed_data.json` 의 `photo_url` · `static/methodology.html` 의 `#photoCredits` 구역.
- **원본을 커밋하지 않는다** — 원본은 최대 13MB(Stray Kids 10.6MB · Dreamcatcher 13.2MB)이고, 저장소에는 800px JPEG(q=82)만 넣는다. 축소는 CC BY·CC BY-SA 가 허용하는 2차적 저작물이라 credits 에 `modified` 를 남기고, BY-SA 사진(47 선미)은 라이선스를 그대로 표기한다.

## 6. 하지 않은 것 / 하면 안 되는 것

- 인물 교체 0 · 점수 산식 변경 0 · `seed_data.json` 의 다른 필드 0(바뀐 줄은 `photo_url` 50줄).
- Unsplash URL 을 credits 에 넣지 않는다(테스트가 거부한다). 스톡·검색 이미지로 출처를 꾸미지 않는다.
- 팬 촬영·비자유·출처 불명 파일은 쓰지 않는다 — §2 규칙이 걸러낸다.
- 사진을 바꾸면 `docs/photo_plan.json` 을 고치고 §5 를 다시 돌린다. 손으로 `static/photo_credits.json`·`methodology.html` 을 고치지 않는다(생성물이다).
