"""Registro de acceso aleatorio. Cada réplica grande se vuelca a un temporal."""
from struct import Struct
from tempfile import SpooledTemporaryFile


class Movements:
    layout = Struct("<dQIIId")

    def __init__(self):
        self.stream = SpooledTemporaryFile(max_size=512*1024, mode="w+b")
        self.names = []
        self.keys = {}
        self.size = 0
        self.last = None
        self.buffer = bytearray()  # Lo más reciente, todavía sin escribir en el temporal.

    def flush(self):
        if self.buffer:
            self.stream.seek(self.size*self.layout.size-len(self.buffer))
            self.stream.write(self.buffer)
            self.buffer.clear()

    def key(self, name):
        if name not in self.keys:
            self.keys[name] = len(self.names)
            self.names.append(name)
        return self.keys[name]

    def append(self, move, end=-1):
        t,uid,a,b,e = move
        self.buffer += self.layout.pack(t,uid,self.key(a),self.key(b),self.key(e),end)
        self.size += 1
        if len(self.buffer) >= 65536:
            self.flush()

    def __len__(self):
        return self.size

    def record(self,i):
        if i < 0:
            i += self.size
        if not 0 <= i < self.size:
            raise IndexError(i)
        if self.last is None or self.last[0]!=i:
            self.flush()
            self.stream.seek(i*self.layout.size)
            t,uid,a,b,e,end=self.layout.unpack(self.stream.read(self.layout.size))
            self.last=i,(t,uid,self.names[a],self.names[b],self.names[e]),end
        return self.last

    def __getitem__(self,i):
        return self.record(i)[1]

    def close(self):
        self.buffer.clear()
        self.stream.close()


class Departures:
    def __init__(self,moves):
        self.moves = moves
        self.count = 0

    def __len__(self):
        return self.count

    def __contains__(self,i):
        return self.moves.record(i)[2]>=0

    def __getitem__(self,i):
        return self.moves.record(i)[2]
