"""Local preview checks: Playwright + ASGI TestClient + SQLite (not Selenium)."""
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / 'evidence'
OUT.mkdir(exist_ok=True)
os.environ['LOCAL_SQLITE'] = str(OUT / 'preview.sqlite3')
Path(os.environ['LOCAL_SQLITE']).unlink(missing_ok=True)
from app.main import app  # noqa: E402

client = TestClient(app)
def open_preview(browser):
    page = browser.new_page(viewport={'width': 1100, 'height': 800})

    def local_request(source, path, options):
        response = client.request(options.get('method', 'GET'), path,
                                  content=options.get('body'),
                                  headers={'content-type': 'application/json'})
        return {'status': response.status_code, 'body': response.json()}

    page.expose_binding('localRequest', local_request)
    html = client.get('/').text.replace('<script>', """<script>
      window.fetch = async (path, options = {}) => {
        const reply = await window.localRequest(path, options);
        return {ok: reply.status < 400, status: reply.status,
                json: async () => reply.body};
      };
    </script><script>""", 1)
    page.set_content(html)
    return page


assert client.get('/health').json() == {'status': 'ok', 'database': 'sqlite-local'}
assert client.post('/api/tasks', json={'title': ' '}).status_code == 400
print('PASS: health and blank-task validation (SQLite local backend)')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium',
                                headless=True, args=['--no-sandbox'])
    page = open_preview(browser)
    expect(page.get_by_text('No tasks yet.')).to_be_visible()
    page.screenshot(path=str(OUT / '01_initial.png'))
    for title in ['Review Jenkins notes', 'Prepare Selenium tests']:
        page.locator('#title').fill(title)
        page.locator('#add').click()
        expect(page.locator('#status')).to_have_text('Task added')
        expect(page.get_by_text(title, exact=True)).to_be_visible()
    page.close()
    page = open_preview(browser)
    expect(page.get_by_text('Review Jenkins notes', exact=True)).to_be_visible()
    expect(page.get_by_text('Prepare Selenium tests', exact=True)).to_be_visible()
    assert len(client.get('/api/tasks').json()) == 2
    page.screenshot(path=str(OUT / '02_persisted.png'))
    print('PASS: create two tasks, reopen, verify both persisted')
    page.locator('li').filter(has_text='Prepare Selenium tests').get_by_role('button').click()
    expect(page.locator('#status')).to_have_text('Task removed')
    expect(page.get_by_text('Prepare Selenium tests', exact=True)).to_have_count(0)
    page.close()
    page = open_preview(browser)
    expect(page.get_by_text('Review Jenkins notes', exact=True)).to_be_visible()
    assert [x['title'] for x in client.get('/api/tasks').json()] == ['Review Jenkins notes']
    page.screenshot(path=str(OUT / '03_deleted.png'))
    print('PASS: delete one task, reopen, verify remaining database row')
    browser.close()
print('Local checks complete; Docker, PostgreSQL, Selenium and Jenkins not executed.')
