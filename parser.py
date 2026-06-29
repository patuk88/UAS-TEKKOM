from lexer import lexer


class ParserError(Exception):
    def __init__(self, msg, token):
        self.msg   = msg
        self.token = token
        super().__init__(self.__str__())

    def __str__(self):
        return (
            f"[Baris {self.token['line']} "
            f"Kolom {self.token['col']}] {self.msg}"
        )


class Parser:
    def __init__(self, tokens):
        self.tokens  = tokens
        self.pos     = 0
        self.current = tokens[0]

    def advance(self):
        self.pos += 1
        if self.pos < len(self.tokens):
            self.current = self.tokens[self.pos]

    def eat(self, t):
        if self.current['type'] == t:
            val = self.current
            self.advance()
            return val
        raise ParserError(
            f"Diharapkan '{t}', dapat '{self.current['type']}' "
            f"('{self.current['value']}')",
            self.current
        )

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return None
        return self.tokens[idx]['type']

    # ── Program ──────────────────────────────────────────
    def parse(self):
        body = []
        while self.current['type'] != 'EOF':
            body.append(self.statement())
        return {'type': 'Program', 'body': body}

    # ── Statement ────────────────────────────────────────
    def statement(self):
        t = self.current['type']

        if t == 'KALO':
            return self.if_stmt()
        if t == 'SELAGI':
            return self.while_stmt()
        if t == 'UNTUK':
            return self.for_stmt()
        if t == 'BALIK':
            return self.return_stmt()
        if t == 'SIMPAN':
            return self.var_decl()
        if t == 'KEGIATAN':
            return self.func_decl()
        if t == 'CETAK':
            return self.cetak_stmt()

        # Assignment atau pemanggilan fungsi
        if t == 'ID':
            if self.peek() == 'ASSIGN':
                return self.assign_stmt()
            if self.peek() == 'LPAREN':
                return self.call_stmt()
            # INC / DEC sebagai statement: x++;
            if self.peek() in ('INC', 'DEC'):
                return self.incdec_stmt()

        raise ParserError(
            f"Statement dak dikenal: '{self.current['value']}'",
            self.current
        )

    # ── Block ────────────────────────────────────────────
    def block(self):
        stmts = []
        while self.current['type'] not in ('RBRACE', 'EOF'):
            stmts.append(self.statement())
        return stmts

    # ── Deklarasi Variabel: simpan x = 10; ───────────────
    def var_decl(self):
        self.eat('SIMPAN')
        nama = self.eat('ID')['value']
        self.eat('ASSIGN')
        nilai = self.expression()
        self.eat('SEMICOLON')
        return {
            'type' : 'VarDecl',
            'name' : nama,
            'value': nilai,
        }

    # ── Assignment: x = ekspresi; ────────────────────────
    def assign_stmt(self):
        nama = self.eat('ID')['value']
        self.eat('ASSIGN')
        nilai = self.expression()
        self.eat('SEMICOLON')
        return {
            'type' : 'Assign',
            'name' : nama,
            'value': nilai,
        }

    # ── Cetak: cetak ekspresi; ───────────────────────────
    def cetak_stmt(self):
        self.eat('CETAK')
        nilai = self.expression()
        self.eat('SEMICOLON')
        return {
            'type' : 'Cetak',
            'value': nilai,
        }

    # ── If / Else: kalo (...) { } kalo dak { } ───────────
    def if_stmt(self):
        self.eat('KALO')
        self.eat('LPAREN')
        cond = self.expression()
        self.eat('RPAREN')
        self.eat('LBRACE')
        then = self.block()
        self.eat('RBRACE')

        else_part = None
        if self.current['type'] == 'KALO_DAK':
            self.eat('KALO_DAK')
            self.eat('LBRACE')
            else_part = self.block()
            self.eat('RBRACE')

        return {
            'type': 'If',
            'cond': cond,
            'then': then,
            'else': else_part,
        }

    # ── While: selagi (...) { } ──────────────────────────
    def while_stmt(self):
        self.eat('SELAGI')
        self.eat('LPAREN')
        cond = self.expression()
        self.eat('RPAREN')
        self.eat('LBRACE')
        body = self.block()
        self.eat('RBRACE')
        return {
            'type': 'While',
            'cond': cond,
            'body': body,
        }

    # ── For: untuk (simpan i=0; i<5; i++) { } ────────────
    def for_stmt(self):
        self.eat('UNTUK')
        self.eat('LPAREN')

        # Init: simpan i = 0;
        init = None
        if self.current['type'] == 'SIMPAN':
            init = self.var_decl()
        elif self.current['type'] == 'SEMICOLON':
            self.eat('SEMICOLON')

        # Kondisi: i < 10;
        cond = None
        if self.current['type'] != 'SEMICOLON':
            cond = self.expression()
        self.eat('SEMICOLON')

        # Update: i++
        update = None
        if self.current['type'] != 'RPAREN':
            if self.current['type'] == 'ID' and self.peek() in ('INC', 'DEC'):
                nama = self.eat('ID')['value']
                op   = self.eat(self.current['type'])['type']
                update = {'type': 'IncDec', 'name': nama, 'op': op}
            else:
                nama = self.eat('ID')['value']
                self.eat('ASSIGN')
                nilai = self.expression()
                update = {'type': 'Assign', 'name': nama, 'value': nilai}

        self.eat('RPAREN')
        self.eat('LBRACE')
        body = self.block()
        self.eat('RBRACE')

        return {
            'type'  : 'For',
            'init'  : init,
            'cond'  : cond,
            'update': update,
            'body'  : body,
        }

    # ── Return: balik ekspresi; ──────────────────────────
    def return_stmt(self):
        self.eat('BALIK')
        val = None
        if self.current['type'] != 'SEMICOLON':
            val = self.expression()
        self.eat('SEMICOLON')
        return {'type': 'Return', 'value': val}

    # ── Deklarasi Fungsi: kegiatan f(a,b) { } ────────────
    def func_decl(self):
        self.eat('KEGIATAN')
        nama = self.eat('ID')['value']
        self.eat('LPAREN')
        params = []
        while self.current['type'] != 'RPAREN':
            params.append(self.eat('ID')['value'])
            if self.current['type'] == 'COMMA':
                self.eat('COMMA')
        self.eat('RPAREN')
        self.eat('LBRACE')
        body = self.block()
        self.eat('RBRACE')
        return {
            'type'  : 'FuncDecl',
            'name'  : nama,
            'params': params,
            'body'  : body,
        }

    # ── Call Statement: f(arg1, arg2); ───────────────────
    def call_stmt(self):
        nama = self.eat('ID')['value']
        self.eat('LPAREN')
        args = []
        while self.current['type'] != 'RPAREN':
            args.append(self.expression())
            if self.current['type'] == 'COMMA':
                self.eat('COMMA')
        self.eat('RPAREN')
        self.eat('SEMICOLON')
        return {
            'type': 'ExprStmt',
            'expr': {'type': 'Call', 'name': nama, 'args': args},
        }

    # ── Inc/Dec Statement: x++; atau x--; ────────────────
    def incdec_stmt(self):
        nama = self.eat('ID')['value']
        op   = self.eat(self.current['type'])['type']
        self.eat('SEMICOLON')
        return {'type': 'IncDec', 'name': nama, 'op': op}

    # ── Ekspresi ─────────────────────────────────────────
    def expression(self):
        return self.logical()

    def logical(self):
        left = self.equality()
        while self.current['type'] in ('AND', 'OR'):
            op = self.current['type']
            self.advance()
            right = self.equality()
            left  = {'type': 'Logical', 'op': op, 'left': left, 'right': right}
        return left

    def equality(self):
        left = self.comparison()
        while self.current['type'] in ('EQ', 'NE'):
            op = self.current['type']
            self.advance()
            right = self.comparison()
            left  = {'type': 'Binary', 'op': op, 'left': left, 'right': right}
        return left

    def comparison(self):
        left = self.term()
        while self.current['type'] in ('LT', 'GT', 'LE', 'GE'):
            op = self.current['type']
            self.advance()
            right = self.term()
            left  = {'type': 'Binary', 'op': op, 'left': left, 'right': right}
        return left

    def term(self):
        left = self.factor()
        while self.current['type'] in ('PLUS', 'MINUS'):
            op = self.current['type']
            self.advance()
            right = self.factor()
            left  = {'type': 'Binary', 'op': op, 'left': left, 'right': right}
        return left

    def factor(self):
        left = self.unary()
        while self.current['type'] in ('MULT', 'DIV', 'MOD'):
            op = self.current['type']
            self.advance()
            right = self.unary()
            left  = {'type': 'Binary', 'op': op, 'left': left, 'right': right}
        return left

    def unary(self):
        if self.current['type'] in ('NOT', 'MINUS'):
            op = self.current['type']
            self.advance()
            return {'type': 'Unary', 'op': op, 'expr': self.unary()}
        return self.primary()

    def primary(self):
        tok = self.current

        if tok['type'] in ('NUMBER', 'FLOAT'):
            self.advance()
            return {'type': 'Literal', 'kind': 'number', 'value': tok['value']}

        if tok['type'] in ('STRING_DQ', 'STRING_SQ'):
            self.advance()
            return {'type': 'Literal', 'kind': 'string', 'value': tok['value']}

        if tok['type'] == 'BENER':
            self.advance()
            return {'type': 'Literal', 'kind': 'boolean', 'value': 'bener'}

        if tok['type'] == 'SALAH':
            self.advance()
            return {'type': 'Literal', 'kind': 'boolean', 'value': 'salah'}

        if tok['type'] == 'MINTA':
            self.advance()
            self.eat('LPAREN')
            self.eat('RPAREN')
            return {'type': 'Minta'}

        if tok['type'] == 'ID':
            self.advance()
            # Pemanggilan fungsi dalam ekspresi: f(x, y)
            if self.current['type'] == 'LPAREN':
                self.eat('LPAREN')
                args = []
                while self.current['type'] != 'RPAREN':
                    args.append(self.expression())
                    if self.current['type'] == 'COMMA':
                        self.eat('COMMA')
                self.eat('RPAREN')
                return {'type': 'Call', 'name': tok['value'], 'args': args}
            return {'type': 'Identifier', 'name': tok['value']}

        if tok['type'] == 'LPAREN':
            self.eat('LPAREN')
            expr = self.expression()
            self.eat('RPAREN')
            return expr

        raise ParserError(
            f"Ekspresi dak valid: '{tok['value']}'", tok
        )


