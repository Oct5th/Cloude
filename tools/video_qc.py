#!/usr/bin/env python3
"""video_qc.py - objective checks of camera clips (FX30 research, footage side only).

This tool never talks to a camera. It reads video files with ffprobe/ffmpeg and numpy and
answers the questions the test plan (TEST_PLAN.md) asks of every clip:

  probe       stream size vs MP4 container sizes (tkhd / sample entry), codec, profile, bit depth,
              chroma, frame rate, colour tags, duration, audio
  bitrate     real average / peak bit rate from packet sizes, keyframe interval (GOP),
              frame-count and timestamp-gap check (dropped or duplicated frames)
  noise       luma temporal noise, luma/chroma spatial noise, black level, detail (Laplacian),
              on regions of interest you choose (tripod, static scene)
  resolution  per-axis high-frequency energy and a down/up round-trip test, to tell real detail
              from an upscale (e.g. "is 3840x2560 really 2560 rows of detail?")
  compare     the same metrics for two clips side by side (stock vs patched)

Requirements: Python 3.9+, numpy, ffmpeg + ffprobe on PATH. mediainfo is optional.
Every command accepts --json for machine-readable output.
"""
import argparse
import json
import math
import shutil
import struct
import subprocess
import sys

import numpy as np

# ---------------------------------------------------------------------------------------------
# helpers


def run(cmd, binary=False):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("command failed: %s\n%s" % (" ".join(cmd), p.stderr.decode(errors="replace")[-2000:]))
    return p.stdout if binary else p.stdout.decode(errors="replace")


def need_tools():
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            raise SystemExit("%s not found on PATH (macOS: brew install ffmpeg)" % t)


def ffprobe_json(path, *args):
    return json.loads(run(["ffprobe", "-v", "error", "-of", "json", *args, path]))


def ratio(s):
    if not s or s in ("0/0",):
        return None
    if "/" in s:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else None
    return float(s)


def video_stream(path):
    info = ffprobe_json(path, "-show_streams", "-show_format")
    vs = [s for s in info["streams"] if s.get("codec_type") == "video"]
    if not vs:
        raise SystemExit("no video stream in %s" % path)
    return info, vs[0]


# ---------------------------------------------------------------------------------------------
# MP4 box reader: the sizes the container says, independent of the stream (ffprobe reports the
# stream's own size; an open-gate clip can have a 3840x2560 stream with 3840x2160 headers or the
# other way round).

CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts", b"udta"}
VISUAL = {b"avc1", b"avc3", b"hvc1", b"hev1", b"mp4v", b"apch", b"apcn", b"ap4h"}


def mp4_boxes(f, start, end, depth=0):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            return
        size, kind = struct.unpack(">I4s", hdr)
        head = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            head = 16
        elif size == 0:
            size = end - pos
        if size < head:
            return
        yield depth, kind, pos, head, size
        if kind in CONTAINERS:
            yield from mp4_boxes(f, pos + head, pos + size, depth + 1)
        elif kind == b"stsd":
            # full box (4) + entry count (4), then sample entries
            yield from mp4_boxes(f, pos + head + 8, pos + size, depth + 1)
        pos += size


def mp4_sizes(path):
    out = {"tkhd": [], "sample_entry": []}
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            end = f.tell()
            for depth, kind, pos, head, size in mp4_boxes(f, 0, end):
                if kind == b"tkhd":
                    f.seek(pos + head)
                    ver = f.read(1)[0]
                    body = 4 + (32 if ver == 1 else 20) + 8 + 2 + 2 + 2 + 2 + 36
                    f.seek(pos + head + body)
                    w, h = struct.unpack(">II", f.read(8))
                    if w or h:
                        out["tkhd"].append([w / 65536.0, h / 65536.0])
                elif kind in VISUAL:
                    f.seek(pos + head + 24)
                    w, h = struct.unpack(">HH", f.read(4))
                    out["sample_entry"].append({"type": kind.decode(), "width": w, "height": h})
    except (OSError, struct.error, IndexError):
        out["error"] = "not an MP4/MOV the box reader understands"
    return out


