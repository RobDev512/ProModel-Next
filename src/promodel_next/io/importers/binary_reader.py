"""Lectura acotada de binarios; no modifica el archivo de entrada."""
import struct

class FormatError(ValueError):
    pass

class Reader:
    def __init__(self, data, pos=0):
        self.data = data
        self.pos = pos

    def take(self, size):
        if size < 0 or self.pos < 0 or self.pos + size > len(self.data):
            raise FormatError(f'Lectura fuera de límites en 0x{self.pos:X}')
        start = self.pos
        self.pos += size
        return self.data[start:self.pos]

    def u16(self):
        return struct.unpack('<H', self.take(2))[0]

    def string(self):
        size = self.u16()
        raw = self.take(size)
        try:
            value = raw.decode('cp1252')
        except UnicodeDecodeError as exc:
            raise FormatError(f'Cadena inválida en 0x{self.pos-size:X}') from exc
        if any(ord(c)<32 and c not in '\r\n\t' for c in value):
            raise FormatError(f'Cadena con controles en 0x{self.pos-size:X}')
        return value

    def require(self, expected):
        start = self.pos
        if self.take(len(expected)) != expected:
            raise FormatError(f'Patrón no reconocido en 0x{start:X}')

    def skip(self, size):
        self.take(size)
