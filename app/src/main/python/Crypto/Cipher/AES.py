"""Minimal pure-Python AES (CBC) with a PyCryptodome-compatible surface.

Only what this project needs:
    AES.new(key, AES.MODE_CBC, iv)  -> cipher with .encrypt() / .decrypt()
"""

MODE_ECB = 1
MODE_CBC = 2
block_size = 16


# ── GF(2^8) helpers ────────────────────────────────────────────────────
def _gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x = _gmul(_x, 3)
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _inv(a):
    return 0 if a == 0 else _EXP[255 - _LOG[a]]


def _build_sbox():
    sbox = [0] * 256
    for i in range(256):
        b = _inv(i)
        s = b
        for _ in range(4):
            b = ((b << 1) | (b >> 7)) & 0xFF
            s ^= b
        sbox[i] = s ^ 0x63
    return sbox


_SBOX = _build_sbox()
_SBOX_INV = [0] * 256
for _i, _v in enumerate(_SBOX):
    _SBOX_INV[_v] = _i


def _build_tables():
    te0 = [0] * 256
    te1 = [0] * 256
    te2 = [0] * 256
    te3 = [0] * 256
    td0 = [0] * 256
    td1 = [0] * 256
    td2 = [0] * 256
    td3 = [0] * 256
    for i in range(256):
        s = _SBOX[i]
        s2 = _gmul(s, 2)
        s3 = _gmul(s, 3)
        te0[i] = (s2 << 24) | (s << 16) | (s << 8) | s3
        te1[i] = (s3 << 24) | (s2 << 16) | (s << 8) | s
        te2[i] = (s << 24) | (s3 << 16) | (s2 << 8) | s
        te3[i] = (s << 24) | (s << 16) | (s3 << 8) | s2

        v = _SBOX_INV[i]
        v9 = _gmul(v, 9)
        v11 = _gmul(v, 11)
        v13 = _gmul(v, 13)
        v14 = _gmul(v, 14)
        td0[i] = (v14 << 24) | (v9 << 16) | (v13 << 8) | v11
        td1[i] = (v11 << 24) | (v14 << 16) | (v9 << 8) | v13
        td2[i] = (v13 << 24) | (v11 << 16) | (v14 << 8) | v9
        td3[i] = (v9 << 24) | (v13 << 16) | (v11 << 8) | v14
    return te0, te1, te2, te3, td0, td1, td2, td3


_TE0, _TE1, _TE2, _TE3, _TD0, _TD1, _TD2, _TD3 = _build_tables()

_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36, 0x6C, 0xD8, 0xAB, 0x4D]


