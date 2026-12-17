"""Tegra block-linear (de)swizzle for MHGU .tex, same maths as GU-Texture/tools/gutex.py (verified on ~55k textures).
Block height is derived from the mip height; mips are padded to whole GOBs."""
import numpy as np


def block_height(h_elems):
    bh = 16
    while bh > 1 and h_elems <= (bh // 2) * 8:
        bh //= 2
    return bh


def _offsets(width_b, height, bh):
    gobs_x = (width_b + 63) // 64
    x = np.arange(width_b, dtype=np.int64)[None, :]
    y = np.arange(height, dtype=np.int64)[:, None]
    in_gob = ((x % 64) // 32) * 256 + ((y % 8) // 2) * 64 + ((x % 32) // 16) * 32 + (y % 2) * 16 + (x % 16)
    gob_y = y // 8
    return ((gob_y // bh * gobs_x + x // 64) * bh + gob_y % bh) * 512 + in_gob


def padded_size(w_elems, h_elems, bpp):
    bh = block_height(h_elems)
    gobs_x = (w_elems * bpp + 63) // 64
    gobs_y = -(-h_elems // (8 * bh)) * bh
    return gobs_x * gobs_y * 512


def deswizzle(buf, w_elems, h_elems, bpp):
    """Swizzled bytes -> linear bytes (h_elems * w_elems * bpp)."""
    off = _offsets(w_elems * bpp, h_elems, block_height(h_elems))[:, ::bpp]
    arr = np.frombuffer(buf, dtype=np.uint8)
    need = int(off.max()) + bpp
    if arr.size < need:
        arr = np.concatenate([arr, np.zeros(need - arr.size, np.uint8)])
    return arr[off[:, :, None] + np.arange(bpp)[None, None, :]].tobytes()


def swizzle(lin, w_elems, h_elems, bpp):
    """Linear bytes -> swizzled bytes padded to whole GOBs."""
    off = _offsets(w_elems * bpp, h_elems, block_height(h_elems))[:, ::bpp]
    out = np.zeros(padded_size(w_elems, h_elems, bpp), np.uint8)
    out[off[:, :, None] + np.arange(bpp)[None, None, :]] = np.frombuffer(lin, np.uint8).reshape(h_elems, w_elems, bpp)
    return out.tobytes()
