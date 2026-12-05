"""Optional Chromium test of comment JS in an offline DOM with mocked fetch.
No external navigation, network calls or live BasisCore submission. Requires playwright + Chromium.
Run: python tests/browser_comments_mock.py
"""
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import os,shutil
ROOT=Path(__file__).resolve().parents[1]
code=(ROOT/'tests/fixtures/dev35/expected/product.bc').read_text()
s=BeautifulSoup(code,'html.parser');section=s.select_one('[data-comment-module]')
for b in section.find_all('basis'):b.decompose()
form=section.form;form['action']='https://example.invalid/add-comment.bc';form.find('input',attrs={'name':'usedforid'})['value']='100001';form.find('input',attrs={'name':'captchaid'})['value']='initial-code';form.find('img')['src']='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
script=(ROOT/'assets/comments/basis-comments.js').read_text()
mock=r'''window.mock={posts:[],refreshes:[],status:'not ok'};
window.fetch=async (url,opts={})=>{
 if(String(url).includes('/captcha.bc')){
   const token='mock-'+(mock.refreshes.length+1);mock.refreshes.push(token);
   return new Response('<img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"><input type="hidden" name="captchaid" value="'+token+'">');
 }
 if(String(url).includes('/add-comment.bc')){
   mock.posts.push(Object.fromEntries(opts.body.entries()));
   if(mock.status==='http-error')return new Response('error',{status:500});
   if(mock.status==='unknown')return new Response('<p>Unknown response</p>');
   return new Response('<p data-comment-status="'+mock.status+'">mock</p>');
 }
 throw Error('Unexpected mocked URL');
};'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox']);page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content('<!doctype html><html><body>'+str(section)+'<script>'+mock+'</script><script>'+script+'</script></body></html>');page.click('button.refresh');page.wait_for_function("document.querySelector('[name=captchaid]').value==='mock-1'",timeout=5000)
    page.click('button.send');assert page.evaluate('mock.posts.length')==0
    print('PASS 1 — refresh obtains a new token; empty required form does not submit')
    page.fill('#author','Test author');page.fill('#message','Test comment');page.fill('#security-code','0012');page.click('button.send');page.wait_for_function("document.querySelector('[name=captchaid]').value==='mock-2'",timeout=5000)
    assert page.evaluate('mock.posts.at(-1)')=={'name':'Test author','userid':'0','mmmm':'20','usedforid':'100001','title':'Test author','comment':'Test comment','captcha':'0012','captchaid':'mock-1'}
    assert page.locator('#author').input_value()=='Test author' and page.locator('#message').input_value()=='Test comment'
    assert page.locator('[data-comment-result]').get_attribute('data-comment-status')=='error'
    print('PASS 2 — not ok preserves input, displays error and refreshes captcha; exact POST fields')
    page.evaluate("mock.status='http-error'");page.fill('#security-code','555');page.click('button.send');page.wait_for_function("document.querySelector('[name=captchaid]').value==='mock-3'",timeout=5000)
    assert page.locator('#message').input_value()=='Test comment';assert page.locator('[data-comment-result]').inner_text()=='Could not submit your comment.'
    print('PASS 3 — HTTP failure is not success and draft remains')
    page.evaluate("mock.status='unknown'");page.fill('#security-code','555');page.click('button.send');page.wait_for_function("document.querySelector('[name=captchaid]').value==='mock-4'",timeout=5000);assert page.locator('[data-comment-result]').get_attribute('data-comment-status')=='error'
    print('PASS 4 — unknown HTTP 200 response is rejected')
    page.evaluate("mock.status='ok'");page.fill('#security-code','999');page.evaluate("const f=document.querySelector('[data-comment-form]'); f.requestSubmit();f.requestSubmit();")
    page.wait_for_function("document.querySelector('[name=captchaid]').value==='mock-5'",timeout=5000)
    assert page.evaluate('mock.posts.length')==4 and page.locator('#author').input_value()=='' and page.locator('#message').input_value()=='' and page.locator('[data-comment-result]').get_attribute('data-comment-status')=='success';assert not errors,errors
    print('PASS 5 — confirmed ok resets form, refreshes captcha, prevents duplicate submission; no page errors')
    browser.close()
