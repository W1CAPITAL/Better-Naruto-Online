"""Exercise the local ZIP index on real and synthetic exports without extracting SWFs."""
import io,os,sys,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

def fixture(path):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w')as z:
        z.writestr('resources/'+path, b'not a swf')
    return dict(name='sample.zip',mimeType='application/zip',buffer=buf.getvalue())

with sync_playwright()as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    page=b.new_page(viewport={'width':390,'height':844})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(4000)
    page.goto(Path(sys.argv[1]).resolve().as_uri())
    page.wait_for_selector('.line')
    print(page.inner_text('#msg'),page.inner_text('#stats'),flush=True)
    assert page.locator('#unit option').count()==628
    assert page.locator('#unit').input_value()=='10000101'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for k in ('10000101','10000201','10000301','10000401','10000501','11000101','11000201','11000301','11011721','11000281','11012141'):
        page.select_option('#unit',k)
        print(k,page.inner_text('#stats'),page.locator('#list b').nth(1).inner_text(),flush=True)
    page.select_option('#unit','10000101')
    page.fill('#q','Tubarão')
    assert 'GUIJIAOdjd.swf' in page.inner_text('#list')
    page.set_input_files('#file',str(Path(sys.argv[2]).resolve()))
    page.wait_for_selector('#reset')
    assert page.locator('#list .new').count()==0
    page.set_input_files('#file',fixture('PT_NarutoAlpha9.30Build301/assets/battle/effect/GUIJIAOdjd.swf'))
    page.wait_for_selector('#list .new')
    page.select_option('#state','new')
    with page.expect_download() as info:
        page.click('#csv')
    assert b'GUIJIAOdjd.swf' in Path(info.value.path()).read_bytes()
    alt=fixture('EN_NarutoAlpha9.30Build301/assets/battle/effect/GUIJIAOdjd.swf')
    pt=fixture('PT_NarutoAlpha9.30Build301/assets/battle/effect/GUIJIAOdjd.swf')
    page.set_input_files('#file',alt)
    page.wait_for_selector('#list .candidate')
    assert page.inner_text('#stats').startswith('0 de ')
    page.set_input_files('#file',[pt,alt,pt])
    page.wait_for_selector('#list .new')
    assert page.inner_text('#stats').startswith('1 de ')
    assert page.locator('#list .candidate').count()==0
    assert page.inner_text('#list .line:has(.new)').count('EN_NarutoAlpha')==1
    page.set_input_files('#file',fixture('EN_NarutoAlpha9.30Build301/assets/battle/effect/../ab.swf'))
    page.wait_for_selector('#reset',state='hidden')
    assert 'não contém' in page.inner_text('#msg')
    page.set_input_files('#file',dict(name='bad.zip',mimeType='application/zip',buffer=b'wrong'))
    page.wait_for_function("document.querySelector('#msg').textContent.includes('válido')")
    page.fill('#q','')
    page.select_option('#unit','0')
    page.fill('#q','21006577')
    assert 'PeienTD_dibaotianxing.flv' in page.inner_text('#list')
    page.set_viewport_size({'width':1366,'height':768})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('OK',flush=True)
    b.close()
