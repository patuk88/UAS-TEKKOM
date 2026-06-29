from lexer   import lexer
from parser  import Parser, cetak_ast


class SemanticError(Exception):
    pass

class SymbolTable:
    def __init__(self, parent=None, nama='global'):
        self.symbols = {}
        self.parent  = parent
        self.nama    = nama

    def set(self, name, info):
        self.symbols[name] = info

    def get(self, name):
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.get(name)
        return None

    def exists_local(self, name):
        return name in self.symbols


class SemanticAnalyzer:
    def __init__(self):
        self.scope        = SymbolTable(nama='global')
        self.errors       = []
        self.warnings     = []
        self.dalam_fungsi = False
        self.nama_fungsi  = None

    def error(self, msg):
        self.errors.append(f" [Error Semantik] {msg}")

    def warning(self, msg):
        self.warnings.append(f"  [Peringatan] {msg}")

    def masuk_scope(self, nama):
        self.scope = SymbolTable(parent=self.scope, nama=nama)

    def keluar_scope(self):
        self.scope = self.scope.parent

    # ── Entry Point ──────────────────────────────────────
    def analisis(self, ast):
        self.visit(ast)
        return {
            'errors'  : self.errors,
            'warnings': self.warnings,
        }

    # ── Visitor ──────────────────────────────────────────
    def visit(self, node):
        if node is None:
            return None
        tipe   = node.get('type', '')
        metode = getattr(self, f"visit_{tipe}", self.visit_unknown)
        return metode(node)

    def visit_unknown(self, node):
        self.warning(f"Node dak dikenal: {node.get('type')}")

    # ── Program ──────────────────────────────────────────
    def visit_Program(self, node):
        for stmt in node['body']:
            self.visit(stmt)

    # ── Deklarasi Variabel: simpan x = ...; ──────────────
    def visit_VarDecl(self, node):
        nama = node['name']
        if self.scope.exists_local(nama):
            self.warning(
                f"Variabel '{nama}' la dideklarasi di scope "
                f"'{self.scope.nama}'. Nilaino akan ditimpo."
            )
        tipe = self.visit(node['value'])
        self.scope.set(nama, {'kategori': 'variabel', 'tipe': tipe})
        return tipe

    # ── Assignment: x = ...; ─────────────────────────────
    def visit_Assign(self, node):
        nama = node['name']
        if not self.scope.get(nama):
            self.error(
                f"Variabel '{nama}' belum dideklarasi. "
                f"Pake 'simpan {nama} = ...' dulu."
            )
        tipe = self.visit(node['value'])
        info = self.scope.get(nama)
        if info:
            info['tipe'] = tipe
        return tipe

    # ── Cetak: cetak ekspresi; ───────────────────────────
    def visit_Cetak(self, node):
        self.visit(node['value'])

    # ── If: kalo (...) { } kalo dak { } ─────────────────
    def visit_If(self, node):
        self.visit(node['cond'])
        self.masuk_scope('kalo')
        for s in node['then']:
            self.visit(s)
        self.keluar_scope()
        if node['else']:
            self.masuk_scope('kalo_dak')
            for s in node['else']:
                self.visit(s)
            self.keluar_scope()

    # ── While: selagi (...) { } ──────────────────────────
    def visit_While(self, node):
        self.visit(node['cond'])
        self.masuk_scope('selagi')
        for s in node['body']:
            self.visit(s)
        self.keluar_scope()

    # ── For: untuk (...) { } ─────────────────────────────
    def visit_For(self, node):
        self.masuk_scope('untuk')
        if node['init']:   self.visit(node['init'])
        if node['cond']:   self.visit(node['cond'])
        if node['update']: self.visit(node['update'])
        for s in node['body']:
            self.visit(s)
        self.keluar_scope()

    # ── Deklarasi Fungsi: kegiatan f(a,b) { } ────────────
    def visit_FuncDecl(self, node):
        nama = node['name']
        if self.scope.get(nama):
            self.error(f"Kegiatan '{nama}' la dideklarasi sebelumnyo.")

        self.scope.set(nama, {
            'kategori'  : 'fungsi',
            'tipe'      : 'fungsi',
            'params'    : node['params'],
            'jml_params': len(node['params']),
        })

        simpan_fungsi = self.dalam_fungsi
        simpan_nama   = self.nama_fungsi
        self.dalam_fungsi = True
        self.nama_fungsi  = nama

        self.masuk_scope(f'kegiatan_{nama}')
        for param in node['params']:
            self.scope.set(param, {'kategori': 'parameter', 'tipe': 'campuran'})

        ada_balik = any(s.get('type') == 'Return' for s in node['body'])
        if not ada_balik:
            self.warning(
                f"Kegiatan '{nama}' dak ado pernyataan 'balik'. "
                f"Akan ngembalikan nilai kosong."
            )

        for s in node['body']:
            self.visit(s)

        self.keluar_scope()
        self.dalam_fungsi = simpan_fungsi
        self.nama_fungsi  = simpan_nama

    # ── Return: balik ekspresi; ──────────────────────────
    def visit_Return(self, node):
        if not self.dalam_fungsi:
            self.error(
                "'balik' dipakai di luar kegiatan. "
                "'balik' cuma boleh ado di dalam 'kegiatan'."
            )
        if node['value']:
            self.visit(node['value'])

    # ── Pemanggilan Fungsi ───────────────────────────────
    def visit_Call(self, node):
        nama = node['name']
        info = self.scope.get(nama)

        if not info:
            self.error(
                f"Kegiatan '{nama}' dak ketemu. "
                f"Pastiin la dideklarasi dengan 'kegiatan'."
            )
            return 'campuran'

        if info.get('kategori') != 'fungsi':
            self.error(f"'{nama}' bukan kegiatan, dak biso dipanggil.")
            return 'campuran'

        jml_params = info.get('jml_params', 0)
        jml_args   = len(node['args'])
        if jml_args != jml_params:
            self.error(
                f"Kegiatan '{nama}' butuh {jml_params} argumen, "
                f"tapi dikasih {jml_args}."
            )

        for arg in node['args']:
            self.visit(arg)
        return 'campuran'

    # ── ExprStmt ─────────────────────────────────────────
    def visit_ExprStmt(self, node):
        return self.visit(node['expr'])

    # ── Inc/Dec: x++; x--; ──────────────────────────────
    def visit_IncDec(self, node):
        nama = node['name']
        if not self.scope.get(nama):
            self.error(f"Variabel '{nama}' belum dideklarasi.")

    # ── Binary Operator ──────────────────────────────────
    def visit_Binary(self, node):
        tipe_kiri  = self.visit(node['left'])
        tipe_kanan = self.visit(node['right'])
        op         = node['op']

        if op in ('PLUS', 'MINUS', 'MULT', 'DIV', 'MOD'):
            if tipe_kiri == 'string' or tipe_kanan == 'string':
                if op != 'PLUS':
                    self.error(
                        f"Operator '{op}' dak biso dipakai pado string."
                    )
                return 'string'
            return 'number'

        if op in ('EQ', 'NE', 'LT', 'GT', 'LE', 'GE'):
            return 'boolean'

        return 'campuran'

    # ── Logical Operator ─────────────────────────────────
    def visit_Logical(self, node):
        self.visit(node['left'])
        self.visit(node['right'])
        return 'boolean'

    # ── Unary Operator ───────────────────────────────────
    def visit_Unary(self, node):
        tipe = self.visit(node['expr'])
        if node['op'] == 'NOT':
            return 'boolean'
        if node['op'] == 'MINUS':
            if tipe == 'string':
                self.error("Operator '-' dak biso dipakai pado string.")
            return 'number'
        return tipe

    # ── Literal ──────────────────────────────────────────
    def visit_Literal(self, node):
        kind = node.get('kind', '')
        if kind == 'number':  return 'number'
        if kind == 'string':  return 'string'
        if kind == 'boolean': return 'boolean'
        return 'campuran'

    # ── Identifier ───────────────────────────────────────
    def visit_Identifier(self, node):
        nama = node['name']
        info = self.scope.get(nama)
        if not info:
            self.error(
                f"Variabel '{nama}' belum dideklarasi. "
                f"Pake 'simpan {nama} = ...' dulu."
            )
            return 'campuran'
        return info.get('tipe', 'campuran')

    # ── Minta (input) ────────────────────────────────────
    def visit_Minta(self, node):
        return 'string'


