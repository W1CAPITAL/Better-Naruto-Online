"""Export complete, source-resolution R8.8 grids only. No resampling or panorama crops."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo
import hashlib
import json
import re
import struct
import sys
from bno_pack import RELEASE


def export(source, destination):
    with source.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=RELEASE:
            raise ValueError('BNO R8.8 inválido')
    results={}
    destination.mkdir(exist_ok=True)
    with ZipFile(source) as z:
        path='Arte/Natal/Grades/'
        for prefix,grid in json.loads(z.read(path+'indice.json')).items():
            region=prefix.rstrip('/').split('/')[-1]
            if not region.isdigit() or not grid:
                raise ValueError(prefix)
            file=destination/(region+'.lmap')
            with ZipFile(file,'w') as tiles:
                for key,box in sorted(grid.items()):
                    if not re.fullmatch(r'ImgItem/[a-f0-9]{32}\.jpg',key):
                        raise ValueError(key)
                    data=z.read(path+region+'/'+key.split('/')[-1])
                    marker=data.index(b'\xff\xc0')
                    height,width=struct.unpack_from('>HH',data,marker+5)
                    if (width,height)!=(box[2]-box[0],box[3]-box[1]):
                        raise ValueError('Dimensões divergentes '+key)
                    tiles.writestr(ZipInfo(key),data)
                tiles.writestr(ZipInfo('grid.json'),json.dumps(grid,sort_keys=True,separators=(',',':')))
            results[region]=[hashlib.sha256(file.read_bytes()).hexdigest(),file.stat().st_size,len(grid)]
    return results


if __name__=='__main__':
    directory=Path(__file__).resolve().parent
    manifest=export(Path(sys.argv[1]),directory/'regions')
    (directory/'cloudflare'/'regions.mjs').write_text('export const maps='+json.dumps(manifest,indent=2,sort_keys=True)+';\n','utf8')
    print(len(manifest),'regiões,',sum(m[2] for m in manifest.values()),'blocos')
