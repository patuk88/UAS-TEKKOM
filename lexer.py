import re

TOKEN_SPEC = [
    ('COMMENT_ML', r'/\*[\s\S]*?\*/'),
    ('COMMENT_SL', r'//.*'),
    ('STRING_DQ',  r'"([^"\\]|\\.)*"'),
    ('STRING_SQ',  r"'([^'\\]|\\.)*'"),
    ('EQ',   r'=='),
    ('NE',   r'!='),
    ('LE',   r'<='),
    ('GE',   r'>='),
    ('AND',  r'&&'),
    ('OR',   r'\|\|'),
    ('INC',  r'\+\+'),
    ('DEC',  r'--'),
    ('FLOAT',  r'\d+\.\d+'),
    ('NUMBER', r'\d+'),

    # Keyword Bahaso Bengkulu
    ('KALO_DAK',  r'\bkalo[ \t]+dak\b'),
    ('KALO',      r'\bkalo\b'),
    ('SELAGI',    r'\bselagi\b'),
    ('UNTUK',     r'\buntuk\b'),
    ('BALIK',     r'\bbalik\b'),
    ('SIMPAN',    r'\bsimpan\b'),
    ('KEGIATAN',  r'\bkegiatan\b'),
    ('BENER',     r'\bbener\b'),
    ('SALAH',     r'\bsalah\b'),
    ('CETAK',     r'\bcetak\b'),
    ('MINTA',     r'\bminta\b'),

    ('ID', r'[A-Za-z_][A-Za-z0-9_]*'),
    ('PLUS',      r'\+'),
    ('MINUS',     r'-'),
    ('MULT',      r'\*'),
    ('DIV',       r'/'),
    ('ASSIGN',    r'='),
    ('LT',        r'<'),
    ('GT',        r'>'),
    ('NOT',       r'!'),
    ('MOD',       r'%'),
    ('LPAREN',    r'\('),
    ('RPAREN',    r'\)'),
    ('LBRACE',    r'\{'),
    ('RBRACE',    r'\}'),
    ('COMMA',     r','),
    ('SEMICOLON', r';'),
    ('WHITESPACE', r'\s+'),
]

TOKEN_REGEX = []
for spec in TOKEN_SPEC:
    name, pattern = spec[0], spec[1]
    if name == "COMMENT_SL":
        TOKEN_REGEX.append((name, re.compile(pattern)))
    else:
        TOKEN_REGEX.append((name, re.compile(pattern, re.DOTALL)))


def lexer(code):
    tokens = []
    pos    = 0
    line   = 1
    col    = 1

    while pos < len(code):
        match = None

        for tok_type, regex in TOKEN_REGEX:
            match = regex.match(code, pos)

            if match:
                text = match.group(0)

                if '\n' in text:
                    line += text.count('\n')
                    col   = len(text) - text.rfind('\n')
                else:
                    col  += len(text)

                if tok_type in ('WHITESPACE', 'COMMENT_ML', 'COMMENT_SL'):
                    pos = match.end()
                    break

                tokens.append({
                    'type' : tok_type,
                    'value': text,
                    'line' : line,
                    'col'  : col,
                })

                pos = match.end()
                break

        if not match:
            raise SyntaxError(
                f"Karakter dak dikenal '{code[pos]}' "
                f"di baris {line} kolom {col}"
            )

    tokens.append({'type': 'EOF', 'value': 'EOF', 'line': line, 'col': col})
    return tokens


if __name__ == '__main__':
    kode = """
// Program Bahaso Bengkulu
simpan x = 10;
simpan y = 3;

kalo (x > y) {
    cetak "x lebih besar";
} kalo dak {
    cetak "y lebih besar";
}

kegiatan tambah(a, b) {
    balik a + b;
}

simpan hasil = tambah(x, y);
cetak hasil;

selagi (x > 0) {
    x = x - 1;
}
"""

    print("=" * 50)
    print("  LEXER - Kompiler Mini Bahaso Bengkulu")
    print("=" * 50)
    print("\n[KODE INPUT]")
    print(kode)

    hasil = lexer(kode)

    print("[HASIL TOKEN]")
    print(f"{'No':<4} {'Tipe':<16} {'Nilai':<20} {'Baris':<6} {'Kolom'}")
    print("-" * 56)
    for i, tok in enumerate(hasil, 1):
        print(f"{i:<4} {tok['type']:<16} {str(tok['value']):<20} {tok['line']:<6} {tok['col']}")