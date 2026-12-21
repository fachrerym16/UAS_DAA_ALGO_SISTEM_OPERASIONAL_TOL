# tol_bruteforce.py - Pembanding: BFS + Brute Force (mencoba semua kombinasi penugasan)
# Jalankan: python tol_bruteforce.py   (opsi: --rute)
import re
import sys
from collections import deque

KATALOG_UNIT = [  # (kode, jenis, posisi meter, jalur) - data sintetis
    ("211", "patroli", 12_000, "A"),
    ("212", "patroli", 26_000, "B"),
    ("G01", "derek", 8_000, "B"),
    ("G02", "derek", 20_000, "A"),
    ("G03", "derek", 33_000, "A"),
    ("R01", "rescue", 16_000, "B"),
]
KOMPATIBEL = {  # jenis unit yang boleh menangani tiap kategori kejadian
    "kecelakaan": {"patroli", "rescue"},
    "mogok": {"derek", "patroli"},
    "gangguan": {"patroli", "derek", "rescue"},
}
BOBOT = {"kecelakaan": 3, "gangguan": 2, "mogok": 1}  # bobot prioritas
MAKS_KM = 40            # ruas simulasi KM 0+000 sampai 40+000
LANGKAH_M = 100         # satu simpul graf tiap 100 meter
DETIK_PER_LANGKAH = 5   # 100 m dalam 5 detik (72 km/jam)
PUTAR_BALIK_KM = [0, 8, 16, 24, 32, 40]  # titik putar balik (U-turn)
PENALTI_ANTRE = 3600    # detik per bobot bila laporan tidak mendapat unit
MAKS_INSIDEN = 12


def fmt_km(m):
    return f"{m // 1000}+{m % 1000:03d}"


def fmt_waktu(d):
    return f"{d // 60:02d}:{d % 60:02d}"


# ---------- graf ruas tol berarah ----------
# simpul (jalur, i): i = indeks titik tiap 100 m. Jalur A searah KM naik, jalur B searah KM turun.
N_TITIK = MAKS_KM * 1000 // LANGKAH_M + 1


def bangun_graf():
    adj = {}
    for i in range(N_TITIK):
        adj[("A", i)] = [("A", i + 1)] if i + 1 < N_TITIK else []
        adj[("B", i)] = [("B", i - 1)] if i > 0 else []
    for km in PUTAR_BALIK_KM:
        i = km * 1000 // LANGKAH_M
        adj[("A", i)].append(("B", i))
        adj[("B", i)].append(("A", i))
    return adj


GRAF = bangun_graf()


def bfs(sumber):
    """Jarak (jumlah langkah 100 m) dan induk dari simpul sumber ke semua simpul."""
    jarak, induk = {sumber: 0}, {sumber: None}
    antrian = deque([sumber])
    while antrian:
        v = antrian.popleft()
        for w in GRAF[v]:
            if w not in jarak:
                jarak[w] = jarak[v] + 1
                induk[w] = v
                antrian.append(w)
    return jarak, induk


def simpul(meter, jalur):
    return (jalur, round(meter / LANGKAH_M))


def rute_teks(induk, tujuan):
    """Ringkas jalur BFS menjadi titik-titik belok: A KM 16+000 > putar balik > B KM 20+000."""
    path = []
    v = tujuan
    while v is not None:
        path.append(v)
        v = induk[v]
    path.reverse()
    bagian = [f"{path[0][0]} KM {fmt_km(path[0][1] * LANGKAH_M)}"]
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            if bagian[-1] != f"{a[0]} KM {fmt_km(a[1] * LANGKAH_M)}":
                bagian.append(f"{a[0]} KM {fmt_km(a[1] * LANGKAH_M)}")
            bagian.append("putar balik")
            bagian.append(f"{b[0]} KM {fmt_km(b[1] * LANGKAH_M)}")
    akhir = f"{path[-1][0]} KM {fmt_km(path[-1][1] * LANGKAH_M)}"
    if bagian[-1] != akhir:
        bagian.append(akhir)
    return " > ".join(bagian)


def hitung_waktu(insiden):
    """BFS sekali per unit; waktu[i][j] = detik unit j ke laporan i (None bila tidak cocok)."""
    hasil_bfs = [bfs(simpul(u[2], u[3])) for u in KATALOG_UNIT]
    waktu = []
    for ins in insiden:
        baris = []
        for j, u in enumerate(KATALOG_UNIT):
            if u[1] in KOMPATIBEL[ins[1]]:
                baris.append(hasil_bfs[j][0][simpul(ins[2], ins[3])] * DETIK_PER_LANGKAH)
            else:
                baris.append(None)
        waktu.append(baris)
    return waktu, hasil_bfs


# ---------- masukan ----------
def tampil_katalog():
    print("=== KATALOG UNIT PENANGANAN (data sintetis) ===")
    print(f"{'Kode':<6}{'Jenis':<10}{'Posisi':>10}{'Jalur':>7}")
    for kode, jenis, pos, jalur in KATALOG_UNIT:
        print(f"{kode:<6}{jenis:<10}{'KM ' + fmt_km(pos):>10}{jalur:>7}")
    print("Titik putar balik: KM " + ", ".join(str(k) for k in PUTAR_BALIK_KM))
    print()


