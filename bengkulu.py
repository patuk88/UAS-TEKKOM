from lexer    import lexer
from parser   import Parser
from semantic import SemanticAnalyzer


class Interpreter:
    def __init__(self):
        self.variabel = {}   # menyimpan semua variabel user

    def evaluasi(self, node):
        tipe = node.get('type', '')

        if tipe == 'Program':
            hasil = None
            for stmt in node['body']:
                hasil = self.evaluasi(stmt)
            return hasil

        elif tipe == 'VarDecl':
            nilai = self.evaluasi(node['value'])
            self.variabel[node['name']] = nilai
            return nilai

        elif tipe == 'Assign':
            nilai = self.evaluasi(node['value'])
            self.variabel[node['name']] = nilai
            return nilai

        elif tipe == 'Cetak':
            nilai = self.evaluasi(node['value'])
            print(f"\n   Hasilnyo: {self.format_bengkulu(nilai)}\n")
            return nilai

        elif tipe == 'ExprStmt':
            return self.evaluasi(node['expr'])

        elif tipe == 'Literal':
            kind = node.get('kind', '')
            if kind == 'number':
                v = node['value']
                return float(v) if '.' in str(v) else int(v)
            elif kind == 'string':
                return str(node['value']).strip('"').strip("'")
            elif kind == 'boolean':
                return node['value'] == 'bener'
            return node['value']

        elif tipe == 'Identifier':
            nama = node['name']
            if nama not in self.variabel:
                raise NameError(
                    f"Variabel '{nama}' dak ado. "
                    f"Pake 'simpan {nama} = ...' dulu!"
                )
            return self.variabel[nama]

        elif tipe == 'Binary':
            kiri  = self.evaluasi(node['left'])
            kanan = self.evaluasi(node['right'])
            op    = node['op']
            if op == 'PLUS':
                return kiri + kanan
            elif op == 'MINUS':
                return kiri - kanan
            elif op == 'MULT':
                return kiri * kanan
            elif op == 'DIV':
                if kanan == 0:
                    raise ZeroDivisionError("Dak biso bagi samo nol!")
                return kiri / kanan
            elif op == 'MOD':
                return kiri % kanan
            elif op == 'EQ':
                return kiri == kanan
            elif op == 'NE':
                return kiri != kanan
            elif op == 'GT':
                return kiri > kanan
            elif op == 'LT':
                return kiri < kanan
            elif op == 'GE':
                return kiri >= kanan
            elif op == 'LE':
                return kiri <= kanan

        elif tipe == 'Logical':
            kiri  = self.evaluasi(node['left'])
            kanan = self.evaluasi(node['right'])
            if node['op'] == 'AND':
                return kiri and kanan
            elif node['op'] == 'OR':
                return kiri or kanan

        elif tipe == 'Unary':
            nilai = self.evaluasi(node['expr'])
            if node['op'] == 'MINUS':
                return -nilai
            elif node['op'] == 'NOT':
                return not nilai

        elif tipe == 'If':
            kondisi = self.evaluasi(node['cond'])
            if kondisi:
                for s in node['then']:
                    self.evaluasi(s)
            elif node['else']:
                for s in node['else']:
                    self.evaluasi(s)

        elif tipe == 'While':
            batas = 0
            while self.evaluasi(node['cond']):
                for s in node['body']:
                    self.evaluasi(s)
                batas += 1
                if batas > 10000:
                    raise RuntimeError(
                        "Loop 'selagi' jalan terlalu lamo! (infinite loop)"
                    )

        elif tipe == 'For':
            if node['init']:
                self.evaluasi(node['init'])
            batas = 0
            while node['cond'] is None or self.evaluasi(node['cond']):
                for s in node['body']:
                    self.evaluasi(s)
                if node['update']:
                    self.evaluasi(node['update'])
                batas += 1
                if batas > 10000:
                    raise RuntimeError(
                        "Loop 'untuk' jalan terlalu lamo!"
                    )

        elif tipe == 'IncDec':
            nama = node['name']
            if nama not in self.variabel:
                raise NameError(f"Variabel '{nama}' dak ado.")
            if node['op'] == 'INC':
                self.variabel[nama] += 1
            elif node['op'] == 'DEC':
                self.variabel[nama] -= 1

        elif tipe == 'FuncDecl':
            self.variabel[node['name']] = {
                '__fungsi__': True,
                'params'    : node['params'],
                'body'      : node['body'],
            }

        elif tipe == 'Call':
            nama = node['name']
            if nama not in self.variabel:
                raise NameError(f"Kegiatan '{nama}' dak ado.")
            fungsi = self.variabel[nama]
            if not isinstance(fungsi, dict) or not fungsi.get('__fungsi__'):
                raise TypeError(f"'{nama}' bukan kegiatan.")
            args = [self.evaluasi(a) for a in node['args']]
            simpan = dict(self.variabel)
            for param, arg in zip(fungsi['params'], args):
                self.variabel[param] = arg
            hasil = None
            try:
                for s in fungsi['body']:
                    hasil = self.evaluasi(s)
            except _ReturnSignal as r:
                hasil = r.nilai
            self.variabel = simpan
            return hasil

        elif tipe == 'Return':
            raise _ReturnSignal(
                self.evaluasi(node['value']) if node['value'] else None
            )

        elif tipe == 'Minta':
            return input("    Masukkan nilai: ")

        return None

    def format_bengkulu(self, nilai):
        """Format nilai ke representasi Bahasa Bengkulu."""
        if isinstance(nilai, bool):
            return "bener" if nilai else "salah"
        if isinstance(nilai, float) and nilai.is_integer():
            return str(int(nilai))
        if nilai is None:
            return "(kosong)"
        return str(nilai)