def mediainfo_size(path):
    if not shutil.which("mediainfo"):
        return None
    txt = run(["mediainfo", "--Output=Video;%Width%x%Height%|%Width_Original%x%Height_Original%", path]).strip()
    shown, original = (txt.split("|") + [""])[:2]
    return {"size": shown, "original": original if original != "x" else ""}


# ---------------------------------------------------------------------------------------------
# probe


def cmd_probe(path):
    info, v = video_stream(path)
    fmt = info.get("format", {})
    pix = v.get("pix_fmt", "")
    depth = v.get("bits_per_raw_sample") or ("10" if "10" in pix else "12" if "12" in pix else "8")
    chroma = "4:2:2" if "422" in pix else "4:4:4" if "444" in pix else "4:2:0" if "420" in pix else pix
    v_start = float(v.get("start_time", 0) or 0)
    audio = [{"codec": s.get("codec_name"), "rate": s.get("sample_rate"), "channels": s.get("channels"),
              "bits": s.get("bits_per_sample") or s.get("bits_per_raw_sample"),
              "start_offset_vs_video_ms": round((float(s.get("start_time", 0) or 0) - v_start) * 1000, 2)}
             for s in info["streams"] if s.get("codec_type") == "audio"]
    tags = dict(fmt.get("tags", {}))
    tags.update(v.get("tags", {}))
    res = {
        "file": path,
        "container": fmt.get("format_name"),
        "duration_s": float(fmt.get("duration", 0) or 0),
        "container_bitrate_mbps": round(int(fmt.get("bit_rate", 0) or 0) / 1e6, 3),
        "codec": v.get("codec_name"), "profile": v.get("profile"), "level": v.get("level"),
        "stream_size": [v.get("width"), v.get("height")],
        "coded_size": [v.get("coded_width"), v.get("coded_height")],
        "sample_aspect_ratio": v.get("sample_aspect_ratio"),
        "pix_fmt": pix, "bit_depth": int(depth), "chroma": chroma,
        "frame_rate": v.get("r_frame_rate"), "avg_frame_rate": v.get("avg_frame_rate"),
        "nb_frames": int(v["nb_frames"]) if v.get("nb_frames", "").isdigit() else None,
        "color": {k: v.get(k) for k in ("color_range", "color_space", "color_transfer", "color_primaries")},
        "field_order": v.get("field_order"),
        "timecode": tags.get("timecode"),
        "creation_time": tags.get("creation_time"),
        "audio": audio,
        "mp4": mp4_sizes(path),
        "mediainfo": mediainfo_size(path),
    }
    sizes = {tuple(int(round(x)) for x in t) for t in res["mp4"]["tkhd"]}
    sizes |= {(e["width"], e["height"]) for e in res["mp4"]["sample_entry"]}
    stream = tuple(res["stream_size"])
    res["container_matches_stream"] = (sizes <= {stream}) if sizes else None
    return res


# ---------------------------------------------------------------------------------------------
# bitrate / GOP / frame continuity


def packets(path):
    txt = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "packet=pts_time,dts_time,size,flags,duration_time", "-of", "csv=p=0", path])
    rows = []
    for line in txt.splitlines():
        parts = line.split(",")
        if len(parts) < 5:
            continue
        pts, dts, dur, size, flags = parts[:5]
        try:
            rows.append((float(pts) if pts not in ("", "N/A") else float(dts),
                         float(dur) if dur not in ("", "N/A") else None, int(size), "K" in flags))
        except ValueError:
            continue
    return rows


def frame_types(path):
    txt = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pict_type",
               "-of", "csv=p=0", path])
    t = [x.strip().strip(",") for x in txt.splitlines() if x.strip()]
    return {k: t.count(k) for k in sorted(set(t))}


