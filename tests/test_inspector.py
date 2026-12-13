# -*- coding: utf-8 -*-
import json
import os
import struct
import tempfile
import unittest
import video_inspector as vi


def _box(box_type: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), box_type) + payload


def _make_minimal_mp4(path: str) -> None:
    ftyp = _box(b"ftyp", b"isom\x00\x00\x02\x00isomiso2mp41")
    # version 0 mvhd: version/flags(4) + ctime(4) + mtime(4) + timescale(4) + duration(4) + rest(80)
    mvhd_payload = struct.pack(">IIIII", 0, 0, 0, 1000, 5000) + b"\x00" * 80
    mvhd = _box(b"mvhd", mvhd_payload)
    moov = _box(b"moov", mvhd)
    with open(path, "wb") as f:
        f.write(ftyp + moov)


class TestVideoInspector(unittest.TestCase):
    def test_helpers(self):
        self.assertEqual(vi.format_size(512), "512 B")
        self.assertIn("MB", vi.format_size(5 * 1024 * 1024))
        self.assertEqual(vi.format_duration(65.5), "01:05.500")

    def test_synthetic_mp4_cli_and_json_export(self):
        with tempfile.TemporaryDirectory() as td:
            mp4 = os.path.join(td, "sample.mp4")
            out_json = os.path.join(td, "report.json")
            _make_minimal_mp4(mp4)

            rc = vi.run_cli(["-i", mp4, "--hash", "--json", out_json])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(out_json))
            with open(out_json, encoding="utf-8") as f:
                data = json.load(f)
            items = data["results"] if isinstance(data, dict) and "results" in data else data
            self.assertEqual(len(items), 1)
            self.assertEqual(os.path.basename(items[0]["filename"]), "sample.mp4")
            self.assertTrue(items[0].get("sha256"))

    def test_easter(self):
        self.assertEqual(vi.run_cli(["--easter"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
