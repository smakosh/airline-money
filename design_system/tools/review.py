import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
report = ROOT / "output/report.html"
data = json.loads((ROOT / "output/results.json").read_text())
shots = ROOT / "output/screens"
shots.mkdir(exist_ok=True)
events = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    preview = browser.new_page(
        viewport={"width": 1200, "height": 630}, color_scheme="light"
    )
    preview.goto((ROOT / "index.html").as_uri())
    preview.add_style_tag(
        content="""
        nav,section,footer{display:none}
        .top{padding:80px 0}
        h1{font-size:64px}
        .top p{font-size:20px}
        .summary>div{padding-top:38px}
        .summary strong{font-size:44px}
        .summary b{font-size:18px}
    """
    )
    assert preview.locator("#summary").bounding_box()["y"] < 480
    preview.screenshot(path=ROOT / "output/preview.png")
    preview.close()
    for mode in ("light", "dark"):
        for width in (320, 390, 768, 1440, 3440):
            p = browser.new_page(
                viewport={"width": width, "height": 1000}, color_scheme=mode
            )
            p.on("pageerror", lambda error: events.append(str(error)))
            p.goto(report.as_uri())
            assert not events, events
            assert p.locator(".pair").count() == 7
            assert "484,833" in p.inner_text("#summary")

            def check(p=p, width=width, mode=mode):
                overflow = p.evaluate(
                    """()=>Array.from(document.querySelectorAll('body, section, div, td, th, table, a, strong, h1, h2, h3, span, button, select')).filter(x=>x.offsetWidth>0&&x.getBoundingClientRect().width>0&&(x.getBoundingClientRect().right>innerWidth+1||x.getBoundingClientRect().left< -1||x.scrollWidth>x.clientWidth+2&&x.clientWidth>0&&x.tagName!=='SELECT'&&!x.matches('.track'))).map(e=>[e.tagName,e.id,e.className,e.innerText.slice(0,40),e.scrollWidth-e.clientWidth])"""
                )
                assert not overflow, (width, mode, overflow[:5])

            check()
            if width in (390, 1440, 3440):
                p.screenshot(path=shots / f"{width}-{mode}.png", full_page=True)
            for k in p.locator("#metric option").evaluate_all(
                "opts=>opts.map(o=>o.value)"
            ):
                p.select_option("#metric", k)
                values = p.locator("#compare tbody tr").all_inner_texts()
                for row, item in zip(values, data["panel"].values(), strict=True):
                    v = item["models"]["model"][k]
                    formatted = f"{v:,.3f}" if k == "eps" else f"{v:,.1f}"
                    assert formatted in row.replace("−", "-"), (width, k, v, row)
                check()
            for q, row in data["panel"].items():
                p.select_option("#q", q)
                assert f"{row['units']['total']:,}" in p.inner_text("#detail")
                p.locator("#detail summary").click()
                assert p.locator("#detail a").count() == 5 + len(row["oil"])
                assert row["timing"]["analysts"] in p.locator("#detail a").evaluate_all(
                    "a=>a.map(x=>x.href)"
                )
                check()
            p.locator("details").evaluate_all("xs=>xs.forEach(x=>x.open=true)")
            assert p.locator("#offer tbody tr").count() == 14
            check()
            assert "NaN" not in p.inner_text(
                "body"
            ) and "undefined" not in p.inner_text("body")
            print(mode, width, "all 8 metrics, 7 periods and source panels OK")
            p.close()
    browser.close()
assert not events, events
