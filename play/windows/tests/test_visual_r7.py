from collections import Counter
from contextlib import nullcontext
from types import SimpleNamespace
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


    def test_layouts_reads_nested_cache_groups(self):
        root = Path('cache')
        group = {'index':'profile/Cache/index'}
        prefix = PREFIX+'scene/map/10005/'
        rows = [
            (prefix+'MapInfo.map',b'map-info','data_1',0),
            (prefix+'_scene_bg.cfg',b'map-grid','data_1',10),
        ]
        tile = 'ImgItem/'+'a'*32+'.jpg'
        box = (0,0,64,64,64,64)
        with mock.patch.object(panorama,'inputs',return_value=nullcontext(({'profile/Cache/index':None},lambda *_:b''))), \
             mock.patch.object(panorama,'cache_groups',return_value=[group]), \
             mock.patch.object(panorama,'cache_items',return_value=rows), \
             mock.patch.object(panorama,'rectangles',return_value={tile:box}) as rectangles:
            result = panorama.layouts(root,{'10005'})
        self.assertEqual(result,{prefix+tile:box})
        rectangles.assert_called_once_with('10005',b'map-info',b'map-grid')

    def test_hero_art_uses_exact_full_model_from_models_folder(self):
        raw = b'original-battle-model'
        path = Path('Modelos/Luta-10000301.zip')
        frames = {1:b'pose'}
        actions = {'idle':[1]}
        source = (frames,actions)
        pack = SimpleNamespace(costumes={},models={('Luta','10000301'):path})
        with mock.patch.object(fx,'model',return_value=source) as load, \
             mock.patch.object(fx,'sprites',return_value=(frames,actions)):
            result = fx.hero_art(raw,'Luta','10000301',pack,allow_tailoring=False)
        self.assertEqual(result,source)
        load.assert_called_once_with(path,raw)

    def test_safe_battle_theme_does_not_fake_a_full_costume_with_fabric_only(self):
        slot = fx.Slot(PREFIX+'battle/role/left/11007911.swf','Luta','11007911','f_1',0,1,b'')
        pack = SimpleNamespace(costumes={},models={},fabrics={str(int('11007911')%6):Path('cape.png')})
        with mock.patch.object(fx,'winter_media') as winter:
            result = fx.change(slot,b'original',pack,{'safe_visuals':True,'theme':w.EXTENDED},None)
        self.assertIsNone(result)
        winter.actor.assert_not_called()

    def test_missing_full_battle_model_has_distinct_revision(self):
        slot = fx.Slot(PREFIX+'battle/role/left/11007911.swf','Luta','11007911','f_1',0,1,b'')
        pack = SimpleNamespace(costumes={},models={},fabrics={})
        self.assertIn('sem-modelo-completo',fx.revision('R7',slot,pack))


    def test_automatic_uses_models_folder_for_non_protagonist_battle_actor(self):
        key = '11012345'
        slot = fx.Slot(PREFIX+'battle/role/left/'+key+'.swf','Luta',key,'f_1',0,1,b'')
        path = Path('Modelos/Luta-'+key+'.zip')
        pack = SimpleNamespace(costumes={},models={('Luta',key):path},fabrics={})
        original_frames = {1:b'original-pose'}
        donor_frames = {1:b'complete-costume-pose'}
        actions = {'idle':[1]}
        with mock.patch.object(fx,'model',return_value=(donor_frames,actions)) as load, \
             mock.patch.object(fx,'sprites',return_value=(original_frames,actions)), \
             mock.patch.object(fx.outfit,'full_swap',return_value=(b'updated',1,1)) as swap:
            result = fx.change(slot,b'original',pack,{'safe_visuals':True,'theme':w.EXTENDED},None)
        self.assertEqual(result,(b'updated',1,1))
        load.assert_called_once_with(path,b'original')
        swap.assert_called_once()
