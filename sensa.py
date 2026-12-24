"""Public SenSa interface for the PreplayWM invisible wall experiment."""

from contextlib import contextmanager
import secrets
import struct
import sys
import time
from pathlib import Path
import numpy as np
from evaluator import P, require

sys.path.insert(0, str(Path(__file__).resolve().parent / "verification"))
from channel import pack, read
from access import connection

from evidence import Transcript, magic


def image(frame):
    require(
        frame.shape == (224, 224, 3) and frame.dtype == np.uint8,
        "224 x 224 RGB required",
    )
    return pack(frame.tobytes())


class Controller:
    def __init__(self, conn, count):
        self.socket = conn
        self.remaining = count
        self.active = False
        nonce = secrets.token_bytes(32)
        request = magic("wall") + nonce + bytes([count])
        conn.sendall(request)
        require(
            read(conn, 64) == bytes.fromhex(P["controller_commitment"]) + nonce,
            "controller declaration",
        )
        self.nonce = nonce.hex()
        self.socket = Transcript(conn, request)

    def begin(self, goal):
        require(not self.active and self.remaining > 0, "episode count")
        self.socket.sendall(image(goal))
        self.calls = []
        self.active = True

    def act(self, frame):
        require(self.active and len(self.calls) < 140, "action budget")
        data = b"A" + image(frame)
        t = time.monotonic_ns()
        self.socket.sendall(data)
        response = read(self.socket, 48)
        dt = (time.monotonic_ns() - t) * 1e-6
        a = np.frombuffer(response[:40], dtype="<f8")
        require(np.isfinite(a).all() and (abs(a) <= 1).all(), "action")
        cost = struct.unpack("!Q", response[40:])[0] * 1e-6
        self.calls.append([len(self.calls) + 1, cost, dt, *a.tolist()])
        return a.astype(np.float32)

    def finish(self, frame):
        require(self.active and self.calls, "episode state")
        self.socket.sendall(b"E" + image(frame))
        require(read(self.socket, 1) == b"K", "episode end")
        self.remaining -= 1
        self.active = False


@contextmanager
def session(count, directory=None):
    """Run up to 150 episodes in one session, sequentially."""
    require(type(count) is int and 1 <= count <= 150, "1 to 150 episodes")
    with connection("wall", 3600) as conn:
        agent = Controller(conn, count)
        yield agent
        require(agent.remaining == 0, "incomplete session")
        agent.socket.complete(read, directory)
