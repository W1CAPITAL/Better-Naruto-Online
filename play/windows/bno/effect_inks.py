"""RGB-only changes to initial solid and gradient fills of reviewed BR shapes."""
from hashlib import sha256
import struct
import zlib
from .wardrobe import inflate, tags, fixed_stream


def fills(data,tag):
    # Shape bounds and transformation matrices use MSB-first packed fields.
    def rect(pos):
        return pos+(5+4*(data[pos]>>3)+7)//8
    def matrix(pos):
        bit=pos*8
        def field(n):
            nonlocal bit
            value=0
            for _ in range(n):
                value=value*2+((data[bit//8]>>(7-bit%8))&1)
                bit+=1
            return value
        for _ in range(2):
            if field(1):
                field(2*field(5))
        field(2*field(5))
        return (bit+7)//8
    pos=rect(2)
    if tag==83:
        pos=rect(pos)+1
    n=data[pos]
    pos+=1
    if n==255 and tag!=2:
        n=struct.unpack_from('<H',data,pos)[0]
        pos+=2
    width=4 if tag in (32,83) else 3
    colors=[]
    for _ in range(n):
        kind=data[pos]
        pos+=1
        if kind==0:
            colors.append(pos)
            pos+=width
        elif kind in (16,18,19):
            pos=matrix(pos)
            count=data[pos]&15
            pos+=1
            for _ in range(count):
                colors.append(pos+1)
                pos+=1+width
            if kind==19:
                pos+=2
        elif 64<=kind<=67:
            pos=matrix(pos+2)
        else:
            raise ValueError('Preenchimento desconhecido')
        if pos>len(data):
            raise ValueError('Preenchimento incompleto')
    return colors


def tinted(body,steps):
    result=bytearray(body)
    count=0
    for tag,_,pos,data in tags(body):
        if tag not in (2,22,32,83):
            continue
        for off in fills(data,tag):
            r,g,b=data[off:off+3]
            if tag in (32,83) and not data[off+3]:
                continue
            peak=max(r,g,b)
            if peak<18 or min(r,g,b)>230:
                continue
            color=bytes(min(255,((a+b)//2)//steps*steps) for a,b in
                        zip((r,g,b),(peak//3,peak*4//5,peak)))
            if color!=data[off:off+3]:
                result[pos+off:pos+off+3]=color
                count+=1
    return bytes(result),count


def render(raw,steps):
    if steps not in (1,4,8,16,32):
        raise ValueError('Paleta não revisada')
    changed,count=tinted(inflate(raw),steps)
    if not count:
        raise ValueError('Sem preenchimentos')
    stream=fixed_stream(changed,len(raw)-8)
    if not stream:
        stream=zlib.compress(changed,9)
    new=raw[:8]+stream
    if len(new)!=len(raw) or inflate(new)!=changed:
        raise ValueError('Espaço insuficiente para a paleta')
    return new,count,count

# Only these exact BR inputs can take the vector path. A restoration has to
# reconstruct precisely the same fills in reverse. Other tags remain opaque.
REVIEWED = {
    "2c526bb40204e0bd3bbaf7f3aa716b05dc9300d5849951403369468849881740": 1,
    "e8f5aba2557dc07c3277ae3bda48efbd2e1ada5b1a534bb5a33c988db258a7e9": 1,
    "0c028b2b8d1492d41afa2b6b7b8186988f6b5bbf52153bd1c1a97853827cdad9": 32,
    "1d5e32b8927e66ec2e0b5a1ab7f023c09fa47824797619f8e81e16c51a325506": 1,
    "0b0d5025a8114143ef7cb048f98d12a6f3fd8f85ff9076a086844b59f38bf602": 1,
    "3e8745bdde1e16e06a85048a6afc50e054e740fec1c99fb53b95fc345ac23260": 1,
    "c7552e7cb59f6c93d8e19a4eef5e1033a94926a737a748bed735ba4f7b08e14f": 32,
    "e40fbe765a3c6d40662e563395f190b404d55f8b7d98a8b3174ec3e78b717d2f": 16,
    "c12c0d3f8a9918e6f2f3e266d88d8253200fc98d7b1aac40e6cc744a9c96583a": 1,
    "13fa7ab0c066743e92542737dba30499e1b705a308ce593a6b96b41def90d1b4": 1,
    "7ec9dd9739ceed3450a49f379b31eb0aa5be124836318cbc46fe07c8bd3343ae": 1,
    "ba377f8547a5e7b40a3f79aa8371b30d5cb65a6d8b8b10282655348dbe9e96a9": 1,
    "bf143fb46feef4ba8b9d014ff4e3b71a6be9f837d68fb588b8b38bea8c34bb01": 1,
    "9ded0d4c7ee22a98062a53bf744b1e08fe554d16581e641262381c787bc04a47": 1,
    "24d18ee58203cd6cdafc16b06268ad83eec6a011f14cfd23168dc2ce9581bf82": 1,
    "6a26fd19b5dcd8b76e79674dc16b29d0cf5b1cb950640423a5f0cd9f27acf043": 32
}


def same(before,after):
    for source,target in ((before,after),(after,before)):
        steps=REVIEWED.get(sha256(source).hexdigest())
        if steps and source[:4]==target[:4] and len(source)==len(target):
            expected,count=tinted(inflate(source),steps)
            if count and expected==inflate(target):
                return True
    return False
