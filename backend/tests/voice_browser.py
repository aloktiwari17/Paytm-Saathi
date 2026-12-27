"""Run manually with Playwright, Edge and the compiled frontend on port 8080."""
import base64
import io
import json
import sqlite3
from datetime import datetime, timedelta
import os
import sys
import threading
import time
import wave
from uuid import uuid4

import uvicorn
from playwright.sync_api import sync_playwright

samples = {
    'en': ('English','Continue to Saathi','Speak','Stop and transcribe','Continue','Listen','Confirm simulated submission','Simulate missed deadline','Simulate resolution','Refresh tickets','Resolved','Money was stolen from my account without my permission yesterday Rs 5000'),
    'hinglish': ('Hinglish','Continue to Saathi','Speak','Stop and transcribe','Continue','Listen','Confirm simulated submission','Simulate missed deadline','Simulate resolution','Refresh tickets','Resolved','Kal mere account se paise kat gaye without my permission Rs 5000'),
    'hi': ('हिन्दी','आगे बढ़ें','बोलें','रोकें और लिखें','आगे बढ़ें','सुनें','डेमो शिकायत भेजें','समय सीमा पार करें','समाधान दिखाएँ','टिकट देखें','समाधान हुआ','कल मेरे खाते से पैसे कट गए बिना अनुमति के 5000 रुपये'),
    'mr': ('मराठी','पुढे जा','बोला','थांबा व मजकूर मिळवा','पुढे जा','ऐका','डेमो तक्रार पाठवा','मुदत ओलांडून दाखवा','निराकरण दाखवा','तिकिटे तपासा','निराकरण झाले','काल माझ्या खात्यातून पैसे गेले माझ्या परवानगीशिवाय 5000 रुपये'),
}

def main():
    run_id = uuid4().hex
    os.environ.update(AI_PROVIDER_MODE='mock', SPEECH_PROVIDER_MODE='mock', SARVAM_API_KEY=' ', GROQ_API_KEY=' ',
        DATABASE_URL=f'sqlite:///./.eval-cache/voice-{run_id}.db',
        TEAM_DATABASE_URL=f'sqlite:///./.eval-cache/team-{run_id}.db')
    from app.main import app, sarvam
    audio_calls = []
    durations = []
    async def local(path, **kw):
        payload = kw.get('data') or kw['json']
        locale = payload['language_code']
        assert locale == ('hi-IN' if lang == 'hinglish' else lang+'-IN')
        audio_calls.append((path, lang))
        if path == '/speech-to-text':
            data = kw['files']['file'][1]
            with wave.open(io.BytesIO(data)) as wav:
                assert wav.getframerate() == 16000 and wav.getnchannels() == 1
                assert wav.getnframes() and any(wav.readframes(wav.getnframes()))
                durations.append(wav.getnframes()/wav.getframerate())
            words = samples[lang][-1].split()
            phrase = words[:-2] if len(durations)==1 else words[-4:]
            return dict(transcript=' '.join(phrase), language_code=locale)
        assert path == '/text-to-speech' and payload['text']
        out = io.BytesIO()
        with wave.open(out,'wb') as wav:
            wav.setparams((1,2,16000,0,'NONE','NONE'))
            wav.writeframes(b'\x00\x00'*8000)
        return dict(audios=[base64.b64encode(out.getvalue()).decode()])
    sarvam._post = local
    server = uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18001,log_level='warning'))
    thread = threading.Thread(target=server.run,daemon=True)
    thread.start()
    for _ in range(150):
        if server.started: break
        time.sleep(.1)
    assert server.started
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge',headless=True,args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required'])
        for lang in sys.argv[1:] or samples:
            durations.clear()
            screen = browser.new_context(viewport={'width':390 if lang!='en' else 1280,'height':870},permissions=['microphone'])
            page = screen.new_page()
            page.set_default_timeout(6000)
            page.on('pageerror',lambda err: print('JS',str(err)[:120]))
            page.on('console',lambda msg: print('ERROR',msg.text[:150]) if msg.type=='error' else None)
            page.route('http://127.0.0.1:8000/**',lambda route:route.continue_(url=route.request.url.replace(':8000/',':18001/')))
            page.on('response',lambda r:print(lang,r.status,r.url.split('/api/v1/')[-1]) if '/api/v1/' in r.url else None)
            name,start,speak,stop,send,listen,confirm,advance,resolve,refresh,done,text = samples[lang]
            def click(label):
                print('Click',label)
                target = page.get_by_role('button',name=label,exact=label!=name).last
                for _ in range(5):
                    if target.count(): break
                    page.mouse.move(195 if lang!='en' else 640,620)
                    page.mouse.wheel(0,420)
                    page.wait_for_timeout(350)
                target.click(timeout=2500)
                page.wait_for_timeout(450)
            try:
                page.goto('http://127.0.0.1:8080/',timeout=25000)
                page.locator('flt-semantics-placeholder').evaluate('e=>e.click()',timeout=20000)
                page.wait_for_timeout(2400)
                click(name)
                click(start)
                click(speak)
                click(speak)
                page.wait_for_timeout(32000)
                click(stop)
                page.wait_for_timeout(800)
                click(send)
                click(listen)
                click(confirm)
                click(advance)
                click(resolve)
                click(refresh)
                assert done in page.locator('body').aria_snapshot()
                from app.insurance import IST
                with sqlite3.connect(f'file:.eval-cache/voice-{run_id}.db?mode=ro', uri=True) as db:
                    saved = [json.loads(row[0]) for row in db.execute('SELECT body FROM tickets')]
                ticket, = [d for d in saved if d['language'] == lang]
                created = datetime.fromisoformat(ticket['events'][0]['at']).astimezone(IST)
                assert ticket['date'] == (created.date()-timedelta(days=1)).isoformat()
                assert ticket['amount_paise'] == 500000 and ticket['emergency']
                assert ticket['category'] == 'UNAUTHORIZED_TRANSACTION'
                assert ticket['reference'] in page.locator('body').aria_snapshot()
                assert [e['state'] for e in ticket['events']] == [
                    'review','pending_ack','acknowledged','escalated','resolved']
                assert audio_calls[-3:] == [('/speech-to-text',lang)]*2+[('/text-to-speech',lang)]
                assert len(durations)==2 and max(durations)<=28 and sum(durations)-1>28
                assert ticket['narrative']==text, ticket['narrative']
                print('Clip durations:',durations)
                print(lang,'PASS')
            except Exception as exc:
                print(type(exc).__name__, str(exc)[:200])
                print(page.locator('body').aria_snapshot()[-1100:])
                page.screenshot(path=f'.eval-cache/{lang}-debug.png')
                raise
            finally:
                screen.close()
        browser.close()
    server.should_exit=True
    thread.join(5)

if __name__ == '__main__':
    main()
