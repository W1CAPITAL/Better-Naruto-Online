"""Exercise the local version index and the bitmap-only archive preview."""
from argparse import ArgumentParser
from io import BytesIO
import os
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def sample_bundle():
    # Deliberately synthetic assets. The audit validates ZIP entry metadata only.
    result=BytesIO()
    with ZipFile(result,"w") as z:
        z.writestr("resources/upstream/cdnnaruto-pt.oasgames.com/Versões/"
                   "PT_NarutoAlpha6.00Build300/assets/battle/video/21001304.f4v",b"x"*522557)
        z.writestr("resources/PT_NarutoAlpha5.40Build307/assets/battle/role/left/10000301.swf",b"old")
        z.writestr("resources/PT_NarutoAlpha8.57Build303/assets/battle/role/left/10000301.swf",b"x"*960577)
        z.writestr("resources/EN_NarutoAlpha8.57Build303/assets/battle/role/left/10000301.swf",b"foreign")
    return dict(name="TESTE-SINTETICO.zip",mimeType="application/zip",buffer=result.getvalue())


def verify(audit,preview):
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1366,"height":800},reduced_motion="reduce",accept_downloads=True)
        errors,external=[],[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith("http") else None)
        page.goto(audit.resolve().as_uri())
        page.fill("#query","10000301.swf")
        assert "Ausente" in page.inner_text("#results")
        page.locator("#files").set_input_files(sample_bundle())
        page.wait_for_function("document.querySelector('#message').textContent.includes('1 ZIPs lidos')")
        assert "Build e tamanho esperados" in page.inner_text("#results")
        page.select_option("#build","PT_NarutoAlpha5.40Build307")
        assert "Outro arquivo PT" in page.inner_text("#results")
        page.select_option("#build","EN_NarutoAlpha8.57Build303")
        assert "Candidato para revisar" in page.inner_text("#results")
        page.select_option("#build","")
        page.select_option("#unit","@all")
        page.fill("#query","21001304.f4v")
        assert "Build e tamanho esperados" in page.inner_text("#results")
        with page.expect_download() as down:
            page.click("#export")
        assert "21001304.f4v" in Path(down.value.path()).read_text(encoding="utf-8-sig")
        page.click("#reset")
        assert "Ausente" in page.inner_text("#results")
        page.fill("#query","heiyan.swf")
        assert "Build e tamanho esperados" in page.inner_text("#results")
        page.set_viewport_size({"width":390,"height":800})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        page.click("text=Abrir prévia das animações")
        assert page.url == preview.resolve().as_uri()
        for index, clips in enumerate((1,42)):
            page.select_option("#item",str(index))
            page.wait_for_function("() => !document.querySelector('#play').disabled")
            assert page.locator("#clip option").count()==clips
            for name in page.locator("#clip option").evaluate_all("els=>els.map(e=>e.value)"):
                page.select_option("#clip",name)
                page.wait_for_function("() => !document.querySelector('#play').disabled")
                page.evaluate("""() => {
                    const slider = document.querySelector('#slider');
                    for(let i=0;i<=Number(slider.max);i++) {
                        slider.value=i;
                        slider.dispatchEvent(new Event('input'));
                    }
                }""")
                assert "24 FPS" in page.inner_text("#frame")
            page.select_option("#clip",("dran","C_idle")[index])
            page.wait_for_function("() => !document.querySelector('#play').disabled")
            page.click("#play")
            page.wait_for_function("() => Number(document.querySelector('#slider').value) > 0")
            page.click("#play")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors and not external,(errors,external)
        browser.close()
    print("PASS • ZIP histórico, F4V, candidatos, CSV, 43 sequências e layout de 390 px")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("audit",type=Path)
    parser.add_argument("preview",type=Path)
    args=parser.parse_args()
    verify(args.audit,args.preview)
