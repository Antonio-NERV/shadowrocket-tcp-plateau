"""Optional raster export with librsvg. Keep only pixel data and density."""
from pathlib import Path
import struct
import subprocess
import zlib

DPI = 450
WIDTH_IN = 7
FIGURES = Path(__file__).resolve().parent / "figures"


def raster(svg):
    png = subprocess.check_output(["rsvg-convert", "--width", str(DPI * WIDTH_IN), str(svg)])
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected PNG")
    start = 8
    out = bytearray(png[:start])
    while start < len(png):
        size, kind = struct.unpack_from(">I4s", png, start)
        end = start + 12 + size
        if kind in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"):
            out.extend(png[start:end])
        if kind == b"IHDR":
            density = round(DPI / 0.0254)
            chunk = b"pHYs" + struct.pack(">IIB", density, density, 1)
            out.extend(struct.pack(">I", 9) + chunk + struct.pack(">I", zlib.crc32(chunk)))
        start = end
    svg.with_suffix(".png").write_bytes(out)


if __name__ == "__main__":
    for stem in ("plateau", "paths", "plateau.zh-CN", "paths.zh-CN"):
        raster(FIGURES / (stem + ".svg"))
