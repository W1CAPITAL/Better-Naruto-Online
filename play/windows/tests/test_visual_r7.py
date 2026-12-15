from collections import Counter
from itertools import permutations
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from PIL import Image
from bno import cosmetics as fx, panorama, interface_icons, wardrobe as w

PREFIX = 'PT_NarutoAlpha6.00Build300/assets/'


def string(data):
    tag = len(data)*2+1
    return (bytes([tag]) if tag<128 else bytes([129,tag-128]))+data


def dictionary(order):
    cfg = b'\x11\x05\0'
    for x in (0,1):
        cfg += b'\x06'+string(str(x*1000).encode())
        cfg += (b'\x0a\x33'+string(b'MapBgImgInfo_Class_Alias')+b''.join(map(string,order))
                if not x else b'\x0a\x01')
        url = b'assets/scene/map/10005/ImgItem/'+bytes([97+x])*32+b'.jpg'
        values = {b'imgX':bytes([4,x]), b'imgY':b'\x04\0', b'url':b'\x06'+string(url)}
        cfg += b''.join(values[field] for field in order)
    return cfg


class VisualR7(TestCase):
    def test_all_field_orders_and_rejected_metadata(self):
        header = pack('>IIII',400,256,256,256)
        for order in permutations([b'imgX',b'url',b'imgY']):
            cfg = dictionary(order)
            grid = panorama.rectangles('10005',header,cfg)
            self.assertEqual(grid['ImgItem/'+'b'*32+'.jpg'],(256,0,400,256,400,256))
            for broken in (cfg[:-1],cfg+b'!',cfg.replace(b'1000\n',b'2000\n'),
                           cfg.replace(b'b'*32,b'a'*32),cfg.replace(b'imgY',b'imgX')):
                self.assertFalse(panorama.rectangles('10005',header,broken))
            self.assertFalse(panorama.rectangles('10004',header,cfg))

    def test_reviewed_map_stages_resident_background_only(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            images = root/'Natal/Panoramas'
            images.mkdir(parents=True)
            Image.new('RGB',(800,800),'green').save(images/'10005.png')
            prefix = PREFIX+'scene/map/10005/'
            def slot(name):
                return fx.Slot(prefix+name,'Mapa','10005','f_1',0,4000,b'')
            a,b,extra,mini = [slot(n) for n in ('ImgItem/'+'a'*32+'.jpg','ImgItem/'+'b'*32+'.jpg','ImgItem/'+'c'*32+'.jpg','sceneMap.jpg')]
            layout = {a.name:(0,0,64,64,3000,3000),b.name:(64,0,128,64,3000,3000)}
            def plan(rows,active=True):
                stats = Counter()
                data = w.jpeg(Image.new('RGB',(64,64),'red'),4000)
                with mock.patch.object(panorama,'layouts',return_value=layout), \
                        mock.patch.object(fx,'original',return_value=(data,data)):
                    changes,_ = fx.plan_maps(root,rows,None,fx.Pack(root),
                        dict(map=w.WINTER,progressive_maps=active),None,stats,[])
                return [change[0] for change in changes],stats
            self.assertEqual(plan([a,extra,mini],False)[0],[])
            self.assertEqual(plan([a,extra])[0],[])
            self.assertEqual(plan([a,extra,mini])[0],[a,mini])
            self.assertEqual(plan([a,extra,mini])[1]['Mapas por trechos'],1)
            self.assertEqual(plan([a,b,extra,mini])[1]['Mapas completos'],1)
            self.assertEqual(plan([a,b,extra,mini])[0],[a,b,mini])

    def test_portrait_id_shape_and_revision(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            portraits = root/'Natal/OSSIA'
            portraits.mkdir(parents=True)
            path = portraits/'11001631.png'
            src = w.encode(Image.new('RGBA',(176,68),'red'),size=5000)
            path.write_bytes(src)
            art = fx.Pack(root)
            def slot(key='11001631',size='176_68',suffix=''):
                name = PREFIX+'battle/role/head_'+size+'/'+key+suffix+'.png'
                return fx.Slot(name,*fx.classify(name),'f_1',0,len(src),b'')
            revision = fx.revision('v',slot(),art)
            path.write_bytes(w.encode(Image.new('RGBA',(176,68),'blue')))
            self.assertNotEqual(revision,fx.revision('v',slot(),art))
            self.assertEqual(fx.portrait_source(slot(),art),path)
            self.assertIsNone(fx.portrait_source(slot(size='45_45'),art))
            self.assertIsNone(fx.portrait_source(slot(suffix='/1'),art))
            art.ossia['11000101'] = path
            self.assertIsNone(fx.portrait_source(slot(key='11000101'),art))
            result = fx.change(slot(),src,art,dict(theme=w.EXTENDED,safe_visuals=True),None)[0]
            self.assertEqual(len(result),len(src))
            self.assertEqual(w.picture(result).getpixel((60,30)),(0,0,255,255))

    def test_event_and_wardrobe_alpha(self):
        for name,size in [('activityHub/background/1.png',(60,60)),('fashion/13104202.png',(71,84))]:
            src = w.encode(Image.new('RGBA',size,'red'),size=4000)
            img = interface_icons.makeover(src,name)
            self.assertEqual(len(img),len(src))
            self.assertEqual(w.picture(img).getchannel('A').tobytes(),w.picture(src).getchannel('A').tobytes())
            self.assertNotEqual(w.picture(img).tobytes(),w.picture(src).tobytes())
        self.assertEqual(fx.classify(PREFIX+'user/ninja/ninjaBigImg/H120/11002311.png'),('Perfil','11002311'))
        self.assertIsNone(fx.classify(PREFIX+'activityHub/background/1.swf'))
