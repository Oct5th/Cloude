# REFERENCES — 참조 저장소, 커밋, 라이선스

조사 시점: 2026-11-27 (Cloud 세션). 모든 저장소는 공개 저장소를 `git clone`으로 받아 읽기만 했다.
**이 저장소에는 참조 저장소의 코드, 바이너리, 펌웨어 파일을 복사하지 않았다.** 링크와 요약만 있다.

## 1. 저장소별 고정 커밋

| 저장소 | 확인한 HEAD 커밋 | 마지막 커밋 날짜 | 라이선스 | 성격 |
|---|---|---|---|---|
| https://github.com/ArcaneLantern/fx30-open-gate-test | `f1d07a871948cca47458198ac51e152cdc549a66` | 2026-11-26 | GPL-3.0 | FX30 6.01 open gate 테스트 키트 (RAM 전용) |
| https://github.com/ArcaneLantern/a6700-open-gate-test | `70b65d39a402495b817e37a8b2ced14c0d7a80c1` | 2026-11-27 | GPL-3.0 | A6700 open gate 테스트 키트 |
| https://github.com/ArcaneLantern/a7iv-open-gate-test | `6333b92d77951861c90868bcec65aaeb804c545d` | 2026-11-27 | GPL-3.0 | A7 IV open gate, 5.7K, NR off 옵션 |
| https://github.com/ArcaneLantern/fx3-open-gate-test | `489632d92df66d2bc87d08769354e3810d648033` | 2026-11-26 | GPL-3.0 | FX3 open gate 키트 |
| https://github.com/ArcaneLantern/fx2-open-gate-test | `78e7a5f6252ffbc6e6bdeaf58f584fa0db60b24c` | 2026-11-27 | GPL-3.0 | FX2 open gate 키트 |
| https://github.com/Erlla/sony-a7m4-custom-firmware | `0ff48de3448c4cf23f6e86e9767476861be5895d` | 2026-11-25 | GPL-3.0 (+ 이전 MIT 자료) | A7 IV **플래시 영구** 커스텀 펌웨어 |
| https://github.com/leogenot/sony-a7iv-feature-research | `4f0b3787c444d087fc9965abbe2ec995ec0ecfdd` | 2026-11-25 | MIT | A7 IV 기능 조사, 펌웨어 추출 절차, 로드맵 |
| https://github.com/OlliV/fx30_fw | `bfebe07aeb0336b0a64bfe99a4d4521ed46b9e3f` | 2026-11-04 | **CC BY-NC-SA 4.0** | FX30 6.01 업데이트 파일 정적 분석, 기능 조사 |
| https://github.com/Lincan19540/fx30-firmware-research | `767b14b7919cfd32c0675ae2fccebfae61d556b6` | 2026-11-03 | **CC BY-NC-SA 4.0** | FX30 서비스 모드 연결, QEMU 실행 기록 |
| https://github.com/ma1co/fwtool.py | `cdba742b73eed5981480c326aeb30033aabf0223` | 2022-09-14 | MIT | 구형 Sony 펌웨어 도구 (CXD90057 세대 미지원, 아래 참고) |

로컬에서 같은 상태로 다시 받으려면:

```bash
git clone https://github.com/ArcaneLantern/fx30-open-gate-test && git -C fx30-open-gate-test checkout f1d07a871948cca47458198ac51e152cdc549a66
# 다른 저장소도 위 표의 해시로 동일하게
```

ArcaneLantern 저장소들은 하루에도 여러 번 바뀐다. 로컬 세션은 먼저 `git log f1d07a8..origin/main`처럼 위 해시 이후의 변경을 확인해야 한다.

## 2. 라이선스 준수 메모

- **GPL-3.0 (ArcaneLantern, Erlla)**: 코드를 이 저장소에 가져오거나 수정 배포하면 이 저장소 해당 부분도 GPL-3.0 조건(소스 제공, 저작권 고지 유지, 변경 표시)을 따라야 한다. 현재는 **아무 코드도 가져오지 않았다.**
- **CC BY-NC-SA 4.0 (OlliV, Lincan19540)**: **비상업적 이용**이 조건이다. 사용자 촬영 분야(세차, 제품, 카페 홍보)는 상업 활동일 수 있다. 이 저장소의 **글을 복사하거나 개작해 넣지 말 것**(상업 이용 여부와 별개로 SA 조건 때문에 이 저장소 전체 라이선스가 꼬인다). 링크와 사실 요약만 쓴다. 이 저장소의 자체 문서도 같은 원칙으로 작성했다.
- **MIT (leogenot, fwtool.py, Sony-PMCA-RE)**: 고지 유지만 하면 재사용 가능.
- **Sony 펌웨어(`BODYDATA.DAT` 등)**: Sony 저작물이다. 이 저장소에 **절대 커밋하지 않는다** (`.gitignore`로 막아 두었다).
- 이 저장소 자체 코드(`tools/`, `tests/`)는 참조 코드를 쓰지 않고 새로 작성했다. 라이선스는 사용자가 정할 일이다(미정).

## 3. 공개 웹 자료 (참조 저장소가 인용한 것)

- Sony FX30 Help Guide (기능 노출 여부의 기준 자료): https://helpguide.sony.net/ilc/2220/v1/en/
- leogenot 저장소의 `docs/CINEMA_FEATURES_WEB_RESEARCH.md`: A7 IV 코덱별 최대 비트레이트 표 (Sony 사양 인용)

## 4. 확인하지 못한 것

- GitHub Issues, Pull Requests, 다른 모델(A7S III, ZV-E1, FX6 등) 저장소 목록: 이 Cloud 세션에서는 조회하지 않았다. → HANDOFF.md "미완료" 참고.
- 각 README의 "카메라에서 동작함" 주장은 **저자 본인의 기록**이다. 독립적으로 검증된 자료는 찾지 않았다/찾지 못했다.