class _ReturnSignal(Exception):
    def __init__(self, nilai):
        self.nilai = nilai


# ── Angka ke Bahasa Bengkulu ──────────────────────────────
SATUAN = ['', 'satu', 'duo', 'tigo', 'empat', 'limo',
          'enam', 'tujuh', 'delapan', 'sembilan', 'sepuluh',
          'sebelas', 'duo belas', 'tigo belas', 'empat belas', 'limo belas',
          'enam belas', 'tujuh belas', 'delapan belas', 'sembilan belas']

def angka_ke_bengkulu(n):
    """Ubah angka ke kata dalam Bahasa Bengkulu."""
    try:
        n = int(n)
    except:
        return str(n)

    if n < 0:
        return "min " + angka_ke_bengkulu(-n)
    if n == 0:
        return "nol"
    if n < 20:
        return SATUAN[n]
    if n < 100:
        puluh = n // 10
        sisa  = n % 10
        hasil = ['', 'sepuluh', 'duo puluh', 'tigo puluh', 'empat puluh',
                 'limo puluh', 'enam puluh', 'tujuh puluh', 'delapan puluh',
                 'sembilan puluh'][puluh]
        if sisa:
            hasil += " " + SATUAN[sisa]
        return hasil
    if n < 1000:
        ratus = n // 100
        sisa  = n % 100
        hasil = ('seratus' if ratus == 1 else SATUAN[ratus] + ' ratus')
        if sisa:
            hasil += " " + angka_ke_bengkulu(sisa)
        return hasil
    if n < 1000000:
        rebu = n // 1000
        sisa = n % 1000
        hasil = ('seribu' if rebu == 1 else angka_ke_bengkulu(rebu) + ' ribu')
        if sisa:
            hasil += " " + angka_ke_bengkulu(sisa)
        return hasil
    return str(n)


