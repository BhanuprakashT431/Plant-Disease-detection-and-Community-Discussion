import struct, zlib, math

def create_valid_png(size):
    w = h = size
    rows = []
    for y in range(h):
        row_pixels = []
        for x in range(w):
            t = (x + y) / (w + h)
            cx, cy = w / 2, h / 2
            r_half = w * 0.46
            dist = math.sqrt((x - cx)**2 + (y - cy)**2)

            if dist > r_half:
                row_pixels += [0, 0, 0, 0]
                continue

            R = max(0, min(255, int(4 + 55 * t)))
            G = max(0, min(255, int(60 + 120 * t)))
            B = max(0, min(255, int(40 + 60 * t)))

            lx = (x - cx) / (w * 0.28)
            ly = (y - cy) / (h * 0.28)
            angle = math.pi / 4
            rlx = lx * math.cos(angle) - ly * math.sin(angle)
            rly = lx * math.sin(angle) + ly * math.cos(angle)
            in_leaf = (rlx**2 / 1.0 + rly**2 / 0.22) < 1.0
            in_stem = abs(lx + 0.05) < 0.08 and 0.1 < ly < 0.95

            if in_leaf or in_stem:
                row_pixels += [16, 220, 130, 255]
            else:
                row_pixels += [R, G, B, 255]

        rows.append(bytes([0] + row_pixels))

    raw_data = b"".join(rows)
    compressed = zlib.compress(raw_data, 6)

    def make_chunk(tag, data):
        payload = tag + data
        crc = struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)
        return struct.pack(">I", len(data)) + payload + crc

    # Correct PNG signature using bytes literal
    signature = bytes([137, 80, 78, 71, 13, 10, 26, 10])
    ihdr = make_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    idat = make_chunk(b"IDAT", compressed)
    iend = make_chunk(b"IEND", b"")
    return signature + ihdr + idat + iend

import os
os.makedirs("static/icons", exist_ok=True)

for sz in [192, 512]:
    data = create_valid_png(sz)
    path = f"static/icons/icon-{sz}.png"
    with open(path, "wb") as f:
        f.write(data)
    # Verify
    with open(path, "rb") as f:
        hdr = list(f.read(8))
    valid = hdr == [137, 80, 78, 71, 13, 10, 26, 10]
    print(f"icon-{sz}.png: {len(data)} bytes | valid PNG header: {valid}")
