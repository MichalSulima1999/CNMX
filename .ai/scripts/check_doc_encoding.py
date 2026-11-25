"""Kontrola kodowania plikow dokumentacji: UTF-8 bez BOM, 0 x U+FFFD.

Uzycie: python .ai\\scripts\\check_doc_encoding.py plik1 [plik2 ...]
"""
import sys

files = sys.argv[1:]
bad = False
for p in files:
    b = open(p, 'rb').read()
    bom = b.startswith(b'\xef\xbb\xbf')
    try:
        t = b.decode('utf-8')
    except UnicodeDecodeError as e:
        print('%-70s BLAD UTF-8: %s' % (p, e))
        bad = True
        continue
    n = t.count('\ufffd')
    crlf = b.count(b'\r\n')
    lf = b.count(b'\n')
    print('%-70s BOM=%-5s U+FFFD=%d CRLF=%d LF=%d' % (p, bom, n, crlf, lf))
    if bom or n:
        bad = True
sys.exit(1 if bad else 0)
