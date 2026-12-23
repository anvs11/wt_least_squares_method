"""Run manually with a local Streamlit server and Playwright installed."""
from pathlib import Path
from playwright.sync_api import sync_playwright

folder = Path("screenshots")
folder.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1420, "height": 1380}, locale="ru-RU")
    page.set_default_timeout(12000)
    page.on("pageerror", lambda exc: print(exc))
    find = page.get_by_text

    def capture(name):
        page.mouse.move(2, 2)
        page.wait_for_timeout(900)
        assert not page.locator('[data-testid="stException"]').count()
        page.screenshot(path=folder / f"{name}.png", full_page=True)

    page.goto("http://127.0.0.1:8501")
    page.locator(".js-plotly-plot").first.wait_for()
    capture("analysis")
    page.locator(".legendtoggle").first.click()
    page.wait_for_timeout(450)
    page.locator(".legendtoggle").first.click()
    page.wait_for_timeout(450)
    page.locator("path.point").first.hover(force=True)
    page.locator(".hoverlayer .hovertext").first.wait_for()
    page.locator('[data-testid="stSelectbox"]').click()
    find("Скважина G", exact=True).last.click()
    find("0.73700619", exact=True).wait_for()
    with page.expect_download() as download:
        find("Скачать Excel").click()
    assert download.value.path().stat().st_size > 5000
    find("Сравнение скважин").first.click()
    find("Сводные показатели").wait_for()
    find("Нагнетательная", exact=True).first.click()
    capture("comparison")
    find("Исходные данные").first.click()
    find("Проверить и применить").wait_for()
    find("Импорт CSV или Excel и шаблон").click()
    capture("data")
    page.locator('input[type="file"]').set_input_files(
        {"name": "well.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
         "buffer": download.value.path().read_bytes()})
    find("Загрузить в редактор").click()
    page.wait_for_timeout(800)
    find("Проверить и применить").click()
    find("Скважин — 1, режимов — 6", exact=False).wait_for()
    find("Анализ скважины").first.click()
    find("0.73700619", exact=True).wait_for()
    find("Методика расчёта").first.click()
    page.locator(".katex").first.wait_for()
    capture("method")
    page.emulate_media(color_scheme="dark")
    page.reload()
    page.locator(".js-plotly-plot").first.wait_for()
    capture("dark")
    with page.expect_download() as png:
        page.locator(".modebar-btn").first.click()
    assert png.value.path().read_bytes().startswith(b"\x89PNG")
    browser.close()
