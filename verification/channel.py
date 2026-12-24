"""A bounded observation/action stream. No remote commands, files or executable objects."""

import socket
import ssl
import struct
import zlib


def require(ok, label):
    if not ok:
        raise ValueError(label)


def secure(sock, server, *, key):
    require(server, "research endpoint")
    require(
        len(key) == 32 and ssl.HAS_PSK,
        "a private session key and TLS PSK support are required",
    )
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    # CPython 3.13's PSK interface with a single authenticated, ephemeral-key suite.
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.set_ciphers("ECDHE-PSK-CHACHA20-POLY1305")
    ctx.set_psk_server_callback(lambda who: key if who == "visual-planning" else b"")
    sock.settimeout(90)
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return ctx.wrap_socket(sock, server_side=server)


def read(sock, n):
    out = bytearray(n)
    v = memoryview(out)
    while len(v):
        size = sock.recv_into(v)
        if not size:
            raise EOFError("incomplete exchange")
        v = v[size:]
    return bytes(out)


def pack(data):
    data = zlib.compress(data, 1)
    return struct.pack("!I", len(data)) + data


def unpack(sock, size):
    n = struct.unpack("!I", read(sock, 4))[0]
    require(0 < n <= size + 1024, "packet length")
    z = zlib.decompressobj()
    raw = z.decompress(read(sock, n), size + 1)
    require(
        len(raw) == size and z.eof and not z.unused_data and not z.unconsumed_tail,
        "observation length",
    )
    return raw
