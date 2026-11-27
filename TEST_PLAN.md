# TEST_PLAN — 실기 테스트 계획

**상태: 미실행.** FX30에서 NR OFF와 비트레이트 패치는 아직 존재하지 않는다. Open gate는 공개 키트 v2가 있지만 미검증이다. 이 계획은 (a) 순정 기준선을 **지금 당장** 확보하고 (b) 패치가 생기면 같은 절차로 비교하기 위한 것이다.

도구: `tools/video_qc.py`, `tools/qc_batch.py` (영상 파일만 읽음). 표기는 ANALYSIS.md와 같다.

## 0. 비교할 상태

| 코드 | 상태 | 준비 여부 |
|---|---|---|
| S0 | 순정 (배터리 분리 후 부팅) | **지금 가능** |
| S1 | NR OFF 단독 | 구현 없음 |
| S2 | Open gate 3840×2560 단독 | 공개 키트 v2 (미검증, 사용자 판단으로 실행) |
| S3 | 비트레이트 단독 | 구현 없음 |
| S4 | S1+S2, S5 S2+S3, S6 S1+S3 | 개별 통과 후 |
| S7 | 전체 | 모든 조합 통과 후 |
| S0' | 실험 뒤 원복 상태 | 매 실험 후 필수 |

**순서 규칙**: 개별(S1, S2, S3)이 모두 통과하기 전에는 조합을 시험하지 않는다. 각 실험 뒤에는 S0'를 확인한다.

## 1. 공통 촬영 조건

- 촬영 모드 **Cine EI**, **S-Log3 / S-Gamut3.Cine**, Base ISO **800**과 **2500** 각각
- XAVC S 4K 23.98p 4:2:2 10bit를 먼저 하고, 그다음 XAVC HS 4K
- 셔터 1/48(180°), 고정 조리개, 수동 초점, WB 고정 (예: 5600K)
- 삼각대 고정, **SteadyShot OFF** (T7 제외), 플리커 없는 연속광
- 파일명 규칙: `S0_ISO800_XAVCS_T3.MP4`처럼 상태, ISO, 포맷, 테스트 번호. 카메라 파일명을 바꾸지 않을 거라면 `results/<날짜>/clips.csv`에 매핑을 기록
- 장면 보드(한 화면): 18% 회색 카드, 컬러 체커, 질감(천, 인쇄 해상도 차트), 검정 융

## 2. 테스트 항목

### T0 순정 기준선 (S0) — 지금 수행 가능
각 Base ISO와 포맷 조합에서 장면 보드를 10초씩 촬영한다. 렌즈 캡을 씌운 블랙 클립도 10초 찍는다.
```bash
python3 tools/qc_batch.py /Volumes/<카드>/PRIVATE/M4ROOT/CLIP --out results/T0_stock --crops x,y,w,h
```
결과 CSV가 이후 모든 비교의 기준이다.

### T1 파일 구조 (해상도, 코덱, 메타데이터)
`video_qc.py probe`로 확인:
- `stream_size`, `mp4.tkhd`, `mp4.sample_entry`, `container_matches_stream`
- 기대값: S0는 3840×2160 일치. S2는 3840×2560이 모두 일치(헤더 포함 단계일 때)
- `bit_depth`=10, `chroma`=4:2:2, `profile` (H.264 High 4:2:2 / HEVC Main 4:2:2 10 또는 Rext)
- `frame_rate` 24000/1001, `timecode`, `creation_time` 정상
- mediainfo가 있으면 `mediainfo.original`이 비어 있어야 함 (공개 키트 README가 쓰는 확인 방법) [출처 주장]

### T2 센서 촬영 영역 (Open gate)
삼각대에서 같은 장면을 **사진(3:2)** 과 **동영상**으로 찍는다. 장면 네 모서리에 표식을 둔다.
- 사진 대비 동영상의 가로, 세로 비율을 측정 (Resolve나 이미지 편집기에서 표식 좌표)
- 기대값 [출처 주장]: S0 4K는 높이 약 81%. 키트 v2 설계는 폭, 높이 모두 약 96%, 중앙 정렬
- 판정: 높이가 늘었고 위아래에 검은 띠나 반복 영역이 없어야 함 (v1 실패 형태: 아래쪽 검정)

### T3 노이즈와 디테일 (NR)
장면 보드 15초, 각 Base ISO에서. 노출을 한 단계 낮춘 클립도 추가해 암부를 본다.
```bash
python3 tools/video_qc.py compare S0.MP4 S1.MP4 --flat X,Y,W,H --detail X,Y,W,H --black X,Y,W,H --frames 60
```
| 지표 | NR OFF 기대 방향 |
|---|---|
| luma_temporal_noise | ↑ |
| noise_frame_to_frame_correlation | ↓ (0 근처) |
| luma_spatial_noise, chroma_spatial_noise_* | ↑ |
| detail_laplacian_var | ↑ 또는 같음 |
| black_level.mean, 회색 카드 luma_mean | **변화 없음** (±2 코드값 이내) |

움직임 잔상: 회전판이나 진자를 촬영해 프레임별 크롭 PNG로 꼬리(trail)를 비교한다.

