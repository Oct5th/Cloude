#!/usr/bin/env python3
"""Self-test of tools/video_qc.py on synthetic clips whose answer is known.

Run:  python3 -m unittest tests/test_video_qc.py -v      (needs ffmpeg with libx264, numpy)
No camera and no camera footage are needed.
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import video_qc as q  # noqa: E402

TMP = tempfile.mkdtemp(prefix="video_qc_test_")


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def path(name):
    return os.path.join(TMP, name)


class Clips:
    made = False

    @classmethod
    def make(cls):
        if cls.made:
            return
        src = "testsrc2=s=640x360:r=24000/1001:d=6,noise=alls=10:allf=t"
        # bit rate: 8 Mb/s CBR-like, GOP 12, 10-bit 4:2:2
        ff("-f", "lavfi", "-i", src, "-c:v", "libx264", "-pix_fmt", "yuv422p10le", "-b:v", "8M", "-maxrate", "8M",
           "-bufsize", "4M", "-g", "12", "-keyint_min", "12", "-sc_threshold", "0", path("rate8.mp4"))
        # all-intra
        ff("-f", "lavfi", "-i", src, "-c:v", "libx264", "-pix_fmt", "yuv422p10le", "-g", "1", "-crf", "20", path("intra.mp4"))
        # dropped frames 30..32 with timestamps kept
        ff("-f", "lavfi", "-i", src, "-vf", "select='not(between(n\\,30\\,32))'", "-fps_mode", "passthrough",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", path("drop.mp4"))
        # noise: flat grey + temporal noise; second clip with a temporal-only denoiser
        grey = "color=c=0x808080:s=320x240:r=24:d=3,format=yuv444p,noise=alls=12:allf=t"
        ff("-f", "lavfi", "-i", grey, "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p10le", path("nr_off.mp4"))
        ff("-f", "lavfi", "-i", grey + ",hqdn3d=0:0:9:9", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p10le",
           path("nr_on.mp4"))
        # resolution: full-band static texture, native 640x426 vs 640x320 stretched vertically to 640x426
        tex = "color=c=0x808080:s=%s:r=24:d=2,format=yuv444p,noise=alls=40:allf=0"
        ff("-f", "lavfi", "-i", tex % "640x426", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p10le", path("native.mp4"))
        ff("-f", "lavfi", "-i", (tex % "640x320") + ",scale=640:426:flags=bicubic", "-c:v", "libx264", "-qp", "0",
           "-pix_fmt", "yuv444p10le", path("upscaled.mp4"))
        cls.made = True


class VideoQcTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Clips.make()

    def test_probe_sizes_and_depth(self):
        r = q.cmd_probe(path("rate8.mp4"))
        self.assertEqual(r["stream_size"], [640, 360])
        self.assertEqual(r["bit_depth"], 10)
        self.assertEqual(r["chroma"], "4:2:2")
        self.assertTrue(r["container_matches_stream"])
        self.assertEqual(r["mp4"]["sample_entry"][0]["height"], 360)

    def test_bitrate_average_and_gop(self):
        r = q.cmd_bitrate(path("rate8.mp4"))
        self.assertAlmostEqual(r["avg_mbps"], 8.0, delta=2.0)
        self.assertGreaterEqual(r["peak_mbps"], r["avg_mbps"])
        self.assertEqual(r["gop_lengths"], [12])
        self.assertFalse(r["all_intra"])
        self.assertEqual(r["timestamp_gap_count"], 0)

    def test_all_intra(self):
        self.assertTrue(q.cmd_bitrate(path("intra.mp4"))["all_intra"])

    def test_dropped_frames_found(self):
        r = q.cmd_bitrate(path("drop.mp4"))
        self.assertEqual(r["timestamp_gap_count"], 1)
        self.assertAlmostEqual(r["timestamp_gaps"][0]["gap_frames"], 4.0, delta=0.1)

    def test_temporal_nr_detected(self):
        off = q.cmd_noise(path("nr_off.mp4"), frames=20, start=0.2)
        on = q.cmd_noise(path("nr_on.mp4"), frames=20, start=0.2)
        self.assertLess(on["luma_temporal_noise"], 0.8 * off["luma_temporal_noise"])
        self.assertGreater(on["noise_frame_to_frame_correlation"], off["noise_frame_to_frame_correlation"] + 0.1)
        self.assertAlmostEqual(off["luma_mean"], 128 * 4, delta=10)   # 0x80 in 8 bit = ~512 in 10 bit

    def test_vertical_upscale_detected(self):
        nat = q.cmd_resolution(path("native.mp4"), at=0.5, heights=[320])
        up = q.cmd_resolution(path("upscaled.mp4"), at=0.5, heights=[320])
        k = "rows 320 (of 426)"
        self.assertGreater(up["roundtrip_psnr_db"][k], nat["roundtrip_psnr_db"][k] + 6)
        self.assertLess(up["vertical_bands"]["0.90-1.00"], nat["vertical_bands"]["0.90-1.00"] / 3)
        self.assertLess(up["vertical_bands"]["cutoff_estimate"], 0.95)
        self.assertGreaterEqual(nat["vertical_bands"]["cutoff_estimate"], 0.98)
        self.assertGreaterEqual(up["horizontal_bands"]["cutoff_estimate"], 0.98)
        # horizontal axis was not upscaled: similar energy
        self.assertAlmostEqual(up["horizontal_bands"]["0.90-1.00"], nat["horizontal_bands"]["0.90-1.00"],
                               delta=nat["horizontal_bands"]["0.90-1.00"] * 0.5)


if __name__ == "__main__":
    unittest.main()
