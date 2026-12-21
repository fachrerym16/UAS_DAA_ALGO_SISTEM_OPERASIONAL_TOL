# uji.py - Pengujian black-box tol_dfs.py dan tol_bruteforce.py
# Jalankan: python uji.py            (program final)
#           python uji.py versi_awal (program versi awal)
#           python uji.py [folder] --json hasil.json
import functools, heapq, itertools, json, os, random, re, shutil, subprocess, sys, tempfile

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
FOLDER = ARGS[0] if ARGS and not ARGS[0].endswith(".json") else "."
JSON_OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None

# ---------- referensi independen (ditulis terpisah dari program) ----------
KAT_DEFAULT = [("211", "patroli", 12000, "A"), ("212", "patroli", 26000, "B"), ("G01", "derek", 8000, "B"),
               ("G02", "derek", 20000, "A"), ("G03", "derek", 33000, "A"), ("R01", "rescue", 16000, "B")]
OK = {"kecelakaan": {"patroli", "rescue"}, "mogok": {"derek", "patroli"}, "gangguan": {"patroli", "derek", "rescue"}}
W = {"kecelakaan": 3, "gangguan": 2, "mogok": 1}
UTURN = {0, 80, 160, 240, 320, 400}  # indeks titik 100 m
ANTRE = 3600


@functools.lru_cache(maxsize=None)
def ref_jarak(asal, tujuan):
    """Dijkstra (heapq) pada graf berarah yang dibangun ulang di sini."""
    def tetangga(v):
        jl, i = v
        out = []
        if jl == "A" and i < 400: out.append(("A", i + 1))
        if jl == "B" and i > 0: out.append(("B", i - 1))
        if i in UTURN: out.append(("B" if jl == "A" else "A", i))
        return out
    dist, pq = {asal: 0}, [(0, asal)]
    while pq:
        d, v = heapq.heappop(pq)
        if v == tujuan: return d
        if d > dist[v]: continue
        for w in tetangga(v):
            if d + 1 < dist.get(w, 1e9):
                dist[w] = d + 1
                heapq.heappush(pq, (d + 1, w))


