_TERSAMAR = (
    "1b36dea8bd6a7a6cf6fd9a9e6e0808e1f38aa7787717a5faea9e48792affd7ed"
    "93766913ebd4b3"
)

def ambil_kunci_firebase():
    data = bytes.fromhex(_TERSAMAR)
    hasil = bytes(b ^ ((i * 37 + 0x5A) & 0xFF) for i, b in enumerate(data))
    return hasil.decode("ascii")
