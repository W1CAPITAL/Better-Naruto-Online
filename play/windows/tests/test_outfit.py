from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from PIL import Image
from bno import wardrobe, outfit, cosmetics, resources, cache_export
from test_motion import sample
from test_cache_export import example, HOST
import zipfile


class OutfitTest(TestCase):
    def test_missing_or_still_donor_rejected(self):
        raw = sample()
        frames, actions = wardrobe.sprites(raw)
        for incomplete in ({}, {'C_idle':[8]}, {'C_idle':[8,8]}):
            with self.assertRaises(ValueError):
                outfit.full_swap(raw, (frames,incomplete))
        with self.assertRaises(ValueError):
            outfit.full_swap(raw, ({8:wardrobe.encode(Image.new('RGBA',(45,65))),2:frames[2]},actions))

    def test_legacy_swap_no_idle_fallback(self):
        raw = sample()
        frames, _ = wardrobe.sprites(raw)
        result, n, _ = outfit.full_swap(raw,(frames,{'C_idle':[2,8]}))
        self.assertEqual(n,2)
        self.assertEqual(wardrobe.sprites(result)[0],{2:frames[8],8:frames[2]})
        self.assertTrue(cosmetics.unchanged_logic(raw,result))

    def test_timeline_and_shadow(self):
        raw = sample()
        shadow = sample(b'<layer><frame index="0" length="7"><element assetId="52" extname="shadow"/></frame></layer>')
        self.assertEqual(outfit.matching_poses(raw,shadow),{8:8,2:2})
        self.assertEqual(outfit.exclusive_tags(shadow,'C_idle',{52:1}),{8:1})
        longer = sample(b'<layer><frame index="3" length="8"><element assetId="52"/></frame></layer>')
        with self.assertRaises(ValueError):
            outfit.matching_poses(raw,longer)

    def test_overlap_with_another_skill(self):
        raw = sample(b'</action><action name="other"><layer><frame index="0"><element assetId="52"/></frame></layer>')
        with self.assertRaises(ValueError):
            outfit.exclusive_tags(raw,'C_idle',{52:'blue'})
        self.assertEqual(outfit.exclusive_tags(raw,'C_idle',{53:'green'}),{2:'green'})
        with self.assertRaises(ValueError):
            outfit.bind({52:1},52,2)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_recover_previous_auto_only(self, idle):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=sample()
            example(root,body=raw,url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/role/left/10000101.swf')
            folder, slots=cosmetics.scan(root)[0]
            def go(version):
                rows=cosmetics.scan(root)[0][1]
                return cosmetics.apply(folder,rows,root/'cache.db',cosmetics.Pack(root),
                                       {'automatic':version,'theme':1})[0]
            changed=wardrobe.paint(raw,1)[0]
            with mock.patch.object(cosmetics,'change',return_value=(changed,1,1)):
                self.assertEqual(go('old')['Total'],1)
            self.assertNotEqual((folder/'f_000007').read_bytes(),raw)
            with mock.patch.object(cosmetics,'change',side_effect=ValueError('mixed')):
                self.assertEqual(go('new')['Total'],1)
            self.assertEqual((folder/'f_000007').read_bytes(),raw)
            with mock.patch.object(cosmetics,'change',return_value=(changed,1,1)):
                self.assertEqual(go('new')['Total'],1)

    def test_focus_export(self):
        index=resources.catalog(Path(__file__).resolve().parents[1]/'assets/catalog.tsv.gz')
        inv=resources.Inventory(index)
        keys=[k for k,*_ in inv.matches(mode='Prioridade BR')]
        self.assertEqual(len(keys),88)
        self.assertEqual(sum(index[k] for k in keys),20646528)
        self.assertTrue(all(k.startswith('PT_') for k in keys))
        inv.found[keys[0]]=('Recebido',100)
        self.assertFalse(list(inv.matches(mode='Coletados BR')))
        with TemporaryDirectory() as tmp:
            archive=Path(tmp)/'items.zip'
            with zipfile.ZipFile(archive,'w') as z:
                z.writestr(keys[0],b'local')
                z.writestr('other',b'ignored')
            inv=resources.Inventory(index).read(archive)
            self.assertEqual([x[0] for x in inv.matches(mode='Coletados BR')],keys[:1])
            self.assertEqual(cache_export.export_zip(inv,Path(tmp)/'actual.zip',mode='Prioridade BR'),(1,0))

    def test_art_bound_to_events(self):
        import json
        raw = sample()
        frames, actions = wardrobe.sprites(raw)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'poses.zip'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('timeline.sha256',outfit.signature(raw))
                z.writestr('acoes.json',json.dumps(actions))
                for key, data in frames.items():
                    z.writestr(str(key)+'.png',data)
            self.assertEqual(cosmetics.model(path,raw),(frames,actions))
            changed=sample(b'<layer><frame index="2" event="hit"/></layer>')
            self.assertEqual(wardrobe.sprites(raw),wardrobe.sprites(changed))
            with self.assertRaises(ValueError):
                cosmetics.model(path,changed)