def parse_laporan(teks):
    """Format: <kategori> <KM> <jalur>, mis. 'kecelakaan 16+000 A', 'mogok km 22,5 b'."""
    t = re.sub(r"\bkm\s*", "", teks.strip().lower())
    bagian = t.split()
    if len(bagian) != 3:
        raise ValueError("harus tiga bagian")
    kat, km, jalur = bagian
    if kat not in KOMPATIBEL:
        raise ValueError("kategori tidak dikenal")
    m = re.fullmatch(r"(\d+)\+(\d{3})", km)
    if m:
        meter = int(m.group(1)) * 1000 + int(m.group(2))
    elif re.fullmatch(r"\d+([.,]\d+)?", km):
        meter = round(float(km.replace(",", ".")) * 1000)
    else:
        raise ValueError("format KM tidak dikenal")
    if not 0 <= meter <= MAKS_KM * 1000:
        raise ValueError("KM di luar ruas")
    if jalur not in ("a", "b"):
        raise ValueError("jalur harus A atau B")
    return kat, round(meter / LANGKAH_M) * LANGKAH_M, jalur.upper()


def baca_insiden(maks=MAKS_INSIDEN):
    hasil = []
    print("Masukkan laporan kejadian, satu per baris: kategori KM jalur")
    print("  kategori: kecelakaan / mogok / gangguan; contoh: kecelakaan 16+000 A")
    print("  baris kosong = selesai\n")
    while len(hasil) < maks:
        try:
            t = input(f"Laporan {len(hasil) + 1}: ")
        except EOFError:
            t = ""
        if t.strip() == "":
            if hasil:
                break
            print("  Belum ada laporan. Masukkan minimal satu laporan.")
            continue
        try:
            kat, meter, jalur = parse_laporan(t)
        except ValueError:
            print("  Input tidak valid. Contoh: kecelakaan 16+000 A, mogok 22,5 B (KM 0 sampai 40).")
            continue
        hasil.append((f"L{len(hasil) + 1}", kat, meter, jalur))
        if len(hasil) == maks:
            print(f"  Batas {maks} laporan tercapai.")
    return hasil


def tampil_hasil(insiden, asg, waktu, hasil_bfs, rute=False):
    total_biaya = total_rt = terlama = 0
    antre = 0
    print("Penugasan yang disarankan:")
    for i, j in enumerate(asg):
        ins = insiden[i]
        kepala = f"  {ins[0]} {ins[1]:<10} KM {fmt_km(ins[2]):<7} jalur {ins[3]} -> "
        if j is None:
            antre += 1
            total_biaya += PENALTI_ANTRE * BOBOT[ins[1]]
            print(kepala + "ANTRE (belum ada unit bebas yang cocok)")
            continue
        u, w = KATALOG_UNIT[j], waktu[i][j]
        total_biaya += BOBOT[ins[1]] * w
        total_rt += w
        terlama = max(terlama, w)
        print(kepala + f"{u[0]} {u[1]:<8} dari KM {fmt_km(u[2])} jalur {u[3]}, response {fmt_waktu(w)}")
        if rute:
            print("       rute: " + rute_teks(hasil_bfs[j][1], simpul(ins[2], ins[3])))
    print(f"  Dilayani         : {len(asg) - antre} dari {len(asg)} laporan")
    print(f"  Total response   : {fmt_waktu(total_rt)}")
    print(f"  Response terlama : {fmt_waktu(terlama)}")
    print(f"  Total biaya      : {total_biaya}")
    print("  (Biaya = response time dalam detik x bobot; laporan antre dihitung 3600 detik x bobot.)")
    return total_biaya


MAKS_BRUTE = 8  # brute force dibatasi agar waktu tunggu wajar


def cari_brute(insiden, waktu):
    """Brute force: bangkitkan SEMUA kombinasi (unit cocok atau ANTRE per laporan),
    buang yang memakai unit dua kali, hitung biaya, ambil yang terkecil."""
    import itertools
    n = len(insiden)
    opsi = [[j for j in range(len(KATALOG_UNIT)) if waktu[i][j] is not None] + [None] for i in range(n)]
    terbaik, asg_terbaik, dicek = float("inf"), None, 0
    for asg in itertools.product(*opsi):
        dicek += 1
        unit = [j for j in asg if j is not None]
        if len(unit) != len(set(unit)):
            continue
        biaya = sum(PENALTI_ANTRE * BOBOT[insiden[i][1]] if j is None else BOBOT[insiden[i][1]] * waktu[i][j]
                    for i, j in enumerate(asg))
        if biaya < terbaik:
            terbaik, asg_terbaik = biaya, list(asg)
    return terbaik, asg_terbaik, dicek


def main():
    tampil_katalog()
    insiden = baca_insiden(MAKS_BRUTE)
    waktu, hasil_bfs = hitung_waktu(insiden)
    biaya, asg, dicek = cari_brute(insiden, waktu)
    print(f"\n=== REKOMENDASI (BFS + Brute Force) untuk {len(insiden)} laporan ===")
    tampil_hasil(insiden, asg, waktu, hasil_bfs, "--rute" in sys.argv)
    print(f"  Kombinasi dicek  : {dicek}")


if __name__ == "__main__":
    main()
