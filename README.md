# Rekomendasi Penugasan Unit Penanganan Gangguan Jalan Tol dengan BFS, DFS, dan Brute Force

Prototipe Python yang merekomendasikan unit penanganan (patroli, derek, rescue) untuk beberapa laporan kejadian jalan tol sekaligus, dengan memperhitungkan **arah jalur dan titik putar balik** serta **prioritas kejadian**.

**Tim:** Fachrery Muhammad, Raditya Radius Silvano
**Dosen pengampu:** Riny Nurhajati, S.T., M.T.I. (INF203 Desain dan Analisis Algoritma)

> Semua data adalah **data sintetis** (simulasi). Proyek ini prototipe akademik, bukan sistem operasional, dan tidak berafiliasi dengan operator jalan tol mana pun.

## Masalah

Beberapa laporan (kecelakaan, mogok, gangguan) masuk hampir bersamaan, sedangkan unit terbatas. Dua hal membuatnya tidak sederhana:

1. **Jalan tol berupa dua jalur searah.** Unit di jalur B tidak boleh melawan arus, jadi sering harus memutar lewat titik putar balik. Jarak tempuh bisa jauh lebih panjang dari selisih KM.
2. **Satu unit hanya untuk satu laporan.** Memilih unit terdekat untuk laporan pertama bisa membuat kecelakaan berikutnya (prioritas lebih tinggi) terlambat.

Tujuan: total biaya sekecil mungkin, dengan biaya = response time (detik) x bobot prioritas (kecelakaan 3, gangguan 2, mogok 1). Laporan tanpa unit ditandai ANTRE (penalti 3600 detik x bobot).

![Model ruas](docs/gambar/g_graf.png)

## Algoritma

| Algoritma | Peran | Kompleksitas |
|---|---|---|
| **BFS** | Jarak terpendek dari tiap unit ke semua titik ruas pada graf berarah (simpul tiap 100 m, jalur A searah KM naik, B searah KM turun, sisi putar balik di KM 0, 8, 16, 24, 32, 40) | O(m (V + E)), V = 802, E = 812 |
| **DFS + pemangkasan** | Algoritma utama: menelusuri pohon keputusan (unit cocok yang masih bebas atau ANTRE untuk tiap laporan), unit terdekat dicoba dulu, cabang dipangkas bila biaya sementara >= solusi terbaik | terburuk O(m (m+1)^n), memori O(n + m) |
| **Brute force** | Pembanding: membangkitkan semua kombinasi, memilih yang termurah | O(n (m+1)^n) |

DFS tetap optimal karena pemangkasan hanya membuang cabang yang pasti tidak lebih murah (semua biaya tambahan tidak negatif).

## Hasil eksperimen (seed 2026)

| Pengukuran | Hasil |
|---|---|
| Skenario A (4 laporan) | biaya 3445; solusi "unit terdekat" 3830 |
| DFS vs brute force, 500 skenario acak | biaya sama pada 500/500 |
| Solusi "unit terdekat" sudah optimal | 219/500 (43,8%); bila tidak, rata-rata 1,539 kali optimum |
| 8 laporan, 6 unit | DFS 6.817 simpul (1,9 ms); brute force 1.306.301 kombinasi (403 ms) |
| 15 unit, 6 laporan | DFS 2,1 ms; brute force 2,6 detik |
| BFS vs Dijkstra referensi, 300 pasangan titik | jarak sama 300/300 |
| Pengujian | 35/35 test case lulus (versi awal 13/35) |

Waktu bergantung komputer; jumlah simpul, kombinasi, dan hasil skenario dapat diulang persis.

![Waktu DFS vs brute force](docs/gambar/g_waktu.png)

## Kebutuhan dan cara menjalankan

Python 3.13 (3.10 ke atas seharusnya juga jalan), tanpa paket tambahan.

```bash
git clone https://github.com/<username>/penugasan-unit-tol-daa.git
cd penugasan-unit-tol-daa

python tol_dfs.py                                    # ketik laporan, akhiri baris kosong
python tol_dfs.py --rute < dataset/skenario_A.txt    # skenario utama + rute BFS
python tol_dfs.py --trace < dataset/skenario_A.txt   # langkah DFS
python tol_bruteforce.py < dataset/skenario_A.txt    # pembanding brute force
python tol_dfs.py < dataset/skenario_batas.txt       # skenario batas/kegagalan

python uji.py               # 35 test case program final
python uji.py versi_awal    # versi awal (bukti bug)
python benchmark.py         # benchmark
```

Format input: `kategori KM jalur`, contoh `kecelakaan 16+000 A`. Kategori `kecelakaan`, `mogok`, `gangguan`; KM 0 sampai 40 (`16+000`, `KM 16+500`, `22,5`, `22.5`, `16`); jalur `A` atau `B`. Lokasi dibulatkan ke 100 m.

### Contoh output

```
L2 mogok      KM 18+000 jalur B -> G02 derek dari KM 20+000 jalur A, response 08:25
     rute: A KM 20+000 > A KM 24+000 > putar balik > B KM 24+000 > B KM 18+000
L4 kecelakaan KM 30+000 jalur B -> 212 patroli dari KM 26+000 jalur B, response 10:10
     rute: B KM 26+000 > B KM 24+000 > putar balik > A KM 24+000 > A KM 32+000 > putar balik > B KM 32+000 > B KM 30+000
Total biaya      : 3445
```

## Data pengujian

- `dataset/katalog_unit.csv`: 6 unit sintetis
- `dataset/skenario_A.txt`, `skenario_B.txt`: skenario utama
- `dataset/skenario_batas.txt`: input salah dan laporan melebihi unit
- `uji.py`: 35 test case black-box (normal, batas, input tidak valid, format, edge case, known-answer, regression, verifikasi acak terhadap brute force dan Dijkstra)
- `bukti/`: keluaran program, hasil uji versi awal dan final, benchmark

## Struktur folder

```
tol_dfs.py, tol_bruteforce.py   program
uji.py, benchmark.py            pengujian dan benchmark
dataset/                        data sintetis
versi_awal/                     draft sebelum perbaikan bug
bukti/                          hasil eksperimen
docs/                           laporan dan gambar
```

## Keterbatasan

Data sintetis; kecepatan tetap (72 km/jam) tanpa kemacetan; putar balik hanya di enam titik; laporan diproses sekaligus (batch); satu unit satu laporan; posisi unit tidak berubah setelah bertugas. DFS tetap eksponensial pada kasus terburuk, jadi untuk puluhan unit perlu algoritma polinomial (misalnya metode Hungarian).

## Referensi

1. Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022). *Introduction to Algorithms* (4th ed.). MIT Press.
2. Levitin, A. (2012). *Introduction to the Design and Analysis of Algorithms* (3rd ed.). Pearson.
3. Kleinberg, J., & Tardos, É. (2006). *Algorithm Design*. Pearson.
4. Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269-271.
5. Kuhn, H. W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly*, 2(1-2), 83-97.
6. Dokumentasi Python 3.13: https://docs.python.org/3.13/

Seluruh kode ditulis oleh tim; hanya memakai library standar Python.

## Lisensi

MIT. Lihat `LICENSE`.
