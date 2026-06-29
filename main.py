import sys
import os
from lexer     import lexer
from parser    import Parser, cetak_ast
from semantic  import SemanticAnalyzer, cetak_laporan
from bengkulu  import Interpreter, pisah_pernyataan, terjemah_input

BANNER = """
╔══════════════════════════════════════════════════════╗
║       KOMPILER MINI - BAHASO BENGKULU               ║
║            BELAJAR LURRRR !!!                       ║
╚══════════════════════════════════════════════════════╝
"""

TULUNG = """
┌─────────────────────────────────────────────────────┐
│           PANDUAN BAHASO BENGKULU                   │
├─────────────────────────────────────────────────────┤
│  simpan x = 10;         → simpan variabel x = 10   │
│  cetak "Halo";          → print output              │
│  kalo (x > 0) { }      → if                        │
│  kalo dak { }           → else                      │
│  selagi (x < 10) { }   → while                     │
│  untuk (simpan i=0; i<5; i++) { } → for            │
│  kegiatan f(a,b) { }   → deklarasi fungsi          │
│  balik a + b;           → return                    │
│  minta()                → input user                │
│  bener / salah          → true / false              │
│  // komentar satu baris                             │
│  /* komentar blok */                                │
├─────────────────────────────────────────────────────┤
│  Perintah khusus:                                   │
│    tulung    → tampilkan panduan ini                │
│    variabel  → tampilkan semua variabel             │
│    bersihkan → hapus semua variabel                 │
│    detil     → aktifkan/nonaktifkan mode detil      │
│    keluar    → keluar dari program                  │
└─────────────────────────────────────────────────────┘
"""


def proses(kode: str, interpreter: Interpreter, tampilkan_token=True, tampilkan_ast=True):
    ada_error = False

    try:
        print("\n" + "="*55)
        print("  [1] LEXER - Hasil Token")
        print("="*55)
        tokens = lexer(kode)

        if tampilkan_token:
            print(f"{'No':<4} {'Tipe':<16} {'Nilai':<22} {'Baris':<6} {'Kolom'}")
            print("-"*55)
            for i, tok in enumerate(tokens, 1):
                print(f"{i:<4} {tok['type']:<16} {str(tok['value']):<22} {tok['line']:<6} {tok['col']}")
        print(f"\n Total token: {len(tokens)}")

    except SyntaxError as e:
        print(f"\n Lexer Error: {e}")
        return

    try:
        print("\n" + "="*55)
        print("  [2] PARSER - Abstract Syntax Tree (AST)")
        print("="*55)
        parser = Parser(tokens)
        ast    = parser.parse()

        if tampilkan_ast:
            cetak_ast(ast)
        print("\n Parsing berhasil!")

    except Exception as e:
        print(f"\n Parser Error: {e}")
        return

    try:
        print("\n" + "="*55)
        print("  [3] SEMANTIC ANALYZER - Laporan")
        print("="*55)
        analyzer = SemanticAnalyzer()

        # Sinkronisasi variabel interpreter ke semantic analyzer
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

        hasil = analyzer.analisis(ast)
        cetak_laporan(hasil)

        if hasil['errors']:
            ada_error = True

    except Exception as e:
        print(f"\n Semantic Error: {e}")
        return

    if not ada_error:
        print("\n Program valid - dak ado kasalahan!")
        print("\n" + "="*55)
        print("  [4] INTERPRETER - Hasil Eksekusi")
        print("="*55)
        try:
            interpreter.evaluasi(ast)
        except Exception as e:
            print(f"\n Runtime Error: {e}")
    else:
        print(f"\n Ditemukan {len(hasil['errors'])} kasalahan. Perbaiki dulu kodenyo!")


def jalankan_file(path: str):
    if not os.path.exists(path):
        print(f" File dak ketemu: '{path}'")
        sys.exit(1)

    with open(path, 'r', encoding='utf-8') as f:
        kode = f.read()

    print(BANNER)
    print(f" File: {path}")
    print("\n[KODE INPUT]")
    print("-"*55)
    print(kode)
    print("-"*55)

    interpreter = Interpreter()
    proses(kode, interpreter)


def repl():
    print(BANNER)
    print("Ketik kode Bengkulu, terus enter untuk diproses.")
    print("Ketik 'tulung' untuk bantuan, 'keluar' untuk keluar.\n")

    interpreter = Interpreter()

    while True:
        try:
            print("-"*40)
            baris_list = []
            print("Masukkan kodenyo (Enter 2x untuk memproses):")

            while True:
                try:
                    baris = input()
                except EOFError:
                    break

                if baris.strip() == 'keluar':
                    print("Sampai jumpo!")
                    sys.exit(0)

                if baris.strip() == 'tulung':
                    print(TULUNG)
                    break

                if baris.strip() == 'variabel':
                    if not interpreter.variabel:
                        print("\n  (belum ado variabel)\n")
                    else:
                        print("\n   Variabel yang ado kini:")
                        for nama, val in interpreter.variabel.items():
                            if not isinstance(val, dict):
                                print(f"      {nama} = {val}")
                        print()
                    break

                if baris.strip() == 'bersihkan':
                    interpreter.variabel.clear()
                    print("\n   Semua variabel la dihapus.\n")
                    break

                if baris == '' and baris_list and baris_list[-1] == '':
                    break

                baris_list.append(baris)

            kode = '\n'.join(baris_list).strip()
            if kode:
                semua = []
                for b in baris_list:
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
                        proses(stmt, interpreter)

        except KeyboardInterrupt:
            print("\nSampai jumpo!")
            break


if __name__ == '__main__':
    if len(sys.argv) == 2:
        jalankan_file(sys.argv[1])
    else:
        repl()