# ── Cetak AST ────────────────────────────────────────────
import json

def cetak_ast(node, indent=0):
    spasi = "  " * indent
    if isinstance(node, dict):
        tipe = node.get('type', '?')
        if tipe == 'Program':
            print(f"{spasi}Program")
            for stmt in node.get('body', []):
                cetak_ast(stmt, indent + 1)
        elif tipe == 'VarDecl':
            print(f"{spasi}VarDecl: {node['name']}")
            cetak_ast(node['value'], indent + 1)
        elif tipe == 'Assign':
            print(f"{spasi}Assign: {node['name']}")
            cetak_ast(node['value'], indent + 1)
        elif tipe == 'Cetak':
            print(f"{spasi}Cetak:")
            cetak_ast(node['value'], indent + 1)
        elif tipe == 'If':
            print(f"{spasi}If:")
            print(f"{spasi}  [kondisi]")
            cetak_ast(node['cond'], indent + 2)
            print(f"{spasi}  [then]")
            for s in node['then']: cetak_ast(s, indent + 2)
            if node['else']:
                print(f"{spasi}  [else]")
                for s in node['else']: cetak_ast(s, indent + 2)
        elif tipe == 'While':
            print(f"{spasi}While:")
            print(f"{spasi}  [kondisi]")
            cetak_ast(node['cond'], indent + 2)
            print(f"{spasi}  [body]")
            for s in node['body']: cetak_ast(s, indent + 2)
        elif tipe == 'For':
            print(f"{spasi}For:")
            if node['init']:
                print(f"{spasi}  [init]"); cetak_ast(node['init'], indent + 2)
            if node['cond']:
                print(f"{spasi}  [cond]"); cetak_ast(node['cond'], indent + 2)
            if node['update']:
                print(f"{spasi}  [update]"); cetak_ast(node['update'], indent + 2)
            print(f"{spasi}  [body]")
            for s in node['body']: cetak_ast(s, indent + 2)
        elif tipe == 'FuncDecl':
            print(f"{spasi}FuncDecl: {node['name']}({', '.join(node['params'])})")
            for s in node['body']: cetak_ast(s, indent + 1)
        elif tipe == 'Return':
            print(f"{spasi}Return:")
            if node['value']: cetak_ast(node['value'], indent + 1)
        elif tipe == 'Call':
            print(f"{spasi}Call: {node['name']}()")
            for a in node['args']: cetak_ast(a, indent + 1)
        elif tipe == 'ExprStmt':
            cetak_ast(node['expr'], indent)
        elif tipe == 'Binary':
            print(f"{spasi}Binary: {node['op']}")
            cetak_ast(node['left'],  indent + 1)
            cetak_ast(node['right'], indent + 1)
        elif tipe == 'Logical':
            print(f"{spasi}Logical: {node['op']}")
            cetak_ast(node['left'],  indent + 1)
            cetak_ast(node['right'], indent + 1)
        elif tipe == 'Unary':
            print(f"{spasi}Unary: {node['op']}")
            cetak_ast(node['expr'], indent + 1)
        elif tipe == 'Literal':
            print(f"{spasi}Literal ({node['kind']}): {node['value']}")
        elif tipe == 'Identifier':
            print(f"{spasi}Identifier: {node['name']}")
        elif tipe == 'IncDec':
            print(f"{spasi}IncDec: {node['name']} {node['op']}")
        elif tipe == 'Minta':
            print(f"{spasi}Minta()")
        else:
            print(f"{spasi}{tipe}: {json.dumps(node)}")
    else:
        print(f"{spasi}{node}")


# ── Demo ─────────────────────────────────────────────────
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

untuk (simpan i = 0; i < 5; i++) {
    cetak i;
}
"""

    print("=" * 55)
    print("  PARSER + AST - Kompiler Mini Bahaso Bengkulu")
    print("=" * 55)
    print("\n[KODE INPUT]")
    print(kode)

    tokens = lexer(kode)
    parser = Parser(tokens)
    ast    = parser.parse()

    print("\n[ABSTRACT SYNTAX TREE]")
    print("-" * 55)
    cetak_ast(ast)
    print("-" * 55)
    print("\n Parsing berhasil!")