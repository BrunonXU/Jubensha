"""Offline editorial cut. Source shots are existing boards and the two approved animatic tests.
No new scene rendering. Each clip starts at the indicated time and ends at the start of the next clip.
"""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent;W=P/'work';ROOT=P.parent
FPS=24;END=108;WIDTH=1600;HEIGHT=900
# The figures in stills are fields of view and optical axis offsets. Positions use board-local UV.
# name of each still is the board and cell (1..4 reading order).
full=(1.02,.5,.5)
cuts=[
 (0.,'11',(1.035,.505,.50),(1.14,.542,.487),0),
 (4.5,'12',(1.04,.5,.51),(1.146,.50,.538),.5),
 (8.5,'13',(1.109,.546,.486),(1.405,.624,.504),.29),
 (12.,'14',(1.044,.507,.506),(1.234,.573,.554),.55),
 (15.25,'22',(1.18,.477,.532),(1.12,.475,.528),.125),
 (16.625,'24',(1.185,.55,.475),(1.23,.565,.502),.16),
 (18.75,'33',(1.385,.413,.51),(1.109,.479,.492),.46),
 (21.75,'yard',.64,1.,.36),
 (32.25,'34',(1.134,.46,.523),(1.058,.494,.49),1.24),
 (36.75,'51',(1.064,.485,.513),(1.183,.52,.557),.34),
 (41.,'52',(1.108,.48,.49),(1.221,.475,.542),.16),
 (44.75,'41',(1.156,.457,.489),(1.064,.49,.493),.87),
 (48.5,'42',(1.079,.524,.483),(1.24,.529,.581),.59),
 (52.,'tea',0.,1.,.32),
 (68.,'53',(1.063,.506,.49),(1.165,.466,.516),.52),
 (72.25,'54',(1.068,.498,.51),(1.213,.535,.487),.38),
 (77.625,'43',(1.437,.365,.574),(1.28,.416,.527),.78),
 (81.,'34',(1.22,.42,.575),(1.47,.357,.633),.85),
 (84.25,'41',(1.47,.357,.633),(1.56,.338,.653),1.3),
 (88.,'44',(1.125,.50,.541),(1.036,.51,.50),.5),
 (94.625,'yard',10.32,1.,.72),
 (100.,'12',(1.175,.5,.537),(1.024,.5,.502),.83)
]
# "baked" means the subtitle is already in the source test. It is also included in the accessible SRT.
words=[
 (.91,3.96,'一九九八年　京都','date'),
 (4.93,8.14,'我们六个人，都已经死了。','normal'),
 (8.95,11.94,'可谁也不记得自己是谁。','normal'),
 (12.17,15.14,'第三席，你还记得什么？','normal'),
 (18.93,21.72,'这座房子，我认得。','normal'),
 (22.26,26.17,'我写“园”字，总把外框留到最后。','normal'),
 (28.22,31.9,'黑漆底下，原来是红的。','normal'),
 (32.73,36.48,'我和母亲，已经走散二十多年了。','normal'),
 (37.06,40.71,'房子要卖了。只有花小姐能撤约。','normal'),
 (41.18,44.55,'花死后，我换上了她的脸，撤了约。','normal'),
 (45.01,48.44,'只要家还在，母亲就找得到我。','normal'),
 (49.13,51.84,'那天，来了位避雨的客人。','normal'),
 (59.04,60.89,'耽误你了。','baked'),
 (61.55,64.12,'没事，我也在等人。','baked'),
 (71.48,74.72,'客人，您的伞。','normal'),
 (89.33,92.22,'那是我最后一次见到母亲。','normal'),
 (92.53,94.98,'第二天，我死了。','normal'),
 (96.01,99.92,'后来，换母亲在这里等我。','normal'),
 (100.62,102.78,'第三席　渡边琉璃','credit'),
 (103.03,107.55,'留门　头颅们的失眠夜','title')
]
def srtstamp(x):
    n=round(x*1000)
    return '%02d:%02d:%02d,%03d'%(n//3600000,n//60000%60,n//1000%60,n%1000)
def export():
    tr=''
    for i,(a,b,line,kind) in enumerate(words):
        tr+='%d\n%s --> %s\n%s\n\n'%(i+1,srtstamp(a),srtstamp(b),line)
    (P/'留门-完整粗剪.srt').write_text(tr,encoding='utf-8-sig')
    (W/'timeline.json').write_text(json.dumps({'fps':FPS,'seconds':END,'shots':cuts,'cues':words},ensure_ascii=False,indent=1),encoding='utf-8')
if __name__=='__main__':export()
