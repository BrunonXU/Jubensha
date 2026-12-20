"""Custom ink markings for the six folded amulets and the two pages."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
def font(sz,name='STKAITI.TTF'):return ImageFont.truetype('C:/Windows/Fonts/'+name,sz)
def seal(d,x,y,g,s=84):
    r=s//2;d.rectangle((x-r,y-r,x+r,y+r),outline='#6f170f',width=max(2,s//13))
    d.text((x,y),g,font=font(int(s*.85)),anchor='mm',fill='#7f150d',stroke_width=1)
def row(d,x,y,msg,sz,pad,color):
    for j,c in enumerate(msg):d.text((x,y+pad*j),c,anchor='mm',font=font(sz),fill=color,stroke_width=1)
a=Image.new('RGB',(384*6,1024));d=ImageDraw.Draw(a)
for j,g in enumerate('壹贰叁肆伍陆'):
    x=j*384;bg='#deca98' if j!=5 else '#841c14';fg='#301f19' if j!=5 else '#fbe3a5'
    d.rectangle((x,0,x+383,1023),fill=bg)
    for l in [19,31]:
        d.rectangle((x+l,l,x+383-l,1023-l),outline=fg if j==5 else '#7b3522',width=5 if l==19 else 2)
    d.line((x+66,253,x+318,253),fill=fg,width=4)
    d.line((x+66,631,x+318,631),fill=fg,width=3)
    for k in range(5):
        u=x+103+k*45
        d.line([(u,181),(u+23,114),(u+42,181)],fill=fg,width=5)
    d.text((x+192,442),g,font=font(284),anchor='mm',fill=fg,stroke_width=2)
    if j!=5:seal(d,x+190,815,'封',158)
    else:d.text((x+192,792),'封',font=font(155),fill=fg,anchor='mm',stroke_width=1)
a.save(P/'numbers.png')
for ix in (0,1,2):
    page=Image.new('RGB',(960,1280),'#fff8df');d=ImageDraw.Draw(page)
    d.rectangle((59,62,901,1210),outline='#b99c72',width=3)
    d.rectangle((71,74,889,1198),outline='#bb9562',width=1)
    if ix==0:
        row(d,583,205,'昨日非门的最后谜题',92,108,'#281a15')
        row(d,361,343,'雾雨酒馆',53,63,'#4c3827')
        seal(d,361,701,'谜',104)
    if ix==1:
        for x in range(160,840,96):d.line((x,150,x,1118),fill='#ddcdb0',width=2)
        row(d,684,229,'第六颗头颅',86,105,'#30241b')
        row(d,450,453,'轮到你了。',77,105,'#311d15')
        seal(d,223,963,'陆',180)
    if ix==2:
        row(d,504,266,'雾雨酒馆',96,121,'#281a15')
        row(d,365,568,'卷一',49,64,'#463629')
        seal(d,507,866,'封',129)
    page.save(P/(('question','title','leaf')[ix]+'.png'))
