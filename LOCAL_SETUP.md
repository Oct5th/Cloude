# LOCAL_SETUP — MacBook Pro M4 Pro (macOS ARM64) 환경

## 1. 영상 검증 도구 (이 저장소, 카메라 불필요)

```bash
# Homebrew가 없으면 https://brew.sh 설치
brew install ffmpeg mediainfo python@3.12
cd <이 저장소>
python3 -m venv .venv && source .venv/bin/activate
pip install numpy
python3 -m unittest tests/test_video_qc.py -v      # 6개 테스트 통과해야 함 (약 10초)
```

- `ffmpeg`/`ffprobe`: Homebrew 빌드에는 libx264, libx265가 포함돼 테스트용 합성 영상을 만들 수 있다.
- `mediainfo`(선택): `video_qc.py probe`가 있으면 자동으로 함께 보고한다.
- Cloud 세션 검증 환경: ffmpeg 6.1.1, Python 3.13, numpy 2.5.3 (Linux). macOS에서는 아직 실행하지 않았다 [미확인].

카드에서 바로 분석:
```bash
python3 tools/qc_batch.py "/Volumes/Untitled/PRIVATE/M4ROOT/CLIP" --out results/T0_stock
```
(FX30 카드의 동영상 폴더 경로는 카드에서 직접 확인할 것)

## 2. 펌웨어 정적 분석 환경 (로컬 세션에서 결정)

필요해질 수 있는 것과 참고 저장소가 쓰는 도구 [출처 주장]:

| 용도 | 도구 | 참고 |
|---|---|---|
| 업데이트 파일 해제 | Python 3, `pycryptodomex`, `e2fsprogs`(`debugfs`) | OlliV README "Reproducing from scratch" |
| ext4 이미지 추출 | `brew install e2fsprogs` → `/opt/homebrew/opt/e2fsprogs/sbin/debugfs` | 같은 문서 |
| 디스어셈블 | Ghidra(`brew install --cask ghidra`, JDK 21 필요), Capstone(`pip install capstone`) | |
| 에뮬레이션 | Unicorn(`pip install unicorn`), QEMU(`brew install qemu`) | ArcaneLantern 키트의 emu 스크립트, Lincan의 QEMU 기록 |
| 크로스 컴파일 | 공개 키트는 zig cc(`aarch64-linux-gnu`)를 쓴다 | fx30 키트 빌드 스크립트 |

참고: ma1co/fwtool.py 원본(master)은 FX30 세대(CXD90057) 암호화를 지원하지 않는다 [확인: 저장소 검색]. OlliV는 다른 포크의 `a7iv` 브랜치를 참조했다고 적었다 [출처 주장].

## 3. 공개 키트(ArcaneLantern FX30) macOS 실행 메모 [출처 주장: fx30 README]

- `macos/setup.command`로 Python과 USB 라이브러리 설치. Homebrew나 드라이버는 필요 없다고 적혀 있다.
- 실행할 때마다 관리자 비밀번호를 요구한다 (macOS 드라이버에서 카메라를 넘겨받기 위해). 메모리 카드는 언마운트된다(지우지는 않음).
- **"macOS kit not run with an FX30 yet"**: FX30 + macOS 조합은 저자도 실행하지 않았다.
- Gatekeeper 차단 시: 시스템 설정 → 개인정보 보호 및 보안 → "확인 없이 열기"
- 실행 전 SAFETY.md 체크리스트를 먼저 확인한다.

## 4. 저장소 규칙

- `BODYDATA.DAT`, 업데이트 dmg/exe, 추출물(`work/`, `extracted/`), 카메라 덤프, 클립은 `.gitignore`로 제외돼 있다. 커밋하지 않는다.
- 분석 결과 수치와 메모만 커밋한다.
