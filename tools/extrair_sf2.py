"""Extrai amostras de um .sf2 para .wav por nome (filtro regex). Uso: extrair_sf2.py ficheiro.sf2 destino regex"""
import struct, sys, re, wave, os
f, out, pat = sys.argv[1], sys.argv[2], re.compile(sys.argv[3], re.I)
d = open(f, 'rb').read()
def chunks(b, o, end):
    while o < end:
        cid, sz = b[o:o+4], struct.unpack('<I', b[o+4:o+8])[0]
        yield cid, o+8, sz
        o += 8 + sz + (sz & 1)
smpl = shdr = None
for cid, o, sz in chunks(d, 12, len(d)):
    if cid == b'LIST':
        for c2, o2, s2 in chunks(d, o+4, o+sz):
            if c2 == b'smpl': smpl = (o2, s2)
            if c2 == b'shdr': shdr = (o2, s2)
for i in range(shdr[1]//46):
    r = d[shdr[0]+46*i: shdr[0]+46*i+46]
    name = r[:20].split(b'\0')[0].decode('latin1')
    st, en, ls, le, sr = struct.unpack('<5I', r[20:40])
    if name and pat.search(name):
        pcm = d[smpl[0]+2*st: smpl[0]+2*en]
        fn = os.path.join(out, re.sub(r'\W+', '_', name) + '.wav')
        with wave.open(fn, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
        print(f'{fn}  {(en-st)/sr:.2f}s  {sr}Hz')
