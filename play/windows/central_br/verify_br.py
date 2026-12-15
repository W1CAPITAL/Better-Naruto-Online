from playwright.sync_api import sync_playwright
from pathlib import Path
import os, sys
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
 for w,h in [(1366,768),(390,844)]:
  page=b.new_page(viewport={'width':w,'height':h})
  err=[]
  page.on('pageerror',lambda e:err.append(str(e)))
  page.set_default_timeout(3500)
  page.goto(Path(sys.argv[1]).resolve().as_uri())
  print('stats',page.locator('#result').inner_text(),err,flush=True)
  assert page.locator('output').first.inner_text()=='13.251'
  page.fill('#days','28')
  assert page.locator('output').first.inner_text()=='12.368'
  page.fill('#hold','40000')
  assert 'comprometida' in page.locator('#result').inner_text()
  page.select_option('#mode','personal')
  page.fill('#days','30')
  assert not page.is_checked('#uon0')
  page.click('summary#desc');page.fill('#server','S728');page.fill('#level','101');page.fill('#day','2026-12-14');page.click('summary#desc')
  for i in range(6):
   page.locator('nav button').nth(i).click()
   if i==1:assert page.locator('.grid article').count()==19
   if i==2:
    print(page.locator('#chain').inner_text(),flush=True)
    assert 'Bisturi de Chakra' in page.locator('#chain').inner_text()
    page.select_option('#unit2','11000281')
    assert 'Takamikazuchi' in page.locator('#app').text_content()
   if i==3:
    page.select_option('#attr','4')
    assert '15 pontos percentuais' in page.locator('#result').inner_text()
   if i==4:
    page.check('#twice')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,i)
  page.reload();page.locator('nav button').nth(4).click()
  assert page.is_checked('#twice')
  assert not err,err
  print(w,'OK',flush=True)
 b.close()