# ── Cetak Laporan ─────────────────────────────────────────
def cetak_laporan(hasil):
    print("\n[LAPORAN SEMANTIC ANALYZER]")
    print("=" * 55)
    if not hasil['errors'] and not hasil['warnings']:
        print(" Aman! Dak ado kasalahan semantik!")
    else:
        for e in hasil['errors']:
            print(f"  {e}")
        for w in hasil['warnings']:
            print(f"  {w}")
    print("=" * 55)


# ── Demo ──────────────────────────────────────────────────
if __name__ == '__main__':

    # Test 1 - Program normal
    kode_benar = """
simpan x = 10;
simpan y = 3;

kegiatan tambah(a, b) {
    balik a + b;
}

simpan hasil = tambah(x, y);
cetak hasil;

kalo (x > y) {
    cetak "x lebih besar";
} kalo dak {
    cetak "y lebih besar";
}

selagi (x > 0) {
    x = x - 1;
}

untuk (simpan i = 0; i < 5; i++) {
    cetak i;
}
"""

    # Test 2 - Program dengan error
    kode_error = """
simpan x = 10;

cetak z;

kegiatan hitung(a, b) {
    balik a + b;
}

cetak hitung(x);

balik 99;
"""

    for label, kode in [
        ("Program Normal", kode_benar),
        ("Program dengan Error", kode_error)
    ]:
        print(f"\n{'='*55}")
        print(f"  {label}")
        print(f"{'='*55}")

        tokens   = lexer(kode)
        parser   = Parser(tokens)
        ast      = parser.parse()
        analyzer = SemanticAnalyzer()
        hasil    = analyzer.analisis(ast)
        cetak_laporan(hasil)