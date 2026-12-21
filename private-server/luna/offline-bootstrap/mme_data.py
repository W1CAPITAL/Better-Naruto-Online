"""Read the sealed objects, vectors and dictionaries used by local MME animations."""
from io import BytesIO
from struct import pack,unpack


UNDEFINED=object()


class Node(dict):
    def __init__(self,kind,label='',fixed=0):
        super().__init__()
        self.kind=kind
        self.label=label
        self.fixed=fixed


def read(raw, *, catalog=False):
    stream=BytesIO(raw)
    strings=[]
    objects=[]
    traits=[]
    def byte():
        return stream.read(1)[0]
    def uint():
        n=0
        for _ in range(3):
            b=byte()
            n=(n<<7)|(b&127)
            if b<128:
                return n
        return n*256+byte()
    def string():
        n=uint()
        if not n&1:
            return strings[n>>1]
        value=stream.read(n>>1).decode('utf8')
        if value:
            strings.append(value)
        return value
    def value():
        kind=byte()
        if kind==0 and catalog:
            return UNDEFINED
        if kind==1:
            return None
        if kind in (2,3):
            return kind==3
        if kind==4:
            n=uint()
            return n-(1<<29) if n&(1<<28) else n
        if kind==5:
            return unpack('>d',stream.read(8))[0]
        if kind==6:
            return string()
        if kind not in (9,10,16,17):
            raise ValueError(f'Tipo AMF não suportado {kind} em {stream.tell()}')
        ref=uint()
        if not ref&1:
            return objects[ref>>1]
        node=Node(kind)
        objects.append(node)
        if kind==10:
            if not ref&2:
                label,properties,dynamic=traits[ref>>2]
            else:
                if ref&4 or (ref&8 and not catalog):
                    raise ValueError('Classe AMF incompatível')
                label=string()
                properties=tuple(string() for _ in range(ref>>4))
                dynamic=bool(ref&8)
                traits.append((label,properties,dynamic))
            node.label=label
            for key in properties:
                node[key]=value()
            if dynamic:
                node.dynamic=True
                while (key:=string()):
                    node[key]=value()
        else:
            if kind==9:
                if string():
                    raise ValueError('Lista MME associativa')
            else:
                node.fixed=byte()
                if kind==16:
                    node.label=string()
            for index in range(ref>>1):
                key=value() if kind==17 else index
                node[key]=value()
        return node
    root=value()
    if stream.read(1) or (not catalog and not root.label.endswith('::MmeData')):
        raise ValueError('Objeto MME inválido')
    return root


def write(root):
    buf=bytearray()
    strings={}
    traits={}
    objects={}
    def uint(n):
        if n<128:
            buf.append(n)
        elif n<16384:
            buf.extend((n>>7|128,n&127))
        elif n<2097152:
            buf.extend((n>>14|128,(n>>7)&127|128,n&127))
        else:
            buf.extend((n>>22|128,(n>>15)&127|128,(n>>8)&127|128,n&255))
    def string(s):
        if not s:
            buf.append(1)
        elif s in strings:
            uint(strings[s]*2)
        else:
            strings[s]=len(strings)
            b=s.encode('utf8')
            uint(2*len(b)+1)
            buf.extend(b)
    def value(obj):
        if obj is UNDEFINED:
            buf.append(0)
        elif obj is None:
            buf.append(1)
        elif isinstance(obj,bool):
            buf.append(2+int(obj))
        elif isinstance(obj,int):
            buf.append(4)
            uint(obj&0x1fffffff)
        elif isinstance(obj,float):
            buf.append(5)
            buf.extend(pack('>d',obj))
        elif isinstance(obj,str):
            buf.append(6)
            string(obj)
        else:
            buf.append(obj.kind)
            if id(obj) in objects:
                uint(objects[id(obj)]*2)
                return
            objects[id(obj)]=len(objects)
            if obj.kind==10:
                if getattr(obj,'dynamic',False):
                    if obj.label:
                        raise ValueError('Objeto dinâmico com classe')
                    traits[("",None)]=len(traits)
                    uint(11)
                    string('')
                    for key,part in obj.items():
                        string(key)
                        value(part)
                    string('')
                    return
                trait=obj.label,tuple(obj)
                if trait in traits:
                    uint(traits[trait]*4+1)
                else:
                    traits[trait]=len(traits)
                    uint(len(obj)*16+3)
                    string(obj.label)
                    for key in obj:
                        string(key)
            else:
                uint(len(obj)*2+1)
                buf.append(1 if obj.kind==9 else obj.fixed)
                if obj.kind==16:
                    string(obj.label)
            for key,item in obj.items():
                if obj.kind==17:
                    value(key)
                value(item)
    value(root)
    return bytes(buf)