def ref_waktu(u, ins):
    return ref_jarak((u[3], u[2] // 100), (ins[2], ins[1] // 100)) * 5


def ref_opt(scen, kat):
    best = [float("inf")]
    def rec(i, pakai, tot):
        if tot >= best[0]: return
        if i == len(scen):
            best[0] = tot; return
        k = scen[i][0]
        rec(i + 1, pakai, tot + ANTRE * W[k])
        for j, u in enumerate(kat):
            if j not in pakai and u[1] in OK[k]:
                rec(i + 1, pakai | {j}, tot + W[k] * ref_waktu(u, scen[i]))
    rec(0, frozenset(), 0)
    return best[0]


def S(txt):
    k, km, jl = txt.split()
    a, b = km.split("+")
    return k, int(a) * 1000 + int(b), jl


# ---------- menjalankan program seperti pengguna ----------
def jalankan(prog, lines, katalog=None):
    with tempfile.TemporaryDirectory() as tmp:
        src = open(os.path.join(FOLDER, prog), encoding="utf-8").read()
        if katalog is not None:
            blok = "KATALOG_UNIT = [\n" + "".join(f"    {u!r},\n" for u in katalog) + "]\n"
            src = re.sub(r"KATALOG_UNIT = \[.*?\n\]\n", lambda m: blok, src, count=1, flags=re.S)
        path = os.path.join(tmp, prog)
        open(path, "w", encoding="utf-8").write(src)
        p = subprocess.run([sys.executable, path], input="\n".join(lines) + "\n", capture_output=True,
                           text=True, timeout=120)
        return p.stdout, p.stderr, p.returncode


def urai(out):
    asg = re.findall(r"^\s+(L\d+) \S+\s+KM \S+\s+jalur \S -> (\S+)", out, flags=re.M)
    m = re.search(r"Total biaya\s+:\s+(\d+)", out)
    return asg, int(m.group(1)) if m else None


def cek(prog, c):
    out, err, rc = jalankan(prog, c["lines"], None if c["kat"] is KAT_DEFAULT else c["kat"])
    if rc != 0 or "Traceback" in err:
        return False, "program berhenti: " + (err.strip().splitlines()[-1] if err.strip() else f"kode {rc}")
    inv = out.count("Input tidak valid")
    if c["n_invalid"] is not None and inv != c["n_invalid"]:
        return False, f"pesan tidak valid {inv}x (harapan {c['n_invalid']}x)"
    asg, biaya = urai(out)
    harap = c["harap"] if c["harap"] is not None else ref_opt(c["scen"], c["kat"])
    if len(asg) != len(c["scen"]) or biaya != harap:
        return False, f"biaya {biaya}, harapan {harap}"
    unit = [u for _, u in asg if u != "ANTRE"]
    if len(unit) != len(set(unit)):
        return False, "unit dipakai dua kali"
    kode = {u[0]: u for u in c["kat"]}
    hitung = 0
    for k, (_, u) in enumerate(asg):
        sc = c["scen"][k]
        if u == "ANTRE":
            hitung += ANTRE * W[sc[0]]
        else:
            if kode[u][1] not in OK[sc[0]]:
                return False, "unit tidak cocok"
            hitung += W[sc[0]] * ref_waktu(kode[u], sc)
    if hitung != biaya:
        return False, f"biaya cetak {biaya} != hitung ulang {hitung}"
    if c["antre"] is not None and unit.__len__() != len(asg) - c["antre"]:
        return False, f"jumlah antre {len(asg) - len(unit)}, harapan {c['antre']}"
    return True, f"biaya {biaya}; unit " + ",".join(u for _, u in asg)


KASUS = []


def tambah(id_, kat, desk, lines, scen, n_invalid=0, katalog=None, antre=None, harap=None, prog=("tol_dfs.py", "tol_bruteforce.py")):
    KASUS.append(dict(id=id_, kategori=kat, desk=desk, lines=lines + [""], scen=[S(x) for x in scen],
                      n_invalid=n_invalid, kat=katalog or KAT_DEFAULT, antre=antre, harap=harap, prog=prog))


SA = ["kecelakaan 14+000 A", "mogok 18+000 B", "gangguan 24+000 A", "kecelakaan 30+000 B"]
SB = ["mogok 14+000 A", "kecelakaan 22+000 A", "gangguan 30+000 B"]
V1 = ["kecelakaan 16+000 A"]
tambah("N01", "Normal", "skenario A (4 laporan)", SA, SA)
tambah("N02", "Normal", "skenario B (3 laporan)", SB, SB)
tambah("N03", "Normal", "1 laporan tepat di posisi unit (R01)", ["kecelakaan 16+000 B"], ["kecelakaan 16+000 B"])
tambah("N04", "Normal", "1 laporan mogok jalur B", ["mogok 6+000 B"], ["mogok 6+000 B"])
tambah("N05", "Normal", "2 laporan di lokasi sama", ["gangguan 20+000 A"] * 2, ["gangguan 20+000 A"] * 2)
S6 = ["kecelakaan 5+000 A", "kecelakaan 15+000 B", "mogok 20+000 A", "mogok 28+000 B", "gangguan 31+000 A", "mogok 36+000 B"]
tambah("N06", "Normal", "6 laporan, semua unit terpakai", S6, S6)
tambah("B01", "Batas", "KM 0+000 (batas bawah)", ["kecelakaan 0+000 A"], ["kecelakaan 0+000 A"])
tambah("B02", "Batas", "KM 40+000 (batas atas)", ["mogok 40+000 B"], ["mogok 40+000 B"])
tambah("B03", "Batas", "KM 40+001 ditolak, lalu valid", ["kecelakaan 40+001 A"] + V1, V1, n_invalid=1)
SK = [f"kecelakaan {k}+000 {'A' if i % 2 == 0 else 'B'}" for i, k in enumerate(range(10, 34, 4))]
tambah("B04", "Batas", "6 kecelakaan, hanya 3 unit cocok", SK, SK, antre=3)
S8 = [f"{k} {4 + 4 * i}+000 {j}" for i, (k, j) in enumerate(itertools.islice(itertools.cycle(
    [("kecelakaan", "A"), ("mogok", "B"), ("gangguan", "A")]), 8))]
tambah("B05", "Batas", "8 laporan (batas brute force)", S8, S8)
S12 = [f"{k} {2 + 3 * i}+000 {j}" for i, (k, j) in enumerate(itertools.islice(itertools.cycle(
    [("kecelakaan", "B"), ("mogok", "A"), ("gangguan", "B")]), 12))]
tambah("B06", "Batas", "12 laporan (batas DFS)", S12, S12, prog=("tol_dfs.py",))
for id_, desk, bad in [("I01", "kategori 'tabrakan'", "tabrakan 16+000 A"), ("I02", "hanya dua bagian", "kecelakaan 16+000"),
                       ("I03", "KM negatif -5", "kecelakaan -5 A"), ("I05", "KM 'inf'", "kecelakaan inf A"),
                       ("I06", "KM '16+5' (meter 1 digit)", "kecelakaan 16+5 A"), ("I07", "jalur 'C'", "kecelakaan 16+000 C")]:
    tambah(id_, "Tidak valid", desk + ", lalu valid", [bad] + V1, V1, n_invalid=1)
tambah("I04", "Tidak valid", "baris kosong di awal, lalu valid", [""] + V1, V1, n_invalid=None)
for id_, desk, txt, sc in [("F01", "'kecelakaan 16+000 A'", "kecelakaan 16+000 A", "kecelakaan 16+000 A"),
                           ("F02", "'KECELAKAAN KM 16+500 b'", "KECELAKAAN KM 16+500 b", "kecelakaan 16+500 B"),
                           ("F03", "'mogok 22,5 A' (koma)", "mogok 22,5 A", "mogok 22+500 A"),
                           ("F04", "'mogok 22.5 A' (titik)", "mogok 22.5 A", "mogok 22+500 A"),
                           ("F05", "'gangguan 16 a' (KM bulat)", "gangguan 16 a", "gangguan 16+000 A"),
                           ("F06", "'mogok km22+500 A' (tanpa spasi)", "mogok km22+500 A", "mogok 22+500 A")]:
    tambah(id_, "Format", desk, [txt], [sc])
tambah("E01", "Edge case", "katalog hanya derek, ada kecelakaan", V1, V1,
       katalog=[("G01", "derek", 8000, "B"), ("G02", "derek", 20000, "A")], antre=1)
tambah("E02", "Edge case", "unit di jalur lawan lebih dekat secara KM", ["kecelakaan 14+000 A"], ["kecelakaan 14+000 A"],
       katalog=[("X1", "patroli", 14000, "B"), ("X2", "patroli", 10000, "A")])
tambah("E03", "Edge case", "laporan tepat di titik putar balik KM 24", ["gangguan 24+000 B"], ["gangguan 24+000 B"])
# Known-answer: nilai harapan dihitung manual (lihat laporan Bagian 4.3)
tambah("K01", "Known-answer", "skenario A, hitung manual = 3445", SA, SA, harap=3445)
tambah("K02", "Known-answer", "212 ke KM 30+000 B lewat 2 putar balik = 1830",
       ["kecelakaan 30+000 B"], ["kecelakaan 30+000 B"], katalog=[("212", "patroli", 26000, "B")], harap=1830)
# Regression: input reproduksi minimal tiap bug yang sudah diperbaiki
tambah("R01", "Regression", "BUG-A: unit B KM 12 ke laporan B KM 14 (tidak boleh lawan arah)",
       ["kecelakaan 14+000 B"], ["kecelakaan 14+000 B"], katalog=[("P1", "patroli", 12000, "B")], harap=2130)
tambah("R02", "Regression", "BUG-B: 2 kecelakaan, katalog 1 patroli",
       ["kecelakaan 12+000 A", "kecelakaan 14+000 A"], ["kecelakaan 12+000 A", "kecelakaan 14+000 A"],
       katalog=[("P1", "patroli", 12000, "A")], antre=1)
tambah("R03", "Regression", "BUG-C: KM 'inf' dan kategori 'tabrakan', lalu valid",
       ["mogok inf A", "tabrakan 20+000 A", "mogok 20+000 A"], ["mogok 20+000 A"], n_invalid=2)

URUT = "NBIFEKR"
KASUS.sort(key=lambda c: (URUT.index(c["id"][0]), c["id"]))


def verifikasi():
    """V01: DFS = brute force pada 200 skenario acak. V02: BFS = Dijkstra referensi."""
    rng = random.Random(2026)
    v1 = 0
    for _ in range(200):
        n = rng.randint(1, 6)
        sc = []
        for _ in range(n):
            m = rng.randint(0, 80) * 500
            sc.append(f"{rng.choice(list(OK))} {m // 1000}+{m % 1000:03d} {rng.choice('AB')}")
        b = []
        for prog in ("tol_dfs.py", "tol_bruteforce.py"):
            out, err, rc = jalankan(prog, sc + [""])
            b.append(urai(out)[1] if rc == 0 else None)
        if b[0] is None or b[0] != b[1] or b[0] != ref_opt([S(x) for x in sc], KAT_DEFAULT):
            v1 += 1
    sys.path.insert(0, os.path.abspath(FOLDER))
    import importlib
    mod = importlib.import_module("tol_dfs")
    v2 = 0
    for _ in range(300):
        u = rng.choice(KAT_DEFAULT)
        ins = (None, rng.randint(0, 400) * 100, rng.choice("AB"))
        d = mod.bfs(mod.simpul(u[2], u[3]))[0][mod.simpul(ins[1], ins[2])]
        if d != ref_jarak((u[3], u[2] // 100), (ins[2], ins[1] // 100)):
            v2 += 1
    return v1, v2


def main():
    hasil = []
    for c in KASUS:
        ok_all, ket = True, []
        for prog in c["prog"]:
            ok, ring = cek(prog, c)
            ok_all &= ok
            ket.append(("DFS" if "dfs" in prog else "BF") + ": " + ring)
        hasil.append(dict(id=c["id"], kat=c["kategori"], input=c["desk"], status="LULUS" if ok_all else "GAGAL",
                          actual=" ; ".join(ket), harap=c["harap"] if c["harap"] is not None else ref_opt(c["scen"], c["kat"])))
    v1, v2 = verifikasi()
    hasil.append(dict(id="V01", kat="Verifikasi", input="200 skenario acak: biaya DFS = brute force = referensi",
                      status="LULUS" if v1 == 0 else "GAGAL", actual=f"{v1} ketidakcocokan", harap=0))
    hasil.append(dict(id="V02", kat="Verifikasi", input="300 pasangan titik: jarak BFS = Dijkstra referensi",
                      status="LULUS" if v2 == 0 else "GAGAL", actual=f"{v2} ketidakcocokan", harap=0))
    print(f"UJI BLACK-BOX folder '{FOLDER}'")
    print(f"{'ID':<5}{'Kategori':<13}{'Status':<7}Input / hasil")
    for h in hasil:
        print(f"{h['id']:<5}{h['kat']:<13}{h['status']:<7}{h['input']}")
        if h["status"] == "GAGAL":
            for part in h["actual"].split(" ; "):
                print(f"{'':6}-> {part[:90]}")
    lulus = sum(h["status"] == "LULUS" for h in hasil)
    print(f"\nRINGKASAN: {lulus} dari {len(hasil)} test case LULUS, {len(hasil) - lulus} GAGAL")
    if JSON_OUT:
        json.dump(hasil, open(JSON_OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
