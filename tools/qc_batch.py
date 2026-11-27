#!/usr/bin/env python3
"""qc_batch.py - run video_qc probe + bitrate on every clip of a folder; write JSON and a CSV summary.

usage: python3 tools/qc_batch.py <folder with clips> [--out results/qc_YYYYmmdd_HHMM] [--types]
       python3 tools/qc_batch.py <folder> --crops "x,y,w,h" --at 2.0     (also save 1:1 PNG crops for A/B viewing)

Nothing here touches a camera. Clips are read only.
"""
import argparse
import csv
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video_qc as q  # noqa: E402

EXT = (".mp4", ".mov", ".mxf", ".mkv")


def crop_png(clip, roi, at, out):
    x, y, w, h = [int(v) for v in roi.split(",")]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", clip, "-frames:v", "1",
                    "-vf", "crop=%d:%d:%d:%d" % (w, h, x, y), "-pix_fmt", "rgb48be", out], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--out")
    ap.add_argument("--types", action="store_true", help="count I/P/B pictures (slow)")
    ap.add_argument("--crops", help="x,y,w,h: also write a 16-bit PNG crop of every clip (no scaling)")
    ap.add_argument("--at", type=float, default=2.0, help="time of the crop frame (s)")
    a = ap.parse_args()
    q.need_tools()
    clips = sorted(os.path.join(a.folder, f) for f in os.listdir(a.folder)
                   if f.lower().endswith(EXT) and not f.startswith("."))
    if not clips:
        raise SystemExit("no clips (%s) in %s" % ("/".join(EXT), a.folder))
    out = a.out or os.path.join("results", "qc_" + datetime.datetime.now().strftime("%Y%m%d_%H%M"))
    os.makedirs(out, exist_ok=True)
    rows = []
    for c in clips:
        name = os.path.basename(c)
        print("..", name, flush=True)
        p = q.cmd_probe(c)
        b = q.cmd_bitrate(c, 1.0, a.types)
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump({"probe": p, "bitrate": b}, f, indent=1, default=str)
        if a.crops:
            crop_png(c, a.crops, a.at, os.path.join(out, name + ".crop.png"))
        rows.append({
            "clip": name, "codec": p["codec"], "profile": p["profile"],
            "stream": "%sx%s" % tuple(p["stream_size"]),
            "container": ";".join("%dx%d" % (round(t[0]), round(t[1])) for t in p["mp4"].get("tkhd", [])),
            "container_matches_stream": p["container_matches_stream"],
            "depth": p["bit_depth"], "chroma": p["chroma"], "fps": p["frame_rate"],
            "duration_s": round(p["duration_s"], 2), "avg_mbps": b["avg_mbps"], "peak_mbps": b["peak_mbps"],
            "gop": "/".join(str(g) for g in b["gop_lengths"]), "all_intra": b["all_intra"],
            "frames": b["frames"], "expected_frames": b["expected_frames"],
            "gaps": b["timestamp_gap_count"], "dup_ts": b["duplicate_timestamps"],
            "transfer": p["color"]["color_transfer"], "primaries": p["color"]["color_primaries"],
            "audio": ";".join("%s/%s/%sch" % (x["codec"], x["rate"], x["channels"]) for x in p["audio"]),
        })
    with open(os.path.join(out, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", os.path.join(out, "summary.csv"))
    bad = [r["clip"] for r in rows if r["gaps"] or r["dup_ts"] or r["container_matches_stream"] is False]
    if bad:
        print("CHECK THESE (timestamp gaps / duplicates / container size differs from stream):", ", ".join(bad))


if __name__ == "__main__":
    main()
