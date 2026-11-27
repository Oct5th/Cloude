# HANDOFF — Cloud 세션 → 로컬 Claude Code 인계

작성: 2026-11-27, Cloud 세션 (브랜치 `claude/fx30-custom-features-1ellmp`)

## 1. 완료한 작업

| 항목 | 결과물 | 검증 |
|---|---|---|
| 참조 저장소 10개 클론과 커밋 고정 | REFERENCES.md §1 | 해시 기록 완료 |
| 라이선스 확인 | REFERENCES.md §2 | GPL-3.0 ×6, CC BY-NC-SA ×2, MIT ×2 |
| 공개 자료 비교 분석 | ANALYSIS.md, COMPATIBILITY.md | 문서 수준 (출처 주장과 확인을 구분) |
| 기능별 현황과 측정 설계 | NR_RESEARCH.md, OPEN_GATE_RESEARCH.md, BITRATE_RESEARCH.md | 문서 |
| 영상 객관 검증 도구 | `tools/video_qc.py`, `tools/qc_batch.py` | 합성 영상 테스트 `tests/test_video_qc.py` **6/6 통과** (Linux, ffmpeg 6.1.1) |
| 실기 테스트 계획 | TEST_PLAN.md (T0–T11) | 미실행 |
| 안전, 복구 절차 | SAFETY.md | 문서 |
| macOS 환경 정리 | LOCAL_SETUP.md | macOS에서 미실행 |

도구가 검출하는 것으로 **합성 영상에서 확인된 것**: 목표 비트레이트(8 Mbps → 측정 8.23), GOP 길이, 올인트라 여부, 3프레임 누락, 시간축 디노이즈(시간 노이즈 비 1.36, 프레임 간 상관 0.17 대 0.00), 세로축만 업스케일된 영상(세로 cutoff 0.87 대 1.00, 왕복 PSNR 35.6 대 25.1 dB), 컨테이너와 스트림 크기 일치 여부.

## 2. 하지 않은 작업 / 미완료

| 항목 | 이유 |
|---|---|
| FX30 펌웨어 바이너리 분석 (함수, 데이터 구조 식별) | 펌웨어 파일 없음. Sony 서버가 Cloud 네트워크 정책에서 차단됨 |
| PATCH_MAP (주소, 원본 값, 변경 값) | 위와 같음. **이 저장소에는 패치 주소, 값이 전혀 없다** |
| NR OFF, 비트레이트 패치 코드 | 위와 같음 |
| macOS 패치 실행 도구 (연결 확인, 적용, 검증, 복원) | 패치가 없음. 그리고 카메라 쓰기 도구는 이 세션 범위 밖 |
| 다른 모델 키트 세부 비교 (A6700, FX3, FX2 README와 PORT_NOTES 정독), GitHub Issues·PR, 추가 모델(A7S III, ZV-E1, FX6) 저장소 탐색 | 이 세션에서 해당 방향 조회가 두 차례 안전 필터로 중단돼 진행하지 않음. COMPATIBILITY.md에 [미확인]으로 표시 |
| 블록 경계(블로킹) 지표 | 도구에 아직 없음 (BITRATE_RESEARCH §4) |
| macOS에서 도구 실행 | 로컬에서 첫 작업으로 수행 |

이 세션에서 "작동이 확인된 카메라 기능"은 **없다**.

## 3. 확보해야 할 자료

| 자료 | 용도 | 확보 방법 | 확인 |
|---|---|---|---|
| **FX30 Ver.6.01 업데이트 파일** (Sony 공식 지원 페이지, Mac/Windows 업데이터. 안의 `BODYDATA.DAT`) | 정적 분석의 기준 | Sony 공식 사이트에서 사용자가 직접 다운로드 | ArcaneLantern PORT_NOTES가 쓴 SHA-256 앞뒤 `33f287f3…28f9`와 대조 [출처 주장]. 전체 해시는 로컬에서 기록 |
| A7 IV Ver.6.02 업데이트 | NR 대응 단계 비교 (이미지 프로세서 쪽 계열) | 같은 방법 | |
| FX3 Ver.7.02 업데이트 | 인코더·MP4 쪽 비교 | 같은 방법 | |
| 순정 FX30 기준 클립 (TEST_PLAN T0) | 모든 비교의 기준선 | 카메라로 촬영, 지금 바로 가능 | `qc_batch.py`로 summary.csv 생성 |
| 카메라 메뉴에서 보이는 녹화 설정 목록 (포맷별 비트레이트) | BITRATE_RESEARCH §2의 [미확인] 해소 | 메뉴 사진 또는 Help Guide | |

펌웨어 파일과 추출물은 **커밋 금지** (`.gitignore` 설정됨).

## 4. 로컬에서 이어서 할 작업 (권장 순서)

1. `git pull` 후 `python3 -m unittest tests/test_video_qc.py -v`로 macOS에서 도구를 검증한다 (LOCAL_SETUP §1).
2. **순정 기준선 T0 촬영과 분석.** 패치와 무관하게 지금 바로 가치가 있다.
3. 참조 저장소 업데이트 확인: REFERENCES.md 해시 이후 변경 (`git log <해시>..origin/main`). 특히 fx30-open-gate-test에 v2 실기 결과가 올라왔는지.
4. 공개 FX30 open gate 키트 v2를 실행할지 **사용자가 결정**한다 (미검증 키트다. 키트 README의 절차와 SAFETY.md를 따른다). 실행했다면 T1, T2, T4, T6, T9로 평가한다.
5. 펌웨어 파일 확보 뒤 정적 분석은 로컬 세션에서 범위를 다시 정한다. 원칙: FX30 펌웨어 자체를 기준으로, 근거 없는 주소나 값은 만들지 않고, RAM 전용, 읽기 전용 점검 우선 (SAFETY.md).
6. 각 결과를 해당 RESEARCH 문서의 [미확인] 항목에 갱신하고 CHANGELOG(아래 §6)에 기록한다.

## 5. 주의사항 요약

- BK4 설정 쓰기는 FX30에서 영구화된 사례가 있다 → 하지 않는다 (SAFETY §1).
- open gate 클립을 카메라에서 재생하지 않는다.
- 다른 모델의 주소나 값을 그대로 쓰지 않는다.
- CC BY-NC-SA 자료(OlliV, Lincan)의 글을 이 저장소에 복사하지 않는다.

## 6. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-11-27 | Cloud 세션: 문서 11종, 영상 검증 도구 2종과 테스트 작성. 펌웨어 분석과 패치 없음 |
