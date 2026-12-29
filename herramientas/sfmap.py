"""Lee y escribe el contenedor CFF de SpellForce (mapas .map y GameData.cff)."""
import struct, zlib
MAGIC = 0xDD72DD12

class Chunk:
    def __init__(s, id, occ, packed, ver, data):
        s.id, s.occ, s.packed, s.ver, s.data = id, occ, packed, ver, data
    def __repr__(s): return f'<{s.id}.{s.occ} v{s.ver} {len(s.data)}b>'

def load(path):
    with open(path, 'rb') as f:
        b = f.read()
    head = struct.unpack_from('<5I', b)
    if head[0] != MAGIC: raise ValueError(f'{path}: no es un CFF')
    p, out = 20, []
    while p < len(b):
        id, occ, packed, size, ver = struct.unpack_from('<HHHIH', b, p); p += 12
        size += 4*packed  # el tamaño no cuenta los 4 bytes de «tamaño real»
        d = b[p:p+size]; p += size
        if len(d) != size: raise ValueError(f'{path}: trozo {id} cortado')
        if packed:
            n, = struct.unpack_from('<I', d); d = zlib.decompress(d[4:])
            if len(d) != n: raise ValueError(f'{path}: trozo {id} mide {len(d)}, no {n}')
        out.append(Chunk(id, occ, packed, ver, d))
    return head, out

def save(path, head, chunks):
    with open(path, 'wb') as f:
        f.write(struct.pack('<5I', *head))
        for c in chunks:
            d = struct.pack('<I', len(c.data)) + zlib.compress(c.data) if c.packed else c.data
            f.write(struct.pack('<HHHIH', c.id, c.occ, c.packed, len(d) - 4*c.packed, c.ver) + d)