# ── Proses Kode ───────────────────────────────────────────
def proses_kode(kode: str, interpreter: Interpreter, mode_detail=False):
    try:
        # 1. Lexer
        tokens = lexer(kode)
        if mode_detail:
            print("\n  [Token]")
            for t in tokens:
                if t['type'] != 'EOF':
                    print(f"    {t['type']:<14} → {t['value']}")

        # 2. Parser
        parser = Parser(tokens)
        ast    = parser.parse()
        if mode_detail:
            print("\n  [AST] Struktur program dianalisis")

        # 3. Semantic Analyzer
        analyzer = SemanticAnalyzer()
        for nama, val in interpreter.variabel.items():
            if isinstance(val, dict) and val.get('__fungsi__'):
                analyzer.scope.set(nama, {
                    'kategori'  : 'fungsi',
                    'tipe'      : 'fungsi',
                    'params'    : val['params'],
                    'jml_params': len(val['params']),
                })
            else:
                tipe = 'number'  if isinstance(val, (int, float)) else \
                       'string'  if isinstance(val, str)          else \
                       'boolean' if isinstance(val, bool)         else 'campuran'
                analyzer.scope.set(nama, {'kategori': 'variabel', 'tipe': tipe})

        hasil_s = analyzer.analisis(ast)
        if hasil_s['errors']:
            for e in hasil_s['errors']:
                print(f"\n    {e}")
            return

        # 4. Eksekusi
        interpreter.evaluasi(ast)

        # 5. Tampilkan variabel kalau ada perubahan
        tipe_stmt = [s.get('type') for s in ast.get('body', [])]
        if 'VarDecl' in tipe_stmt or 'Assign' in tipe_stmt:
            print(f"\n   Variabel yang ado kini:")
            for nama, val in interpreter.variabel.items():
                if not isinstance(val, dict):
                    kata = angka_ke_bengkulu(val) if isinstance(val, (int, float)) else str(val)
                    print(f"      {nama} = {val}  ({kata})")

    except SyntaxError as e:
        print(f"\n   Kasalahan sintaks: {e}")
    except NameError as e:
        print(f"\n   {e}")
    except ZeroDivisionError as e:
        print(f"\n   {e}")
    except Exception as e:
        print(f"\n   Kasalahan: {e}")


# ── Bantuan ───────────────────────────────────────────────
def tampilkan_bantuan():
    print("""
┌─────────────────────────────────────────────────────┐
│           PANDUAN BAHASO BENGKULU                   │
├─────────────────────────────────────────────────────┤
│  simpan x = 10;         → simpan variabel x = 10   │
│  simpan y = 5;          → simpan variabel y = 5    │
│  cetak x + y;           → tampilkan hasil x + y    │
│  cetak x * y;           → tampilkan hasil x * y    │
│  cetak x - y;           → tampilkan hasil x - y    │
│  cetak x / y;           → tampilkan hasil x / y    │
│                                                     │
│  kalo (x > y) {         → kalo x lebih besar       │
│      cetak "x besar";   →   tampilkan pesan        │
│  } kalo dak {           → kalo dak                 │
│      cetak "y besar";   →   tampilkan pesan        │
│  }                                                  │
│                                                     │
│  untuk (simpan i=0; i<5; i++) { → loop 5x          │
│      cetak i;                                       │
│  }                                                  │
│                                                     │
│  kegiatan tambah(a,b) { → buat kegiatan tambah     │
│      balik a + b;       │                           │
│  }                                                  │
│  cetak tambah(3, 7);    → panggil kegiatan         │
├─────────────────────────────────────────────────────┤
│  Perintah khusus:                                   │
│    bantuan   → tampilkan panduan ini                │
│    variabel  → tampilkan semua variabel             │
│    bersihkan → hapus semua variabel                 │
│    detil     → aktifkan/nonaktifkan mode detil      │
│    keluar    → keluar dari program                  │
└─────────────────────────────────────────────────────┘""")


# ── Terjemah Input Gaya Bebas ─────────────────────────────
import re as _re

def terjemah_input(baris: str, interpreter: Interpreter) -> str:
    """
    Terjemahkan input gaya bebas ke syntax Bahasa Bengkulu yang valid.
    Contoh:
      y=10       → simpan y = 10   (atau y = 10 kalau sudah ada)
      x=15       → simpan x = 15
      x+y=       → cetak x + y
      x+y        → cetak x + y
      x*y=       → cetak x * y
      x > y      → cetak x > y
    """
    b = baris.strip()

    KEYWORD_BENGKULU = ('simpan', 'cetak', 'kalo', 'selagi', 'untuk',
                        'kegiatan', 'balik', 'minta', 'bener', 'salah')
    if any(b.startswith(k) for k in KEYWORD_BENGKULU):
        return baris

    # Ekspresi dengan tanda = di akhir → cetak
    m = _re.match(r'^([^=]+)=\s*$', b)
    if m:
        ekspresi = m.group(1).strip()
        return f'cetak {ekspresi}'

    # Assignment: nama = nilai
    m = _re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$', b)
    if m:
        nama  = m.group(1).strip()
        nilai = m.group(2).strip()
        if nama in interpreter.variabel:
            return f'{nama} = {nilai}'       # reassign
        else:
            return f'simpan {nama} = {nilai}'  # deklarasi baru

    # Ekspresi aritmatika → cetak otomatis
    if _re.search(r'[+\-*/]', b) and not b.endswith(';'):
        return f'cetak {b}'

    return baris