class _AESCore:
    def __init__(self, key: bytes):
        key = bytes(key)
        if len(key) not in (16, 24, 32):
            raise ValueError("Incorrect AES key length (%d bytes)" % len(key))
        self.nk = len(key) // 4
        self.nr = self.nk + 6
        self.rk = self._expand(key)
        self.drk = self._build_drk()

    def _expand(self, key: bytes):
        nk = self.nk
        nr = self.nr
        w = [int.from_bytes(key[4 * i:4 * i + 4], "big") for i in range(nk)]
        for i in range(nk, 4 * (nr + 1)):
            t = w[i - 1]
            if i % nk == 0:
                t = ((t << 8) | (t >> 24)) & 0xFFFFFFFF
                t = (_SBOX[(t >> 24) & 0xFF] << 24) | (_SBOX[(t >> 16) & 0xFF] << 16) | \
                    (_SBOX[(t >> 8) & 0xFF] << 8) | _SBOX[t & 0xFF]
                t ^= _RCON[i // nk - 1] << 24
            elif nk > 6 and i % nk == 4:
                t = (_SBOX[(t >> 24) & 0xFF] << 24) | (_SBOX[(t >> 16) & 0xFF] << 16) | \
                    (_SBOX[(t >> 8) & 0xFF] << 8) | _SBOX[t & 0xFF]
            w.append(w[i - nk] ^ t)
        return w

    @staticmethod
    def _invmix(w):
        b0 = (w >> 24) & 0xFF
        b1 = (w >> 16) & 0xFF
        b2 = (w >> 8) & 0xFF
        b3 = w & 0xFF
        o0 = _gmul(b0, 14) ^ _gmul(b1, 11) ^ _gmul(b2, 13) ^ _gmul(b3, 9)
        o1 = _gmul(b0, 9) ^ _gmul(b1, 14) ^ _gmul(b2, 11) ^ _gmul(b3, 13)
        o2 = _gmul(b0, 13) ^ _gmul(b1, 9) ^ _gmul(b2, 14) ^ _gmul(b3, 11)
        o3 = _gmul(b0, 11) ^ _gmul(b1, 13) ^ _gmul(b2, 9) ^ _gmul(b3, 14)
        return (o0 << 24) | (o1 << 16) | (o2 << 8) | o3

    def _build_drk(self):
        rk = self.rk
        nr = self.nr
        drk = [rk[4 * nr], rk[4 * nr + 1], rk[4 * nr + 2], rk[4 * nr + 3]]
        for r in range(nr - 1, 0, -1):
            base = 4 * r
            for j in range(4):
                drk.append(self._invmix(rk[base + j]))
        drk.extend(rk[0:4])
        return drk

    def encrypt_block(self, s0, s1, s2, s3):
        rk = self.rk
        nr = self.nr
        te0, te1, te2, te3 = _TE0, _TE1, _TE2, _TE3
        s0 ^= rk[0]
        s1 ^= rk[1]
        s2 ^= rk[2]
        s3 ^= rk[3]
        k = 4
        for _ in range(nr - 1):
            t0 = te0[(s0 >> 24) & 0xFF] ^ te1[(s1 >> 16) & 0xFF] ^ te2[(s2 >> 8) & 0xFF] ^ te3[s3 & 0xFF] ^ rk[k]
            t1 = te0[(s1 >> 24) & 0xFF] ^ te1[(s2 >> 16) & 0xFF] ^ te2[(s3 >> 8) & 0xFF] ^ te3[s0 & 0xFF] ^ rk[k + 1]
            t2 = te0[(s2 >> 24) & 0xFF] ^ te1[(s3 >> 16) & 0xFF] ^ te2[(s0 >> 8) & 0xFF] ^ te3[s1 & 0xFF] ^ rk[k + 2]
            t3 = te0[(s3 >> 24) & 0xFF] ^ te1[(s0 >> 16) & 0xFF] ^ te2[(s1 >> 8) & 0xFF] ^ te3[s2 & 0xFF] ^ rk[k + 3]
            s0, s1, s2, s3 = t0, t1, t2, t3
            k += 4
        sb = _SBOX
        t0 = ((sb[(s0 >> 24) & 0xFF] << 24) | (sb[(s1 >> 16) & 0xFF] << 16) |
              (sb[(s2 >> 8) & 0xFF] << 8) | sb[s3 & 0xFF]) ^ rk[k]
        t1 = ((sb[(s1 >> 24) & 0xFF] << 24) | (sb[(s2 >> 16) & 0xFF] << 16) |
              (sb[(s3 >> 8) & 0xFF] << 8) | sb[s0 & 0xFF]) ^ rk[k + 1]
        t2 = ((sb[(s2 >> 24) & 0xFF] << 24) | (sb[(s3 >> 16) & 0xFF] << 16) |
              (sb[(s0 >> 8) & 0xFF] << 8) | sb[s1 & 0xFF]) ^ rk[k + 2]
        t3 = ((sb[(s3 >> 24) & 0xFF] << 24) | (sb[(s0 >> 16) & 0xFF] << 16) |
              (sb[(s1 >> 8) & 0xFF] << 8) | sb[s2 & 0xFF]) ^ rk[k + 3]
        return t0, t1, t2, t3

    def decrypt_block(self, s0, s1, s2, s3):
        drk = self.drk
        nr = self.nr
        td0, td1, td2, td3 = _TD0, _TD1, _TD2, _TD3
        s0 ^= drk[0]
        s1 ^= drk[1]
        s2 ^= drk[2]
        s3 ^= drk[3]
        k = 4
        for _ in range(nr - 1):
            t0 = td0[(s0 >> 24) & 0xFF] ^ td1[(s3 >> 16) & 0xFF] ^ td2[(s2 >> 8) & 0xFF] ^ td3[s1 & 0xFF] ^ drk[k]
            t1 = td0[(s1 >> 24) & 0xFF] ^ td1[(s0 >> 16) & 0xFF] ^ td2[(s3 >> 8) & 0xFF] ^ td3[s2 & 0xFF] ^ drk[k + 1]
            t2 = td0[(s2 >> 24) & 0xFF] ^ td1[(s1 >> 16) & 0xFF] ^ td2[(s0 >> 8) & 0xFF] ^ td3[s3 & 0xFF] ^ drk[k + 2]
            t3 = td0[(s3 >> 24) & 0xFF] ^ td1[(s2 >> 16) & 0xFF] ^ td2[(s1 >> 8) & 0xFF] ^ td3[s0 & 0xFF] ^ drk[k + 3]
            s0, s1, s2, s3 = t0, t1, t2, t3
            k += 4
        si = _SBOX_INV
        t0 = ((si[(s0 >> 24) & 0xFF] << 24) | (si[(s3 >> 16) & 0xFF] << 16) |
              (si[(s2 >> 8) & 0xFF] << 8) | si[s1 & 0xFF]) ^ drk[k]
        t1 = ((si[(s1 >> 24) & 0xFF] << 24) | (si[(s0 >> 16) & 0xFF] << 16) |
              (si[(s3 >> 8) & 0xFF] << 8) | si[s2 & 0xFF]) ^ drk[k + 1]
        t2 = ((si[(s2 >> 24) & 0xFF] << 24) | (si[(s1 >> 16) & 0xFF] << 16) |
              (si[(s0 >> 8) & 0xFF] << 8) | si[s3 & 0xFF]) ^ drk[k + 2]
        t3 = ((si[(s3 >> 24) & 0xFF] << 24) | (si[(s2 >> 16) & 0xFF] << 16) |
              (si[(s1 >> 8) & 0xFF] << 8) | si[s0 & 0xFF]) ^ drk[k + 3]
        return t0, t1, t2, t3


class _CBC:
    def __init__(self, key: bytes, iv: bytes):
        if iv is None or len(iv) != 16:
            raise ValueError("Incorrect IV length (it must be 16 bytes long)")
        self._core = _AESCore(key)
        self._iv = bytes(iv)

    def encrypt(self, data: bytes) -> bytes:
        data = bytes(data)
        if len(data) % 16:
            raise ValueError("Data must be aligned to 16 byte blocks")
        out = bytearray(len(data))
        iv = self._iv
        p0 = int.from_bytes(iv[0:4], "big")
        p1 = int.from_bytes(iv[4:8], "big")
        p2 = int.from_bytes(iv[8:12], "big")
        p3 = int.from_bytes(iv[12:16], "big")
        for off in range(0, len(data), 16):
            b = data[off:off + 16]
            s0 = (int.from_bytes(b[0:4], "big") ^ p0)
            s1 = (int.from_bytes(b[4:8], "big") ^ p1)
            s2 = (int.from_bytes(b[8:12], "big") ^ p2)
            s3 = (int.from_bytes(b[12:16], "big") ^ p3)
            c0, c1, c2, c3 = self._core.encrypt_block(s0, s1, s2, s3)
            out[off:off + 4] = c0.to_bytes(4, "big")
            out[off + 4:off + 8] = c1.to_bytes(4, "big")
            out[off + 8:off + 12] = c2.to_bytes(4, "big")
            out[off + 12:off + 16] = c3.to_bytes(4, "big")
            p0, p1, p2, p3 = c0, c1, c2, c3
        return bytes(out)

    def decrypt(self, data: bytes) -> bytes:
        data = bytes(data)
        if len(data) % 16:
            raise ValueError("Data must be aligned to 16 byte blocks")
        out = bytearray(len(data))
        iv = self._iv
        p0 = int.from_bytes(iv[0:4], "big")
        p1 = int.from_bytes(iv[4:8], "big")
        p2 = int.from_bytes(iv[8:12], "big")
        p3 = int.from_bytes(iv[12:16], "big")
        for off in range(0, len(data), 16):
            b = data[off:off + 16]
            c0 = int.from_bytes(b[0:4], "big")
            c1 = int.from_bytes(b[4:8], "big")
            c2 = int.from_bytes(b[8:12], "big")
            c3 = int.from_bytes(b[12:16], "big")
            d0, d1, d2, d3 = self._core.decrypt_block(c0, c1, c2, c3)
            out[off:off + 4] = (d0 ^ p0).to_bytes(4, "big")
            out[off + 4:off + 8] = (d1 ^ p1).to_bytes(4, "big")
            out[off + 8:off + 12] = (d2 ^ p2).to_bytes(4, "big")
            out[off + 12:off + 16] = (d3 ^ p3).to_bytes(4, "big")
            p0, p1, p2, p3 = c0, c1, c2, c3
        return bytes(out)


class _AES:
    @staticmethod
    def new(key, mode, iv=None, **kwargs):
        if mode == MODE_CBC:
            return _CBC(key, iv)
        if mode == MODE_ECB:
            return _CBC(key, b"\x00" * 16)
        raise ValueError("Only CBC/ECB supported in this lightweight build")


new = _AES.new
