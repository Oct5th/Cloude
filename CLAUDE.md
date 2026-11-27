# CLAUDE.md — FX30 영상 기능 연구 프로젝트

## 목적
Sony FX30 (ILME-FX30), 펌웨어 Ver.6.01. 연구 대상 기능: (1) 동영상 NR OFF (2) 3:2 Open Gate (3) 녹화 비트레이트 향상.
사용자 환경: MacBook Pro M4 Pro (macOS ARM64), DaVinci Resolve Studio 21, Cine EI / S-Log3 / S-Gamut3.Cine, 세차·제품·카페 홍보 촬영.

## 먼저 읽을 것
1. `HANDOFF.md` — 지금까지 한 것, 안 한 것, 다음 순서
2. `SAFETY.md` — 카메라 작업 전 필수
3. `ANALYSIS.md` — 표기 규칙과 전체 결론

## 작업 규칙
- 모든 주장에 표기: **[확인]**(직접 확인) / **[출처 주장]**(참조 저장소 기록) / **[추론]** / **[미확인]**. 출처는 저장소 URL + 커밋 해시 + 파일 경로.
- 테스트하지 않은 기능을 동작함으로 표시하지 않는다.
- 다른 모델의 메모리 주소나 패치 값을 FX30에 그대로 쓰지 않는다. 근거 없는 주소, 함수, 값을 만들지 않는다.
- 영구 펌웨어, 플래시, 부트로더 변경 금지. 설정 컨테이너(BK4) 쓰기 금지 (영구화 사례 있음, SAFETY §1).
- Sony 펌웨어 파일, 추출물, 카메라 덤프, 영상 클립은 커밋 금지 (`.gitignore`).
- CC BY-NC-SA 자료(OlliV, Lincan19540)의 글이나 코드를 복사하지 않는다. GPL 코드를 가져오면 해당 라이선스 조건을 따른다 (REFERENCES §2).
- 사용자와는 한국어로 대화한다.

## 구조
| 경로 | 내용 |
|---|---|
| `tools/video_qc.py` | 클립 분석: probe / bitrate / noise / resolution / compare (`--json` 지원) |
| `tools/qc_batch.py` | 폴더 일괄 분석 → `results/.../summary.csv`, 선택적 1:1 PNG 크롭 |
| `tests/test_video_qc.py` | 합성 영상으로 도구 자체 검증 |
| `*_RESEARCH.md` | 기능별 현황, 측정 방법, 미지수 |
| `TEST_PLAN.md` | 실기 테스트 T0–T11 |
| `results/` | 분석 결과 (CSV와 JSON만 커밋, 클립 제외) |

## 명령
```bash
python3 -m unittest tests/test_video_qc.py -v
python3 tools/video_qc.py probe CLIP.MP4
python3 tools/video_qc.py bitrate CLIP.MP4 --types
python3 tools/video_qc.py noise CLIP.MP4 --flat x,y,w,h --detail x,y,w,h --black x,y,w,h
python3 tools/video_qc.py resolution CLIP.MP4 --heights 2160,2438
python3 tools/video_qc.py compare STOCK.MP4 TEST.MP4 --flat x,y,w,h
python3 tools/qc_batch.py <clip folder> --out results/<name>
```
