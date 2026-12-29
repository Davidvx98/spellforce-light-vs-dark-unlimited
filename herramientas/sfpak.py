"""Lista y extrae archivos .pak de SpellForce.  python sfpak.py archivo.pak [patrón] [carpeta_destino]"""
import struct, sys, fnmatch, pathlib

def entries(path):
    f = open(path, 'rb'); h = f.read(0x5C)
    if h[4:19] != b'MASSIVE PAKFILE': raise ValueError(f'{path}: no es un PAK')
    n, _, data, _ = struct.unpack_from('<4I', h, 0x4C)
    t = f.read(data - 0x5C); names = t[16*n:]
    s = lambda o: names[o:names.index(b'\0', o)][::-1].decode('latin1')
    for i in range(n):
        size, off, name, d = struct.unpack_from('<4I', t, 16*i)
        yield s(d & 0xFFFFFF) + '/' + s((name & 0xFFFFFF) + 2), data + off, size

if __name__ == '__main__':
    a = sys.argv[1:]
    pak, pat, out = a[0], a[1] if len(a) > 1 else '*', a[2] if len(a) > 2 else None
    for name, off, size in entries(pak):
        name = name.replace('\\', '/')
        if not fnmatch.fnmatch(name.lower(), pat.lower()): continue
        print(size, name)
        if out:
            p = pathlib.Path(out) / name
            if '..' in p.parts: continue
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(pak, 'rb') as f: f.seek(off); p.write_bytes(f.read(size))
