import os, asyncio
from flask import Flask, request, jsonify
from telegram import Update
from bot import build_application
app=Flask(__name__)
def run(c): return asyncio.run(c)
async def process(data):
    a=build_application(); await a.initialize()
    try: await a.process_update(Update.de_json(data,a.bot))
    finally: await a.shutdown()
@app.get('/')
def home(): return jsonify(ok=True,service='SHAXZOD CINEMA')
@app.get('/api/setup')
def setup():
    token=os.getenv('BOT_TOKEN',''); secret=os.getenv('WEBHOOK_SECRET',''); url=request.host_url.rstrip('/')+'/api/webhook'
    if not token: return jsonify(ok=False,error='BOT_TOKEN topilmadi'),500
    async def x():
        from telegram import Bot
        b=Bot(token)
        kw={'url':url}
        if secret: kw['secret_token']=secret
        return await b.set_webhook(**kw)
    try: run(x()); return jsonify(ok=True,webhook=url)
    except Exception as e: return jsonify(ok=False,error=str(e)),500
@app.post('/api/webhook')
def webhook():
    secret=os.getenv('WEBHOOK_SECRET','')
    if secret and request.headers.get('X-Telegram-Bot-Api-Secret-Token')!=secret: return jsonify(ok=False,error='Unauthorized'),401
    try: run(process(request.get_json(force=True))); return 'OK',200
    except Exception as e: print('WEBHOOK ERROR:',repr(e)); return jsonify(ok=False,error=str(e)),500
