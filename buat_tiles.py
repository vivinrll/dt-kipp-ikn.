"""
Membuat tile web dari raster KIPP (UTM 50S, 0,5 m):
  - terrain/{z}/{x}/{y}.png   : terrain-RGB (dibaca index.html), dari DTM, zoom 12-17
  - dtm, dsm, ndsm, hillshade, slope/{z}/{x}/{y}.png : tile warna, zoom 14-17
  - terrain_info.json, raster_info.json
Dijalankan sekali di folder kerja. Input: file raster asli.
"""
import json
import math
import os
import sys

import numpy as np
import tifffile
from PIL import Image
from pyproj import Transformer

SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
X0, Y0, RES = 465669.0, 9894284.0, 0.5          # sudut kiri-atas (UTM 50S)
TILE = 256
MIN_Z_TERRAIN, MAX_Z_TERRAIN = 12, 17
MIN_Z_RASTER, MAX_Z_RASTER = 14, 17

FILES = {
    "dtm": ("DTM_KIPP__1_.tif", -9999),
    "dsm": ("DSM_KIPP__1_.tif", -9999),
    "ndsm": ("nDSM_KIPP__1_.tif", -9999),
    "slope": ("slope__1_.tif", -9999),
    "hillshade": ("hillshade__2_.tif", 0),
}
GRAD = {
    "dtm": ["#2b83ba", "#abdda4", "#ffffbf", "#fdae61", "#d7191c"],
    "dsm": ["#2b83ba", "#abdda4", "#ffffbf", "#fdae61", "#d7191c"],
    "ndsm": ["#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026"],
    "slope": ["#1a9641", "#a6d96a", "#ffffc0", "#fdae61", "#d7191c", "#820000"],
}


def hex2rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def warnai(vals, valid, grad, lo, hi):
    t = np.clip((vals - lo) / (hi - lo if hi > lo else 1), 0, 1)
    pos = np.linspace(0, 1, len(grad))
    rgb = np.zeros(vals.shape + (4,), np.uint8)
    cols = np.array([hex2rgb(c) for c in grad], np.float64)
    for k in range(3):
        rgb[..., k] = np.interp(t, pos, cols[:, k]).astype(np.uint8)
    rgb[..., 3] = np.where(valid, 255, 0).astype(np.uint8)
    return rgb


def tile_lonlat(z, x, y):
    n = 2 ** z
    w = x / n * 360 - 180
    e = (x + 1) / n * 360 - 180
    nn = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    s = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    return w, e, s, nn


def daftar_tile(z, west, east, south, north):
    n = 2 ** z
    xs = [math.floor((west + 180) / 360 * n), math.floor((east + 180) / 360 * n)]
    lat_r = lambda la: math.radians(la)
    ys = [math.floor((1 - math.log(math.tan(lat_r(la)) + 1 / math.cos(lat_r(la))) / math.pi) / 2 * n)
          for la in (north, south)]
    for x in range(xs[0], xs[1] + 1):
        for y in range(ys[0], ys[1] + 1):
            yield x, y


def main():
    tr = Transformer.from_crs(4326, 32750, always_xy=True)
    rasters = {}
    for k, (f, nod) in FILES.items():
        a = tifffile.imread(os.path.join(SRC, f))
        rasters[k] = (a, nod)
    h, w = rasters["dtm"][0].shape
    # batas geografis dari sudut raster
    corners = [tr.transform(X0 + dx, Y0 - dy, direction="INVERSE")
               for dx, dy in [(0, 0), (w * RES, 0), (0, h * RES), (w * RES, h * RES)]]
    west = min(c[0] for c in corners) - 0.001
    east = max(c[0] for c in corners) + 0.001
    south = min(c[1] for c in corners) - 0.001
    north = max(c[1] for c in corners) + 0.001

    # rentang warna: min/maks nilai valid
    info = {}
    for k in ["dtm", "dsm", "ndsm"]:
        a, nod = rasters[k]
        m = (a != nod) & np.isfinite(a)
        info[k] = [round(float(a[m].min()), 1), round(float(a[m].max()), 1)]
    info["slope"] = [0, 60]
    info["hillshade"] = [0, 255]

    def sampel(k, E, N):
        a, nod = rasters[k]
        col = np.floor((E - X0) / RES).astype(np.int64)
        row = np.floor((Y0 - N) / RES).astype(np.int64)
        ok = (col >= 0) & (col < w) & (row >= 0) & (row < h)
        col = np.clip(col, 0, w - 1)
        row = np.clip(row, 0, h - 1)
        v = a[row, col].astype(np.float64)
        valid = ok & (a[row, col] != nod) & np.isfinite(v)
        return v, valid

    def grid_tile(z, x, y):
        wl, el, sl, nl = tile_lonlat(z, x, y)
        u = (np.arange(TILE) + 0.5) / TILE
        lon = wl + u[None, :] * (el - wl)
        lat = nl - u[:, None] * (nl - sl)
        lon = np.broadcast_to(lon, (TILE, TILE))
        lat = np.broadcast_to(lat, (TILE, TILE))
        E, N = tr.transform(lon, lat)
        return E, N

    # 1) terrain-RGB dari DTM
    terr_dir = os.path.join(OUT, "terrain")
    jumlah = 0
    for z in range(MIN_Z_TERRAIN, MAX_Z_TERRAIN + 1):
        for x, y in daftar_tile(z, west, east, south, north):
            E, N = grid_tile(z, x, y)
            v, valid = sampel("dtm", E, N)
            if not valid.any():
                continue
            enc = np.round((np.where(valid, v, 0) + 10000) / 0.1).astype(np.int64)
            enc = np.clip(enc, 0, 0xFFFFFF)
            rgba = np.zeros((TILE, TILE, 4), np.uint8)
            rgba[..., 0] = (enc >> 16) & 255
            rgba[..., 1] = (enc >> 8) & 255
            rgba[..., 2] = enc & 255
            rgba[..., 3] = np.where(valid, 255, 0)
            p = os.path.join(terr_dir, str(z), str(x))
            os.makedirs(p, exist_ok=True)
            Image.fromarray(rgba, "RGBA").save(os.path.join(p, f"{y}.png"))
            jumlah += 1
    print("terrain tile:", jumlah)

    # 2) tile raster berwarna
    for k in ["dtm", "dsm", "ndsm", "slope", "hillshade"]:
        jumlah = 0
        for z in range(MIN_Z_RASTER, MAX_Z_RASTER + 1):
            for x, y in daftar_tile(z, west, east, south, north):
                E, N = grid_tile(z, x, y)
                v, valid = sampel(k, E, N)
                if not valid.any():
                    continue
                if k == "hillshade":
                    g = np.where(valid, v, 0).astype(np.uint8)
                    rgba = np.stack([g, g, g, np.where(valid, 255, 0).astype(np.uint8)], -1)
                else:
                    lo, hi = info[k]
                    rgba = warnai(np.where(valid, v, lo), valid, GRAD[k], lo, hi)
                p = os.path.join(OUT, k, str(z), str(x))
                os.makedirs(p, exist_ok=True)
                Image.fromarray(rgba, "RGBA").save(os.path.join(p, f"{y}.png"))
                jumlah += 1
        print(k, "tile:", jumlah)

    json.dump({"fallback": 0, "minz": MIN_Z_TERRAIN, "maxz": MAX_Z_TERRAIN},
              open(os.path.join(OUT, "terrain_info.json"), "w"), indent=1)
    json.dump(info, open(os.path.join(OUT, "raster_info.json"), "w"), indent=1)
    print("selesai, info:", info)


if __name__ == "__main__":
    main()
