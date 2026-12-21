"""Convert a player-supplied Blender Collada export into the optional local village.

Requires NumPy and Node with sharp. No Blender scripts or native plug-ins are loaded.
"""
from pathlib import Path
from urllib.parse import unquote
import argparse
import collections
import gzip
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np


def parse_scene(stream):
    images, effects, materials, meshes, objects = {}, {}, {}, {}, []
    for _, element in ET.iterparse(stream):
        tag = element.tag = element.tag.split('}')[-1]
        key = element.get('id')
        if tag == 'image':
            images[key] = unquote(element.findtext('init_from') or '').replace(chr(92), '/').split('/')[-1]
        elif tag == 'effect':
            diffuse = element.find('.//diffuse/texture')
            if diffuse is not None:
                sampler = diffuse.get('texture')
                slots = {p.get('sid'): p for p in element.findall('profile_COMMON/newparam')}
                if sampler in slots:
                    surface = slots[sampler].findtext('sampler2D/source')
                    if surface in slots:
                        effects[key] = slots[surface].findtext('surface/init_from')
        elif tag == 'material':
            materials[key] = element.find('instance_effect').get('url')[1:]
        elif tag == 'geometry':
            mesh = element.find('mesh')
            positions = mesh.find('vertices/input').get('source')[1:]
            arrays = {}
            for source in mesh.findall('source'):
                data = source.findtext('float_array')
                if not data:
                    continue
                stride = int(source.find('technique_common/accessor').get('stride'))
                if stride == 2 or source.get('id') == positions:
                    arrays[source.get('id')] = np.fromstring(data, sep=' ', dtype='<f4').reshape(-1, stride)
            parts = []
            for group in mesh.findall('triangles'):
                data = group.findtext('p')
                if not data or positions not in arrays:
                    continue
                attrs = group.findall('input')
                width = 1 + max(int(i.get('offset')) for i in attrs)
                offsets = np.fromstring(data, sep=' ', dtype=np.int32).reshape(-1, width)
                vertex = next(a for a in attrs if a.get('semantic') == 'VERTEX')
                coord = next((a for a in attrs if a.get('semantic') == 'TEXCOORD'), None)
                pos = arrays[positions][offsets[:, int(vertex.get('offset'))]]
                if coord is not None and coord.get('source')[1:] in arrays:
                    uv = arrays[coord.get('source')[1:]][offsets[:, int(coord.get('offset'))]]
                else:
                    uv = np.zeros((len(pos), 2), dtype='<f4')
                parts.append((group.get('material'), pos, uv))
            meshes[key] = parts
        elif tag == 'node':
            inst = element.find('instance_geometry')
            if inst is not None:
                matrix = np.fromstring(element.findtext('matrix'), sep=' ', dtype='<f4').reshape(4, 4)
                mats = {m.get('symbol'): m.get('target')[1:] for m in inst.findall('.//instance_material')}
                objects.append((inst.get('url')[1:], matrix, mats))
        else:
            continue
        element.clear()
    return images, effects, materials, meshes, objects


def import_portraits(root, destination):
    folders = sorted(root.glob('*/assets/user/ninja/ninjaBigImg'), reverse=True)
    ids = ['10000101','10000201','10000301','10000401','10000501','11000101','11000201']
    for code in ids:
        source = next((path / (code+'.png') for path in folders if (path / (code+'.png')).is_file()), None)
        if source is None:
            raise FileNotFoundError(code + '.png')
        shutil.copyfile(source, destination / (code+'.png'))
    (destination / 'portraits.json').write_text(json.dumps(ids), encoding='utf-8')


def build(archive, destination):
    files = {name.split('/')[-1].lower(): name for name in archive.namelist()
             if name.count('/') == 1 and name.lower().endswith(('.png', '.dae'))}
    with archive.open(files['hidden leaf village - complete.dae']) as stream:
        images, effects, materials, meshes, objects = parse_scene(stream)
    print(len(objects), 'objetos', flush=True)
    destination.mkdir(parents=True, exist_ok=True)
    textures, groups = {}, collections.defaultdict(list)
    for source, matrix, overrides in objects:
        for symbol, pos, uv in meshes.get(source, []):
            material = materials.get(overrides.get(symbol, symbol))
            name = images.get(effects.get(material), '').lower()
            file = files.get(name)
            tex = textures.setdefault(file, len(textures)) if file else -1
            xyz = (pos @ matrix[:3, :3].T + matrix[:3, 3])[:, [0, 2, 1]]
            xyz[:, 1] -= 129
            xyz[:, 2] *= -1
            if not np.isfinite(xyz).all() or not np.isfinite(uv).all():
                raise ValueError(source)
            box = (xyz.min(axis=0) + xyz.max(axis=0)) * .5
            cell = tuple(np.floor(box / 32).astype(int))
            groups[(cell, tex)].append(np.column_stack((xyz, uv)))
    index = []
    with gzip.open(destination / 'aldeia.gz', 'wb', compresslevel=3) as output:
        for (_, tex), buffers in groups.items():
            data = np.concatenate(buffers).astype('<f4', copy=False)
            index.append([tex, len(data)])
            output.write(data.tobytes())
    print(sum(row[1] for row in index)//3, 'triângulos,', len(textures), 'texturas', flush=True)
    (destination / 'chunks.json').write_text(json.dumps({'chunks': index, 'textures': len(textures)}))
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        for file, number in textures.items():
            with archive.open(file) as src, (folder / str(number)).open('wb') as dst:
                shutil.copyfileobj(src, dst)
        subprocess.run(['node', '-e', """
const sharp=require('sharp'),path=require('node:path');
const [src,dest,count]=process.argv.slice(1);
(async()=>{
 for(let i=0;i<Number(count);i++){
  await sharp(path.join(src,String(i))).resize({width:512,height:512,fit:'inside',withoutEnlargement:true})
   .webp({quality:82}).toFile(path.join(dest,i+'.webp'));
 }
})().catch(error=>{console.error(error);process.exitCode=1});
""", str(folder), str(destination), str(len(textures))], check=True)
    (destination / 'chunks.json').replace(destination / 'aldeia.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--portraits', type=Path, help='Local cdn_full directory')
    parser.add_argument('--atlas', type=Path, help='Regional map in PNG format')
    parser.add_argument('--extras-only', action='store_true')
    args = parser.parse_args()
    if not args.extras_only:
        with zipfile.ZipFile(args.archive) as archive:
            build(archive, args.destination.resolve())
    if args.portraits:
        import_portraits(args.portraits, args.destination)
    if args.atlas:
        shutil.copyfile(args.atlas, args.destination / 'atlas.png')
