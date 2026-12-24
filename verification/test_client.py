"""Offline checks for input bounds and connection handling. No session is requested."""

from pathlib import Path
import struct
import unittest
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research import panel
import sensa
import access
import numpy as np


class Stream:
    def __init__(self):
        self.sent = []
        self.data = b""

    def sendall(self, b):
        self.sent.append(b)
        if len(self.sent) == 1:
            self.data = bytes.fromhex(sensa.P["controller_commitment"]) + b[32:64]
        elif b[:1] == b"A":
            self.data = struct.pack("<5d", 0.0, 1.0, -1.0, 0.0, 0.0) + struct.pack(
                "!Q", 2000000
            )
        elif b[:1] == b"E":
            self.data = b"K"

    def recv_into(self, buffer):
        n = min(len(self.data), len(buffer))
        buffer[:n] = self.data[:n]
        self.data = self.data[n:]
        return n


class Bounds(unittest.TestCase):
    def test_panel(self):
        self.assertEqual(len(panel(list(range(50)), 3)), 150)
        for t, n in [
            ([], 1),
            ([0, 0], 1),
            ([True], 1),
            ([-1], 1),
            ([50], 1),
            ([1], 4),
            ([1], 0),
        ]:
            with self.assertRaises(ValueError):
                panel(t, n)
        for n in (0, True, 151):
            with self.assertRaises(ValueError), sensa.session(n):
                pass

    def test_stream(self):
        stream = Stream()
        agent = sensa.Controller(stream, 1)
        frame = np.zeros((224, 224, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            agent.begin(frame[:200])
        agent.begin(frame)
        self.assertRaises(ValueError, agent.finish, frame)
        for _ in range(140):
            self.assertTupleEqual(tuple(agent.act(frame)), (0, 1, -1, 0, 0))
        self.assertRaises(ValueError, agent.act, frame)
        agent.finish(frame)
        self.assertRaises(ValueError, agent.begin, frame)
        self.assertEqual(agent.remaining, 0)
        self.assertEqual(agent.calls[-1][1], 2.0)

    def test_request(self):
        key, body = access.request("wall")
        self.assertIsNone(access.parse(body.replace("wall", "cube")))
        self.assertRaises(ValueError, access.request, "cube")
        kind, public = access.parse(body)
        host = "example-research.trycloudflare.com"
        response = access.answer(public, 30, kind, host, b"a" * 32, b"b" * 32)
        item = dict(body=response, user=dict(id=access.OWNER))
        self.assertEqual(
            access.unlock(item, key, 30, kind), (host, (b"a" * 32).hex(), b"b" * 32)
        )
        self.assertIsNone(access.unlock(item, key, 29, kind))
        self.assertIsNone(access.unlock(dict(item, user=dict(id=1)), key, 30, kind))
        with (
            patch.object(time, "time", return_value=time.time() + 180),
            self.assertRaises(ValueError),
        ):
            access.unlock(item, key, 30, kind)


if __name__ == "__main__":
    unittest.main()
