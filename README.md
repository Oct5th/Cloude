# FX30 영상 기능 연구 (NR OFF / 3:2 Open Gate / Bitrate)

Sony FX30 펌웨어 6.01을 대상으로 한 연구 기록과 영상 검증 도구다. **현재 카메라에 쓰는 도구는 없고, 카메라에서 작동이 확인된 기능도 없다.**

- 시작점: [HANDOFF.md](HANDOFF.md) → [SAFETY.md](SAFETY.md) → [ANALYSIS.md](ANALYSIS.md)
- 기능별: [NR_RESEARCH.md](NR_RESEARCH.md), [OPEN_GATE_RESEARCH.md](OPEN_GATE_RESEARCH.md), [BITRATE_RESEARCH.md](BITRATE_RESEARCH.md)
- 비교와 출처: [COMPATIBILITY.md](COMPATIBILITY.md), [REFERENCES.md](REFERENCES.md)
- 실기 계획과 환경: [TEST_PLAN.md](TEST_PLAN.md), [LOCAL_SETUP.md](LOCAL_SETUP.md)

## 영상 검증 도구 (카메라 불필요)

```bash
pip install numpy            # ffmpeg/ffprobe 필요 (brew install ffmpeg)
python3 -m unittest tests/test_video_qc.py -v
python3 tools/qc_batch.py <클립 폴더> --out results/T0_stock
```

자세한 사용법은 `python3 tools/video_qc.py -h`와 [TEST_PLAN.md](TEST_PLAN.md)에 있다.
