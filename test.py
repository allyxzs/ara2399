from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from io import BytesIO
import sys
ROOT = Path(__file__).parent
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={"width":320,"height":720})
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto((ROOT/"index.html").resolve().as_uri())
    initial=page.locator("#name").inner_text()
    for i,locale in enumerate(["en","pt-BR","es"]):
        page.select_option("#language",str(i))
        assert page.locator("html").get_attribute("lang")==locale
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#workspace").inner_text().strip()
        if i: assert page.locator("#desc").inner_text()
        page.reload()
        assert page.locator("#language").input_value()==str(i)
    page.select_option("#language","0")
    page.set_viewport_size({"width":900,"height":650})
    mode=page.evaluate("DATA.mode")
    frames=[]
    def frame():
        frames.append(Image.open(BytesIO(page.screenshot())).convert("RGB"))
    frame()
    if mode==0:
        page.locator("input[type=checkbox]").first.check()
        assert "1/3" in page.locator("#workspace").inner_text()
        page.reload()
        assert page.locator("input[type=checkbox]").first.is_checked()
    elif mode==1:
        page.locator("#workspace input").fill("ZZZ")
        assert "No results" in page.locator("#workspace").inner_text()
    elif mode==2:
        page.locator("#notes").fill("Field observation")
        page.reload()
        assert page.locator("#notes").input_value()=="Field observation"
    elif mode==3:
        page.get_by_role("button",name="Next").click()
        assert "2/3" in page.locator("#workspace").inner_text()
    elif mode==4:
        page.locator(".answer").nth(1 if page.evaluate("DATA.id%2===0") else 0).click()
        assert "Correct!" in page.locator("[role=status]").inner_text()
    elif mode==5:
        page.locator("#workspace input").fill("2300")
        assert page.locator(".catalog a").count()==1
    frame()
    page.select_option("#language","1")
    frame()
    assert not errors, errors
    if "--capture" in sys.argv:
        frames[0].save(ROOT/"assets/screen.png")
        frames=[f.resize((675,488)).convert("P",palette=Image.Palette.ADAPTIVE,colors=96) for f in frames]
        frames[0].save(ROOT/"assets/demo.gif",save_all=True,append_images=frames[1:],duration=1100,loop=0,optimize=True)
        for name in ["README.md","README.pt-BR.md","README.es.md"]:
            path=ROOT/name
            content=path.read_text()
            marker="<!-- real-demo -->"
            if marker in content:
                path.write_text(content.replace(marker, "![Screenshot](assets/screen.png)\n\n![Demo](assets/demo.gif)"))
    browser.close()
