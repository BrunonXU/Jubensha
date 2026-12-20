"""Typeset original props as ink masks. The glyphs are in the texture of each turning sheet."""
from PIL import Image, ImageFont,ImageDraw
from pathlib import Path
P=Path(__file__).resolve().parent
def font(n,face='simsun.ttc'):
    return ImageFont.truetype('C:/Windows/Fonts/'+face,n)
for title in ['title','form','seal','leaf']:
    im=Image.new('RGB',(768,1024),(255,251,241));d=ImageDraw.Draw(im)
    if title=='title':
        for i,c in enumerate('昨日非门的最后谜题'):d.text((451,196+i*68),c,anchor='mm',fill='#2e2117',font=font(61,'STSONG.TTF'),stroke_width=1)
        d.line((563,114,563,891),fill='#9a7e5f',width=2)
        for i,c in enumerate('雾雨酒馆'):d.text((600,147+i*39),c,anchor='mm',fill='#604534',font=font(32,'STSONG.TTF'))
        d.rectangle((201,750,265,826),outline='#91352b',width=6)
        d.text((232,788),'谜',anchor='mm',fill='#91352b',font=font(53,'STKAITI.TTF'))
    if title=='leaf':
        for j in range(9):
            x=233+48*j
            d.line((x,120,x,890),fill='#d5c5ac',width=1)
        for i,c in enumerate('第 三 席'):d.text((544,185+52*i),c,anchor='mm',fill='#46312a',font=font(43))
    if title=='form':
        d.rectangle((45,51,723,972),outline='#756447',width=2)
        d.rectangle((52,58,716,965),outline='#755744',width=1)
        d.text((384,135),'売 買 契 約 書',anchor='mm',fill='#252226',font=font(49))
        for k in range(8):
            y=220+k*58
            d.line((104,y+29,676,y+29),fill='#847c67',width=1)
        for i,(label,s) in enumerate((('物 件','蓟 棂 庄'),('所 在','京 都 府'),('契約人','花'))):
            d.text((118,214+58*i),label,fill='#514337',anchor='lm',font=font(26))
            d.text((335,214+58*i),s,fill='#382a21',anchor='lm',font=font(32,'STKAITI.TTF'))
        d.text((116,716),'契 約 解 除',fill='#452f29',font=font(41))
        d.text((325,851),'花',fill='#201712',font=font(80,'STKAITI.TTF'))
        d.line((104,930,672,930),fill='#846146',width=1)
    if title=='seal':
        d.ellipse((462,730,616,884),outline='#9b2414',width=10)
        d.text((539,807),'花',anchor='mm',font=font(114,'STKAITI.TTF'),fill='#991e12',stroke_width=2)
    im.save(P/(title+'.png'))
