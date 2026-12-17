"""
Mengambil prakiraan cuaca BMKG dan menyimpannya sebagai bmkg.json di folder web.
Dipakai index.html sebagai cadangan kalau browser memblokir akses langsung ke BMKG (CORS).

Cara pakai (jalankan dari folder yang sama dengan index.html):
    python ambil_bmkg.py            -> ambil sekali
    python ambil_bmkg.py --ulang    -> ambil tiap 1 jam (biarkan jalan saat presentasi)
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ADM4 = "64.09.04.2004"   # Desa Bumi Harapan, Kec. Sepaku (sama dengan di index.html)
URL = "https://www.bmkg.go.id/publik/cuaca/" + ADM4
KELUAR = Path(__file__).with_name("bmkg.json")
JEDA = 60 * 60   # BMKG update 2x sehari, 1 jam sekali sudah cukup


def ambil():
    req = urllib.request.Request(URL, headers={"User-Agent": "KIPP-IKN-DigitalTwin/1.0 (tugas kuliah)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    if not data.get("data"):
        raise ValueError("respons BMKG tidak berisi data")
    sementara = KELUAR.with_suffix(".tmp")
    sementara.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    sementara.replace(KELUAR)   # tulis aman: file lama diganti utuh
    lok = data.get("lokasi", {})
    print(time.strftime("%Y-%m-%d %H:%M"), "OK ->", KELUAR.name, "|", lok.get("desa"), lok.get("kecamatan"))


if __name__ == "__main__":
    while True:
        try:
            ambil()
        except Exception as e:
            print(time.strftime("%Y-%m-%d %H:%M"), "Gagal:", e)
        if "--ulang" not in sys.argv:
            break
        time.sleep(JEDA)
