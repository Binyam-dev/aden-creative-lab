"""Optional browser smoke test: pip install playwright; install Chromium or set CHROMIUM_PATH."""
import threading,os
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import studio,ai
from test_ai import spec,response
real=ai.generate
server=ThreadingHTTPServer(('127.0.0.1',0),studio.Handler)
t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
try:
 with patch('ai.generate',side_effect=lambda p,c:real(p,c,lambda _:response(spec()))),sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox']); page=browser.new_page(accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_port}');page.wait_for_function("document.querySelector('#status').textContent.includes('Model generated')")
  page.locator('#prompt').fill('Create a bilingual house vocabulary board');page.locator('#ai').click();page.wait_for_function("document.querySelector('#status').textContent.includes('Ollama:')")
  assert page.locator('#text').input_value()=='ቤት|HOUSE';assert 'Geometry checks passed' in page.locator('#validation').inner_text()
  for button,extension in [('stl','stl'),('mf','3mf')]:
   with page.expect_download() as info:page.locator('#'+button).click()
   assert info.value.suggested_filename.endswith('.'+extension)
  page.locator('#template').select_option('math');page.wait_for_function("document.querySelector('#status').textContent.includes('Model generated')");assert page.locator('#text').input_value()=='3+2'
  assert not errors,errors
  browser.close();print('Browser smoke test passed: initial preview, mocked AI, form population, both exports, manual template switch.')
finally:server.shutdown();server.server_close();t.join()
