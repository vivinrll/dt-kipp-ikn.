# Digital Twin KIPP IKN (versi saya)

## Isi folder
- index.html — halaman utama (Cesium)
- data/ — footprint bangunan (GeoJSON), atribut bangunan, hillshade, bounds
- model/ — tiga model LOD3 (.glb)
- ortho/ — tile orthophoto (WAJIB diisi, lihat langkah 1)
- foto/ — foto bangunan (opsional; nama file sesuai "foto" di data/attributes.json)

## Cara menjalankan
1. Ekstrak `Orthophoto-...zip`, lalu ekstrak `ortho.zip` di dalamnya. Pastikan folder `ortho/` (berisi `14/`, `15/`, dst.) berada di samping index.html.
2. Buka Command Prompt di folder ini, lalu jalankan:
   ```
   cd /d "path\ke\folder\dt-kipp"
   python -m http.server 8000
   ```
3. Buka http://localhost:8000 di browser.

Harus lewat server lokal. Membuka index.html langsung dari Explorer tidak akan memuat data.

## Catatan
- Orthophoto dibaca dari folder ortho/. Tanpa folder ini, layer orthophoto kosong dan basemap satelit tetap tampil.
- Model 3D ditempatkan di pusat footprint bangunan dengan nama yang sama (id 67, 52, 207). Skalanya diasumsikan meter dan orientasinya belum disesuaikan. Jika posisi atau arahnya kurang pas, ubah di bagian MODELS dan `position` pada index.html.
- Basemap satelit memakai Esri World Imagery dan cuaca memakai Open-Meteo. Keduanya butuh internet.
- Terrain 3D belum disertakan. Yang tersedia baru hillshade DTM (overlay).
