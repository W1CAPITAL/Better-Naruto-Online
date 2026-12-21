import sharp from 'sharp';
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS,EXTTextureWebP} from '@gltf-transform/extensions';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const name=process.argv[2],doc=await io.read('shinobi/'+name+'-mesh.glb');
for(const tex of doc.getRoot().listTextures()){
 const bytes=await sharp(tex.getImage()).resize({width:1024,withoutEnlargement:true}).webp({quality:82}).toBuffer();
 tex.setImage(new Uint8Array(bytes)).setMimeType('image/webp');
}
doc.createExtension(EXTTextureWebP).setRequired(true);
await io.write('shinobi/ready/'+name+'.glb',doc);