def cmd_bitrate(path, window=1.0, with_types=False):
    _, v = video_stream(path)
    fps = ratio(v.get("r_frame_rate")) or ratio(v.get("avg_frame_rate"))
    rows = packets(path)
    if not rows:
        raise SystemExit("no video packets")
    rows.sort(key=lambda r: r[0])
    t0 = rows[0][0]
    frame_dur = 1.0 / fps if fps else (rows[0][1] or 0)
    duration = rows[-1][0] - t0 + frame_dur
    total = sum(r[2] for r in rows)
    sizes = np.array([r[2] for r in rows], dtype=np.float64)
    times = np.array([r[0] - t0 for r in rows])

    # sliding window over whole frames: sum of `n` consecutive frames = `window` seconds
    n = max(1, int(round(window * fps))) if fps else 1
    if len(sizes) >= n:
        c = np.concatenate([[0], np.cumsum(sizes)])
        win = (c[n:] - c[:-n]) * 8 / (n * frame_dur) / 1e6
    else:
        win = np.array([total * 8 / duration / 1e6])

    keys = [i for i, r in enumerate(rows) if r[3]]
    gops = np.diff(keys).tolist() if len(keys) > 1 else []
    key_bytes = sizes[keys].mean() if keys else 0
    other = np.delete(sizes, keys) if keys else sizes

    # continuity: gaps between consecutive presentation times
    d = np.diff(times)
    gaps = [{"at_s": round(float(times[i]), 3), "gap_frames": round(float(d[i] / frame_dur), 2)}
            for i in np.where(d > 1.5 * frame_dur)[0]] if frame_dur else []
    dups = int(np.sum(d < 0.5 * frame_dur)) if frame_dur else 0
    expected = int(round(duration * fps)) if fps else None
    res = {
        "file": path, "fps": fps, "frames": len(rows), "expected_frames": expected,
        "duration_s": round(duration, 3),
        "avg_mbps": round(total * 8 / duration / 1e6, 3),
        "window_s": window,
        "peak_mbps": round(float(win.max()), 3), "min_window_mbps": round(float(win.min()), 3),
        "p95_window_mbps": round(float(np.percentile(win, 95)), 3),
        "frame_bytes": {"mean": int(sizes.mean()), "max": int(sizes.max()), "min": int(sizes.min()),
                        "keyframe_mean": int(key_bytes), "non_keyframe_mean": int(other.mean()) if len(other) else 0},
        "keyframes": len(keys), "gop_lengths": sorted(set(gops)) if gops else ([len(rows)] if keys else []),
        "all_intra": bool(keys) and len(keys) == len(rows),
        "timestamp_gaps": gaps[:50], "timestamp_gap_count": len(gaps), "duplicate_timestamps": dups,
    }
    if with_types:
        res["picture_types"] = frame_types(path)
    return res


# ---------------------------------------------------------------------------------------------
# frame extraction (10-bit code values, whatever the source depth)


def parse_roi(s, w, h):
    if not s:
        cw, ch = w // 4, h // 4
        return (w - cw) // 2 // 2 * 2, (h - ch) // 2 // 2 * 2, cw // 2 * 2, ch // 2 * 2
    x, y, cw, ch = [int(v) for v in s.split(",")]
    if x < 0 or y < 0 or x + cw > w or y + ch > h:
        raise SystemExit("ROI %s is outside the %dx%d picture" % (s, w, h))
    return x // 2 * 2, y // 2 * 2, cw // 2 * 2, ch // 2 * 2


