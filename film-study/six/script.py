from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from pathlib import Path
P=Path(__file__).resolve().parent
lines=[(.65,2.99,'雾雨酒馆　二楼'),(3.76,7.55,'我数了两遍。桌上只有五颗头颅。'),(11.43,13.72,'我等着第六颗开口。'),(17.86,19.66,'……到我了。')]
@lru_cache(maxsize=6)
def overlay(ix):
    im=Image.new('RGBA',(1280,720));d=ImageDraw.Draw(im)
    tx=lines[ix][-1]
    if ix==0:
        f=ImageFont.truetype('C:/Windows/Fonts/STSONG.TTF',32)
        for j,c in enumerate('雾雨酒馆'):
            d.text((1183,247+j*40),c,font=f,anchor='mm',fill='#eee1c3',stroke_width=1,stroke_fill=(12,14,15,185))
        d.rectangle((1167,412,1198,474),fill=(123,27,17,232))
        for j,c in enumerate('二楼'):
            d.text((1183,428+j*29),c,font=ImageFont.truetype('C:/Windows/Fonts/STKAITI.TTF',25),anchor='mm',fill='#eadabd')
    else:
        f=ImageFont.truetype('C:/Windows/Fonts/STSONG.TTF',36)
        pos=(278,529) if ix==3 else (649,637)
        d.text(pos,tx,font=f,anchor='mm',fill='#efe7ce',stroke_width=3,stroke_fill=(8,10,11,182))
        d.text(pos,tx,font=f,anchor='mm',fill='#efe7ce',stroke_width=1,stroke_fill=(237,224,198,174))
    return im.tobytes()
def caption(t):
    for i,(a,b,txt) in enumerate(lines):
        if a<t<b:
            u=min(1.,(t-a)*4.,(b-t)*4.)
            return i,u*u*(3-2*u)
    return -1,0.
