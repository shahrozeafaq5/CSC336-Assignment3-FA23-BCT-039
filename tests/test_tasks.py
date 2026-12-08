"""Browser tests executed inside the Selenium test container."""
import os
import uuid
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE = os.environ.get("BASE_URL", "http://web:8000")
REPORT = Path(os.environ.get("REPORT_DIR", "/reports"))


@pytest.fixture
def browser(request):
    options = Options()
    options.binary_location = "/usr/bin/chromium"
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1100,850"):
        options.add_argument(arg)
    driver = webdriver.Chrome(service=Service("/usr/bin/chromedriver"),
                              options=options)
    try:
        driver.get(BASE)
        yield driver
    finally:
        REPORT.mkdir(parents=True, exist_ok=True)
        try:
            driver.save_screenshot(str(REPORT / f"{request.node.name}.png"))
        finally:
            driver.quit()


def add_task(driver, title):
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "add").click()
    WebDriverWait(driver, 10).until(EC.text_to_be_present_in_element(
        (By.ID, "status"), "Task added"))
    row = (By.XPATH, f"//li[span[text()='{title}']]")
    return row


def test_add_and_persist(browser):
    title = f"Review notes {uuid.uuid4().hex[:8]}"
    row = add_task(browser, title)
    WebDriverWait(browser, 10).until(EC.visibility_of_element_located(row))
    browser.refresh()
    assert WebDriverWait(browser, 10).until(EC.visibility_of_element_located(row))


def test_delete_task(browser):
    title = f"Temporary task {uuid.uuid4().hex[:8]}"
    row = add_task(browser, title)
    item = WebDriverWait(browser, 10).until(EC.visibility_of_element_located(row))
    item.find_element(By.TAG_NAME, "button").click()
    WebDriverWait(browser, 10).until(EC.text_to_be_present_in_element(
        (By.ID, "status"), "Task removed"))
    browser.refresh()
    # Wait until the refreshed list has finished rendering.
    WebDriverWait(browser, 10).until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, '#tasks[data-loaded="true"]')))
    assert WebDriverWait(browser, 10).until(EC.invisibility_of_element_located(row))
def test_intentional_failure():
    assert False, "Testing failure notification"