def read_frames(path, roi, count, start=0.0, planes="y", every=1):
    """Yield (Y, Cb, Cr) float arrays in 10-bit code values for `count` frames of the ROI."""
    x, y, w, h = roi
    pix = "gray10le" if planes == "y" else "yuv444p10le"
    vf = "crop=%d:%d:%d:%d" % (w, h, x, y)
    if every > 1:
        vf = "select='not(mod(n\\,%d))',%s" % (every, vf)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-vf", vf, "-frames:v", str(count),
           "-fps_mode", "passthrough", "-pix_fmt", pix, "-f", "rawvideo", "-"]
    raw = run(cmd, binary=True)
    nplanes = 1 if planes == "y" else 3
    fsize = w * h * 2 * nplanes
    for k in range(len(raw) // fsize):
        a = np.frombuffer(raw[k * fsize:(k + 1) * fsize], dtype="<u2").astype(np.float64)
        a = a.reshape(nplanes, h, w)
        yield a


def detrend(p):
    """Remove a fitted plane (lighting gradient) so only noise and texture remain."""
    h, w = p.shape
    yy, xx = np.mgrid[0:h, 0:w]
    A = np.c_[xx.ravel(), yy.ravel(), np.ones(h * w)]
    coef, *_ = np.linalg.lstsq(A, p.ravel(), rcond=None)
    return p - (A @ coef).reshape(h, w)


def laplacian_var(p):
    lap = (-4 * p[1:-1, 1:-1] + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
    return float(lap.var())


def cmd_noise(path, flat=None, detail=None, black=None, frames=30, start=0.0):
    _, v = video_stream(path)
    W, H = v["width"], v["height"]
    res = {"file": path, "frames_used": 0, "units": "10-bit code values (0-1023)"}

    roi = parse_roi(flat, W, H)
    fr = list(read_frames(path, roi, frames, start, planes="yuv"))
    if len(fr) < 2:
        raise SystemExit("need at least 2 decodable frames")
    res["frames_used"] = len(fr)
    Y = np.stack([f[0] for f in fr])
    Cb = np.stack([f[1] for f in fr])
    Cr = np.stack([f[2] for f in fr])
    # temporal noise: frame-to-frame difference / sqrt(2) (static scene on a tripod)
    tn = float(np.mean([np.std(Y[i + 1] - Y[i]) for i in range(len(Y) - 1)]) / math.sqrt(2))
    # temporal noise without scene texture: per-pixel std over time
    tn_pix = float(np.mean(np.std(Y, axis=0)))
    res["flat_roi"] = roi
    res["luma_mean"] = round(float(Y.mean()), 2)
    res["luma_temporal_noise"] = round(tn, 3)
    res["luma_temporal_noise_per_pixel"] = round(tn_pix, 3)
    res["luma_spatial_noise"] = round(float(np.mean([np.std(detrend(p)) for p in Y])), 3)
    res["chroma_spatial_noise_cb"] = round(float(np.mean([np.std(detrend(p)) for p in Cb])), 3)
    res["chroma_spatial_noise_cr"] = round(float(np.mean([np.std(detrend(p)) for p in Cr])), 3)
    res["chroma_temporal_noise"] = round(float(np.mean([np.std(Cb[i + 1] - Cb[i]) + np.std(Cr[i + 1] - Cr[i])
                                                        for i in range(len(Cb) - 1)]) / (2 * math.sqrt(2))), 3)
    # residual frame-to-frame correlation: temporal NR makes noise in frame t correlate with t-1
    a = np.stack([detrend(p) for p in Y])
    corr = [np.corrcoef(a[i].ravel(), a[i + 1].ravel())[0, 1] for i in range(len(a) - 1)]
    res["noise_frame_to_frame_correlation"] = round(float(np.mean(corr)), 4)

    if detail:
        d = list(read_frames(path, parse_roi(detail, W, H), min(frames, 10), start))
        res["detail_roi"] = parse_roi(detail, W, H)
        res["detail_laplacian_var"] = round(float(np.mean([laplacian_var(f[0]) for f in d])), 2)
    if black:
        b = np.stack([f[0] for f in read_frames(path, parse_roi(black, W, H), min(frames, 10), start)])
        res["black_roi"] = parse_roi(black, W, H)
        res["black_level"] = {"mean": round(float(b.mean()), 2), "p01": round(float(np.percentile(b, 1)), 2),
                              "p50": round(float(np.percentile(b, 50)), 2), "p99": round(float(np.percentile(b, 99)), 2)}
    return res


# ---------------------------------------------------------------------------------------------
# resolution: real detail vs upscale


def band_energy(p, axis):
    """Share of (detrended) spectral energy per band of the axis' Nyquist, rows=axis 0."""
    p = detrend(p)
    n = p.shape[axis]
    win = np.hanning(n)
    p = p * (win[:, None] if axis == 0 else win[None, :])
    spec = np.abs(np.fft.rfft(p, axis=axis)) ** 2
    prof = spec.mean(axis=1 - axis)[1:]
    f = np.arange(1, len(prof) + 1) / len(prof)          # fraction of Nyquist
    tot = prof.sum()
    bands = {}
    for lo, hi in ((0.25, 0.5), (0.5, 0.75), (0.75, 0.9), (0.9, 1.01)):
        bands["%.2f-%.2f" % (lo, min(hi, 1.0))] = float(prof[(f >= lo) & (f < hi)].sum() / tot)
    # highest frequency where the smoothed spectrum still holds >= 10% of its low-mid level
    k = max(3, len(prof) // 50)
    smooth = np.convolve(prof, np.ones(k) / k, mode="same")
    mid = smooth[(f >= 0.1) & (f < 0.3)].mean()
    above = np.where(smooth >= 0.1 * mid)[0]
    bands["cutoff_estimate"] = round(float(f[above[-1]]), 3) if len(above) else None
    return bands


def roundtrip_psnr(p, size):
    """Downscale a (h,w) plane to `size` (h2,w2) with Lanczos and back; PSNR vs original."""
    h, w = p.shape
    h2, w2 = size
    src = np.clip(p, 0, 1023).astype("<u2").tobytes()
    vf = "scale=%d:%d:flags=lanczos,scale=%d:%d:flags=lanczos" % (w2, h2, w, h)
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray10le", "-s", "%dx%d" % (w, h),
                          "-i", "-", "-vf", vf, "-pix_fmt", "gray10le", "-f", "rawvideo", "-"],
                         input=src, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if out.returncode:
        raise SystemExit(out.stderr.decode()[-1000:])
    q = np.frombuffer(out.stdout, dtype="<u2").astype(np.float64).reshape(h, w)
    mse = float(np.mean((p - q) ** 2))
    return 99.0 if mse == 0 else 10 * math.log10(1023.0 ** 2 / mse)


def cmd_resolution(path, at=1.0, roi=None, heights=None, widths=None):
    _, v = video_stream(path)
    W, H = v["width"], v["height"]
    r = parse_roi(roi, W, H) if roi else (0, 0, W // 2 * 2, H // 2 * 2)
    frame = next(read_frames(path, r, 1, at))[0]
    res = {"file": path, "roi": r, "stream_size": [W, H],
           "vertical_bands": band_energy(frame, 0), "horizontal_bands": band_energy(frame, 1),
           "roundtrip_psnr_db": {}}
    h, w = frame.shape
    for hh in heights or []:
        nh = int(round(h * hh / H)) // 2 * 2
        res["roundtrip_psnr_db"]["rows %d (of %d)" % (hh, H)] = round(roundtrip_psnr(frame, (nh, w)), 2)
    for ww in widths or []:
        nw = int(round(w * ww / W)) // 2 * 2
        res["roundtrip_psnr_db"]["cols %d (of %d)" % (ww, W)] = round(roundtrip_psnr(frame, (h, nw)), 2)
    res["how_to_read"] = ("Read the numbers RELATIVE to a reference clip of the same scene (absolute values depend on "
                          "the scene). A clearly higher round-trip PSNR at a smaller size, less energy in the 0.75-1.00 "
                          "bands and a lower cutoff_estimate along one axis mean that axis holds no detail above that "
                          "size: it was stretched from about that size (cutoff ~ native/stream).")
    return res


# ---------------------------------------------------------------------------------------------
# compare


def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = prefix + k
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[key] = v
    return out


def cmd_compare(a, b, args):
    ra = {"bitrate": cmd_bitrate(a, args.window), "noise": cmd_noise(a, args.flat, args.detail, args.black, args.frames, args.start)}
    rb = {"bitrate": cmd_bitrate(b, args.window), "noise": cmd_noise(b, args.flat, args.detail, args.black, args.frames, args.start)}
    fa, fb = flatten(ra), flatten(rb)
    rows = []
    for k in fa:
        if k in fb:
            ratio_ = (fb[k] / fa[k]) if fa[k] else None
            rows.append({"metric": k, "a": fa[k], "b": fb[k], "b_over_a": round(ratio_, 3) if ratio_ is not None else None})
    return {"a": a, "b": b, "rows": rows}


# ---------------------------------------------------------------------------------------------


def show(res, as_json):
    if as_json:
        print(json.dumps(res, indent=1, default=str))
        return
    if "rows" in res:
        print("A: %s\nB: %s" % (res["a"], res["b"]))
        print("%-44s %14s %14s %8s" % ("metric", "A", "B", "B/A"))
        for r in res["rows"]:
            print("%-44s %14s %14s %8s" % (r["metric"], r["a"], r["b"], r["b_over_a"]))
        return
    for k, v in res.items():
        print("%-34s %s" % (k, json.dumps(v, default=str) if isinstance(v, (dict, list)) else v))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="JSON output")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe"); p.add_argument("file")
    p = sub.add_parser("bitrate"); p.add_argument("file")
    p.add_argument("--window", type=float, default=1.0, help="peak window in seconds (default 1)")
    p.add_argument("--types", action="store_true", help="also count I/P/B pictures (decodes the clip: slow)")
    for name in ("noise", "compare"):
        p = sub.add_parser(name)
        if name == "compare":
            p.add_argument("a"); p.add_argument("b")
            p.add_argument("--window", type=float, default=1.0)
        else:
            p.add_argument("file")
        p.add_argument("--flat", help="x,y,w,h of a flat, evenly lit area (grey card/wall). Default: centre quarter")
        p.add_argument("--detail", help="x,y,w,h of a textured area (fabric, foliage, test chart)")
        p.add_argument("--black", help="x,y,w,h of a black area (lens cap clip, black flock)")
        p.add_argument("--frames", type=int, default=30)
        p.add_argument("--start", type=float, default=1.0, help="seconds to skip (exposure settling)")
    p = sub.add_parser("resolution"); p.add_argument("file")
    p.add_argument("--at", type=float, default=1.0, help="time of the frame to analyse (s)")
    p.add_argument("--roi", help="x,y,w,h (default: whole frame)")
    p.add_argument("--heights", type=lambda s: [int(x) for x in s.split(",")], help="candidate native heights, e.g. 2160,2438")
    p.add_argument("--widths", type=lambda s: [int(x) for x in s.split(",")], help="candidate native widths")
    args = ap.parse_args(argv)
    need_tools()
    if args.cmd == "probe":
        res = cmd_probe(args.file)
    elif args.cmd == "bitrate":
        res = cmd_bitrate(args.file, args.window, args.types)
    elif args.cmd == "noise":
        res = cmd_noise(args.file, args.flat, args.detail, args.black, args.frames, args.start)
    elif args.cmd == "resolution":
        res = cmd_resolution(args.file, args.at, args.roi, args.heights, args.widths)
    else:
        res = cmd_compare(args.a, args.b, args)
    show(res, args.json)


if __name__ == "__main__":
    sys.exit(main())
