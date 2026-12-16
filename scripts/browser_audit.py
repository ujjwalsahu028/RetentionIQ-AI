"""Local browser validation on Edge or Chromium. Run from the repository root."""
import argparse
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(port,channel):
    folder = Path("data/browser_audit")
    folder.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel,headless=True)
        page = browser.new_page(viewport={"width":1366,"height":920})
        page.set_default_timeout(90000)
        start = time.perf_counter()
        page.goto(f"http://127.0.0.1:{port}")
        page.locator(".iqcell").first.wait_for()
        print("startup",round(time.perf_counter()-start,2),flush=True)
        buttons = page.locator('[data-testid="stSidebar"] [role=radiogroup] label')
        assert buttons.count()==11
        for i in range(11):
            start=time.perf_counter()
            name=buttons.nth(i).inner_text().strip()
            buttons.nth(i).click()
            page.get_by_role("heading",name=name,exact=True).first.wait_for()
            expected = ["Executive summary","Monthly activity in minutes","Compare churn by",
                        "Segment comparison","Verify December scores","All contributions",
                        "Revenue exposure","Average per customer by region","Recommended priorities",
                        "Test evaluation","Reading the numbers"][i]
            page.get_by_text(expected,exact=False).last.or_(page.get_by_text(
                "This view cannot be verified",exact=False)).or_(page.locator('[data-testid="stException"]')).first.wait_for()
            assert not page.locator('[data-testid="stException"]').count(), name
            assert not page.get_by_text("This view cannot be verified",exact=False).count(), name
            if i==4:
                page.get_by_text("Verify December scores",exact=False).last.click()
                page.get_by_text("predictions matched",exact=False).wait_for()
            page.wait_for_timeout(600)
            print(i,name,round(time.perf_counter()-start,2),flush=True)
            downloads = page.locator('[data-testid="stDownloadButton"] button').all()
            assert len(downloads)==[1,0,1,1,1,0,1,0,2,6,0][i], name
            for button in downloads:
                with page.expect_download() as event:
                    button.click()
                file=event.value
                assert file.path().stat().st_size>10
                print(file.suggested_filename,flush=True)
            for width in (1366,390):
                page.set_viewport_size({"width":width,"height":920})
                page.locator('[data-testid="stMain"]').evaluate("el=>el.scrollTop=0")
                page.wait_for_timeout(650)
                info=page.evaluate("""() => ({
                    overflow:document.documentElement.scrollWidth>innerWidth,
                    clips:[...document.querySelectorAll('.iqcell strong,.iqcell')].filter(x=>x.scrollWidth>x.clientWidth+1).length,
                    charts:[...document.querySelectorAll('.js-plotly-plot')].map(e=>e.clientWidth),
                    tables:document.querySelectorAll('[data-testid=stDataFrame]').length
                })""")
                print(width,info,flush=True)
                page.screenshot(path=folder/f"page{i}-{width}.png")
                assert not info["overflow"] and not info["clips"]
                assert len(info["charts"])==[5,1,3,1,1,2,4,2,1,0,0][i]
                assert all(w>150 for w in info["charts"])
            page.set_viewport_size({"width":1366,"height":920})
            page.wait_for_timeout(650)
            if i<10 and not buttons.first.is_visible():
                page.locator('[data-testid="stExpandSidebarButton"] button').first.click()
        browser.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8501)
    parser.add_argument("--channel",choices=["msedge","chrome","chromium"],default="msedge")
    args=parser.parse_args()
    check(args.port,args.channel)
