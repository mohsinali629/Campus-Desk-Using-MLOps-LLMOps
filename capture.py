"""Optional browser captures of the exact reports from the last run."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
from html import escape

root = Path("reports")
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"), args=["--disable-gpu"])
    page = browser.new_page(viewport={"width":1040,"height":500})
    for name, files in {"release":["gate.txt","comparison.json"],"operations":["monitoring.json","recovery.json"]}.items():
        page.set_content("""<style>body{background:#102334;color:#edf4fa;margin:40px;font:16px Arial}
        h2{color:#5de5c4}pre{font:16px/1.4 monospace;background:#193348;padding:20px}</style>
        <h1>Campus Desk / """ + name + "</h1>" + "".join(
            f"<h2>{f}</h2><pre>{escape((root/f).read_text())}</pre>" for f in files))
        page.screenshot(path=str(root/(name+".png")), full_page=True)
    browser.close()
