"""PKCS#7 padding (PyCryptodome-compatible surface)."""


def pad(data, block_size):
    if block_size < 1 or block_size > 255:
        raise ValueError("block_size must be in range(1, 256)")
    data = bytes(data)
    n = block_size - (len(data) % block_size)
    return data + bytes([n]) * n


def unpad(padded_data, block_size):
    if block_size < 1 or block_size > 255:
        raise ValueError("block_size must be in range(1, 256)")
    padded_data = bytes(padded_data)
    if len(padded_data) == 0 or len(padded_data) % block_size:
        raise ValueError("Input data is not padded")
    n = padded_data[-1]
    if n == 0 or n > block_size:
        raise ValueError("Padding is incorrect.")
    if padded_data[-n:] != bytes([n]) * n:
        raise ValueError("Padding is incorrect.")
    return padded_data[:-n]
