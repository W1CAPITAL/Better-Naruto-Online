"""Only the media associated with a known S1 asset ID can enter the build."""
import re
import struct
from pathlib import Path

MOVIES = {
    1:'SHICANGhuanggaifeimo',2:'DDLc318f',4:'zhishui1',5:'MINGRENjlm',
    6:'JIFENGWOAILUO_shaqiang',7:'LAOZI',8:'shuiyingCP',11:'xiaonan_shizhizhiwu',
    12:'fengyingCP',13:'HAN',14:'fuCP',15:'yuzhiboban_aoyi',18:'erdaidazhao',
    19:'luosha',20:'wujizhuansheng',24:'hanzo',25:'qilin',26:'TUYING',
    27:'YOUyd_start',29:'PEATDdbtx',31:'ZUOZHU_xznh',32:'DAITUbanwdmx',
    33:'XIEdzh',34:'DAHE_shujiejianglin',35:'YUANFEIsgfj',36:'shujiejianglin',
    39:'LUWANyjzs',40:'zjwal01',42:'Yongzhuanggangshou',
}
PORTRAITS = {
    'hengtiao':('battle/role/head_176_68',176,68),
    'jineng':('battle/role/head_45_45',45,45),
    'yuanquan':('battle/role/head_110_100',110,100),
    'juese':('bag/ninja/preview',300,410),
    'zhaomu':('user/ninja/ninjaBigImg',812,583),
}
SOUND = {
    'stage40_base':'CUNZI1','stage04':'CUNZI2','stage08_forrest':'CUNZI3',
    'ST2G_stage29_5hokage':'CUNZI9','ev10':'RENKAO1','ev03':'RENKAO2',
    'ev35':'QIANGZHE2','ST3R_stage38_victor':'JINGJICHANG1',
    'title_mode1_new':'BGM02','title_mode1':'BGM00','ST3R_staff2':'BGM04',
    'ev00':'JIAYUAN1','stage29':'RENJIEDAZHAN1','stage09':'RENZHE1',
    'adv08':'SHIKONGJIAN1','13road':'YOUYANG1','smith':'ZHUZHI1',
}
EXTRA = ('ST3R_btl03','btl06_2','ST2_btl03_NvS_2','ST3R_adv07','ST2G_stage37')

def collect(root,resources):
    root = root.resolve(strict=True)
    assets = {}
    def add(path, name, size=None):
        key='/assets/'+name
        if key not in resources:
            return
        if path.resolve(strict=True)!=path or not path.is_relative_to(root) or not 100<path.stat().st_size<32000000:
            raise ValueError(path)
        with path.open('rb') as stream:
            head=stream.read(24)
        ext=Path(name).suffix
        if ext=='.png':
            valid=head.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II',head[16:24])==size
        elif ext=='.jpg':
            valid=head.startswith(b'\xff\xd8\xff')
        elif ext=='.flv':
            valid=head.startswith(b'FLV\x01')
        elif ext=='.mp3':
            valid=head.startswith(b'ID3') or head[0]==255 and head[1]&224==224
        else:
            valid=False
        if not valid or key in assets:
            raise ValueError(path)
        assets[key]=path

    for i,prefix in enumerate(('shui','huo','feng','lei','tu'),1):
        for suffix,(folder,w,h) in PORTRAITS.items():
            filename=prefix+suffix+'.png'
            if filename=='tuzhaomu.png':
                filename+='.png'
            add(root/'FiveMain'/prefix/filename,f'{folder}/10000{i}01.png',(w,h))
    for path in (root/'FiveMain').rglob('*.jpg'):
        code=path.stem.removesuffix(' (1)')
        if code in ('10050','30013','300312'):
            add(path,f'battle/scene/{code}.jpg')
        if code in ('50000013','50000015','50000022','50000026','50000029','50000030'):
            add(path,f'battle/enchantment/{code}.jpg')
    for path in (root/'Animation effect').glob('*.flv'):
        match=re.match(r'(\d+)',path.name)
        if match and int(match[1]) in MOVIES:
            add(path,'battle/video/'+MOVIES[int(match[1])]+'.flv')
    for cue,file in SOUND.items():
        add(root/'BGM'/(file+'.mp3'),f'sound/scene/SE/{cue}.mp3')
    for i,cue in enumerate(EXTRA,1):
        add(root/'BGM'/'JINGJICHANG'/f'ZiDingYiYinYue ({i}).mp3',f'sound/scene/SE/{cue}.mp3')
    if not assets:
        raise ValueError('Faltam os recursos de Kaguya.')
    return assets