### T4 실제 해상도 (업스케일 판별)
해상도 차트를 화면 가득 채워 촬영한다.
```bash
python3 tools/video_qc.py resolution S2.MP4 --heights 2160,2438 --roi X,Y,W,H
python3 tools/video_qc.py resolution S0.MP4 --heights 2160 --roi X,Y,W,H
```
- 세로 `cutoff_estimate`, 0.75–1.00 대역 에너지, 왕복 PSNR을 S0와 비교
- 세로 실해상도가 2438행 근처로 제한될 수 있다 [추론, OPEN_GATE_RESEARCH §2]. 차트 판독 한계로 교차 확인한다.

### T5 비트레이트
고엔트로피 장면(물 분사, 거품, 나뭇잎) 60초와 정지 장면 60초.
```bash
python3 tools/video_qc.py bitrate CLIP.MP4 --types
```
- `avg_mbps`, `peak_mbps`, `gop_lengths`, `picture_types`, `container_bitrate_mbps`와 비교
- 판정: 목표 비트레이트에 맞게 `avg_mbps`가 실제로 늘어야 함. 헤더 값만 바뀌면 실패
- 화질: BITRATE_RESEARCH §4 방식

### T6 색, 블랙 레벨, S-Log3 감마
- 회색 카드와 블랙 ROI의 10-bit 코드값을 S0와 비교. 참고 기준(Sony 공개 S-Log3 사양으로 알려진 값, **원문 재확인 필요**): 블랙 약 95, 18% 회색 약 420, 90% 흰색 약 598
- 컬러 체커 패치별 평균 Cb/Cr이 S0와 같아야 함 (v1 실패 형태: 파란 쪽으로 틀어짐, 암부 뭉개짐) [출처 주장]
- Resolve에서 S-Log3/S-Gamut3.Cine → Rec.709 변환 후 벡터스코프 비교

### T7 AF, 피사체 추적, 손떨림 보정, 자이로, 롤링셔터
- AF: 프레임 위·아래 가장자리에 둔 피사체로 초점 이동, 얼굴/눈 추적 유지 (open gate는 위상차 행 수가 바뀜 [출처 주장])
- SteadyShot Standard / Active: 걸으며 촬영해 S0와 흔들림 비교
- 자이로: Catalyst Browse 또는 Gyroflow에서 S2 클립의 손떨림 보정 메타데이터를 읽는지, 프레임 크기 불일치 오류가 나는지 확인
- 롤링셔터: 수직선(문틀)을 놓고 빠르게 패닝 → 기울기 각도 비교. 키트 설명상 약 18.5% 증가 예상 [출처 주장]

### T8 발열, 장시간, 카드
- 30분 이상 연속 녹화 2회 (CFexpress Type A, SD V90 각각), 실내 온도 기록
- `timestamp_gap_count`=0, `frames`=`expected_frames`, 녹화 중단과 과열 아이콘 여부
- 고비트레이트(S3)에서는 `peak_mbps` / 8과 카드 지속 쓰기 속도 비교

### T9 전원 사이클과 잔존 상태
1. 패치 적용 → 확인 클립
2. **전원 스위치 OFF/ON** (배터리 유지) → 확인 클립 + 읽기 전용 점검. FX30에서 유지되는지 [미확인]
3. 배터리 10초 분리 → 확인 클립 + 읽기 전용 점검 → S0와 같아야 함
4. 일부 기능만 남은 상태 감지: 클립의 T1, T3, T5 지표가 "순정"과 "패치" 중 어느 쪽인지 기능별로 표에 기록

### T10 오디오 싱크
슬레이트(박수와 동시에 LED 점멸)를 3분 간격으로 3회.
- `probe`의 `start_offset_vs_video_ms`가 S0와 같아야 함
- Resolve 타임라인에서 박수 파형과 점멸 프레임 차이가 1프레임 이내 (처음과 끝 모두, 드리프트 확인)

### T11 DaVinci Resolve Studio 21 호환성
- 미디어 풀 가져오기: 해상도, 프레임레이트, 코덱 인식
- 3840×2560 클립: 타임라인 해상도 불일치 처리, 클립 속성의 Sensor/Camera 메타데이터
- 재생 성능(Apple Silicon 하드웨어 디코딩 여부: HEVC 4:2:2 10bit 지원), 렌더 성공
- 결과를 표로 기록 (Resolve 버전 포함)

## 3. 결과 기록 양식

`results/<YYYYMMDD>_<상태>/` 아래에:
- `summary.csv` (qc_batch 출력), 각 클립 JSON, 크롭 PNG
- `notes.md`: 카메라 설정, 온도, 카드, 렌즈, 펌웨어 버전, 패치 단계, 관찰
- 공개 키트를 쓴 경우 그 키트가 만든 로그 폴더 사본

**판정 원칙**: 지표가 S0 대비 기대 방향으로 바뀌었고, 바뀌면 안 되는 지표(블랙, 감마, 색, 싱크, 프레임 누락)가 그대로일 때만 "통과"로 기록한다. 하나라도 불명확하면 "미확정"이다.
