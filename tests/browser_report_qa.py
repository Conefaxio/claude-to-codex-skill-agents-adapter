from pathlib import Path
import sys, contextlib, io
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
output=sys.argv[1] if len(sys.argv)>1 else None
sys.path.insert(0,str(root/'tests'))
from test_workflow import Flow
from render_report import render
import adapter
flow=Flow();flow.setUp()
try:
 sha=flow.prepare()
 with contextlib.redirect_stdout(io.StringIO()):
  import workflow
  workflow.apply(flow.work,sha)
  workflow.rollback(flow.work,sha)
 blocked=flow.root/'blocked';blocked.mkdir()
 (blocked/'blocked.json').write_bytes(adapter.encoded({'reason':'Unsupported hook','action':'No installation'}))
 render(blocked,blocked/'report.html')
 cases=[
  (root/'examples/report-preview.html','Approve',True),
  (flow.work/'report.html','Approve',False),
  (flow.work/'report-implementation.html','Native QA',True),
  (flow.work/'report-rollback.html','Install',True),
  (blocked/'report.html','Analyze',True)]
 with sync_playwright() as p:
  browser=p.chromium.launch()
  for width in [1440,390,320]:
   context=browser.new_context(viewport={'width':width,'height':900},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
   for index,(path,current,disabled) in enumerate(cases):
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(path.as_uri());page.wait_for_selector('.station')
    assert page.locator('.station').count()==6
    assert page.locator('[aria-current="step"] strong').inner_text()==current
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth'),(width,index,page.evaluate('document.documentElement.scrollWidth'))
    assert page.locator('#copy-approval').is_disabled()==disabled
    if index==4: assert page.locator('#copy-approval').is_hidden()
    if index==1:
     page.locator('#copy-approval').click()
     expect(page.locator('#notice')).to_contain_text('Approval request copied')
     assert sha in page.evaluate('navigator.clipboard.readText()')
    page.locator('.station').nth(0).click()
    assert page.locator('[aria-pressed="true"] strong').inner_text()=='Analyze'
    assert page.locator('[aria-current="step"] strong').inner_text()==current
    assert not errors,errors
    if index==0 and width in [1440,390]:
     page.locator('.station').nth(1).click()
     if output: page.screenshot(path=str(Path(output)/f'cca-glass-{width}.png'),full_page=True)
    print('PASS',width,path.name,current)
    page.close()
   context.close()
  browser.close()
finally:flow.tearDown()