# ── Pisah Pernyataan ──────────────────────────────────────
def pisah_pernyataan(baris: str) -> list:
    """
    Pisahkan satu baris input menjadi beberapa pernyataan.
    Contoh:
      "x=10 y=15 x+y=" → ["x=10", "y=15", "x+y="]
      "x=10"            → ["x=10"]
    """
    import re
    baris = baris.strip()

    KEYWORD_BENGKULU = ('simpan', 'cetak', 'kalo', 'selagi', 'untuk',
                        'kegiatan', 'balik', 'minta')
    if any(baris.startswith(k) for k in KEYWORD_BENGKULU):
        return [baris]

    pola = re.compile(
        r'([A-Za-z_][A-Za-z0-9_]*\s*=\s*[^=\s][^\s]*'
        r'|[^\s]+[+\-*/][^\s]*=?'
        r'|[A-Za-z_][A-Za-z0-9_]*)'
    )
    hasil = pola.findall(baris)

    if not hasil:
        return [baris]

    return [h.strip() for h in hasil if h.strip()]


# ── Main REPL ─────────────────────────────────────────────
def main():
    print("""
BELAJAR BAHASO BENGKULU - SELAMAT DATANG!
""")

    interpreter = Interpreter()
    mode_detil  = False
    buffer      = []

    BUKA_BLOK = ('kalo', 'selagi', 'untuk', 'kegiatan')

    while True:
        try:
            prompt = "  ... " if buffer else "bkl> "
            baris  = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print("\n\nMakasih! Sampai jumpo!")
            break

        baris_bersih = baris.strip().lower()

        if baris_bersih == 'keluar':
            print("\nMakasih! Sampai jumpo!\n")
            break

        if baris_bersih == 'bantuan':
            tampilkan_bantuan()
            continue

        if baris_bersih == 'variabel':
            if not interpreter.variabel:
                print("\n  (belum ado variabel)\n")
            else:
                print("\n   Variabel yang ado kini:")
                for nama, val in interpreter.variabel.items():
                    if not isinstance(val, dict):
                        kata = angka_ke_bengkulu(val) if isinstance(val, (int, float)) else str(val)
                        print(f"      {nama} = {val}  →  {kata}")
                print()
            continue

        if baris_bersih == 'bersihkan':
            interpreter.variabel.clear()
            print("\n   Semua variabel la dihapus.\n")
            continue

        if baris_bersih == 'detil':
            mode_detil = not mode_detil
            status = "AKTIF" if mode_detil else "NON-AKTIF"
            print(f"\n  Mode detil: {status}\n")
            continue

        buffer.append(baris)
        kode = '\n'.join(buffer)

        jml_buka  = sum(1 for b in buffer if any(b.strip().startswith(k) for k in BUKA_BLOK))
        jml_tutup = sum(1 for b in buffer if b.strip() == '}')

        if jml_buka > jml_tutup:
            continue

        if kode.strip():
            print()
            semua = []
            for b in buffer:
                for bagian in pisah_pernyataan(b):
                    semua.append(bagian)

            for stmt in semua:
                stmt = terjemah_input(stmt, interpreter)
                s = stmt.strip()
                if (s and
                    not s.endswith(';') and
                    not s.endswith('{') and
                    not s.endswith('}') and
                    not s.startswith('//')):
                    stmt = stmt.rstrip() + ';'
                if s:
                    proses_kode(stmt, interpreter, mode_detil)
            print()

        buffer = []


if __name__ == '__main__':
    main()