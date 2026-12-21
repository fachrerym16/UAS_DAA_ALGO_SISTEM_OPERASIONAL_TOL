# benchmark.py - Mengukur kebenaran dan efisiensi DFS dibanding brute force (seed 2026)
# Jalankan: python benchmark.py [--json hasil.json]
import json, random, sys, time
import tol_dfs as D
import tol_bruteforce as BF

rng = random.Random(2026)
JENIS = ["patroli", "derek", "rescue"]


def acak_laporan(n):
    out = []
    for i in range(n):
        m = rng.randint(0, 400) * 100
        out.append((f"L{i+1}", rng.choice(list(D.KOMPATIBEL)), m, rng.choice("AB")))
    return out


def acak_katalog(m):
    return [(f"U{j}", JENIS[j % 3], rng.randint(0, 400) * 100, rng.choice("AB")) for j in range(m)]


def pakai_katalog(kat):
    D.KATALOG_UNIT[:] = kat
    BF.KATALOG_UNIT[:] = kat


def ukur(f, *a, ulang=1):
    t = time.perf_counter()
    for _ in range(ulang):
        r = f(*a)
    return r, (time.perf_counter() - t) / ulang * 1000


hasil = {}
# 1. kebenaran: 500 skenario, katalog standar
standar = list(D.KATALOG_UNIT)
sama = pertama_opt = 0
rasio = []
for _ in range(500):
    ins = acak_laporan(rng.randint(3, 7))
    w, _ = D.hitung_waktu(ins)
    b_dfs, _, st = D.cari_dfs(ins, w)
    b_bf, _, _ = BF.cari_brute(ins, w)
    sama += b_dfs == b_bf
    if st["pertama"] == b_dfs:
        pertama_opt += 1
    else:
        rasio.append(st["pertama"] / b_dfs)
hasil["kebenaran"] = dict(skenario=500, dfs_sama=sama, pertama_optimal=pertama_opt,
                          rata_rasio=sum(rasio) / len(rasio), rasio_maks=max(rasio))

# 2. BFS
_, t_bfs = ukur(D.bfs, ("A", 0), ulang=50)
hasil["bfs"] = dict(simpul=len(D.GRAF), sisi=sum(len(v) for v in D.GRAF.values()), ms=t_bfs)

# 3. terhadap jumlah laporan n (katalog standar 6 unit)
baris = []
for n in [2, 4, 6, 8, 10, 12]:
    tot = {"dfs_simpul": 0, "dfs_ms": 0, "bf_kombinasi": 0, "bf_ms": 0}
    ulang = 5
    for _ in range(ulang):
        ins = acak_laporan(n)
        w, _ = D.hitung_waktu(ins)
        (b1, _, st), t1 = ukur(D.cari_dfs, ins, w)
        tot["dfs_simpul"] += st["simpul"]; tot["dfs_ms"] += t1
        if n <= 8:
            (b2, _, k), t2 = ukur(BF.cari_brute, ins, w)
            tot["bf_kombinasi"] += k; tot["bf_ms"] += t2
    baris.append(dict(n=n, **{k: v / ulang for k, v in tot.items()}, bf=n <= 8))
hasil["vs_n"] = baris

# 4. terhadap jumlah unit m (n = 6 laporan)
baris = []
for m in [3, 6, 9, 12, 15]:
    tot = {"dfs_simpul": 0, "dfs_ms": 0, "bf_kombinasi": 0, "bf_ms": 0}
    ulang = 5
    for _ in range(ulang):
        pakai_katalog(acak_katalog(m))
        ins = acak_laporan(6)
        w, _ = D.hitung_waktu(ins)
        (b1, _, st), t1 = ukur(D.cari_dfs, ins, w)
        (b2, _, k), t2 = ukur(BF.cari_brute, ins, w)
        assert b1 == b2
        tot["dfs_simpul"] += st["simpul"]; tot["dfs_ms"] += t1; tot["bf_kombinasi"] += k; tot["bf_ms"] += t2
    baris.append(dict(m=m, **{k: v / ulang for k, v in tot.items()}))
pakai_katalog(standar)
hasil["vs_m"] = baris

kb = hasil["kebenaran"]
print(f"Skenario acak (seed 2026): {kb['skenario']}, 3 sampai 7 laporan, katalog standar 6 unit")
print(f"DFS sama dengan brute force   : {kb['dfs_sama']} dari {kb['skenario']}")
print(f"Solusi pertama DFS (unit terdekat tiap langkah) sudah optimal: {kb['pertama_optimal']} dari {kb['skenario']}")
print(f"  bila tidak optimal, biayanya rata-rata {kb['rata_rasio']:.3f} kali optimal, tertinggi {kb['rasio_maks']:.3f}")
b = hasil["bfs"]
print(f"\nBFS: graf {b['simpul']} simpul, {b['sisi']} sisi, satu kali BFS {b['ms']:.2f} ms")
print("\nTerhadap jumlah laporan n (6 unit), rata-rata 5 skenario")
print(f"{'n':>3}{'Simpul DFS':>12}{'DFS ms':>10}{'Kombinasi BF':>15}{'BF ms':>11}")
for r in hasil["vs_n"]:
    bf = f"{r['bf_kombinasi']:>15.0f}{r['bf_ms']:>11.2f}" if r["bf"] else f"{'-':>15}{'-':>11}"
    print(f"{r['n']:>3}{r['dfs_simpul']:>12.0f}{r['dfs_ms']:>10.2f}{bf}")
print("\nTerhadap jumlah unit m (6 laporan), rata-rata 5 skenario")
print(f"{'m':>3}{'Simpul DFS':>12}{'DFS ms':>10}{'Kombinasi BF':>15}{'BF ms':>11}")
for r in hasil["vs_m"]:
    print(f"{r['m']:>3}{r['dfs_simpul']:>12.0f}{r['dfs_ms']:>10.2f}{r['bf_kombinasi']:>15.0f}{r['bf_ms']:>11.2f}")
if "--json" in sys.argv:
    json.dump(hasil, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
