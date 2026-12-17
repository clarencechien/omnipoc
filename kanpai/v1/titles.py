from PIL import Image, ImageDraw, ImageFont, ImageFilter
F="/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
def card(lines, out, pos="center"):
    W,H=1280,720; im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    big=ImageFont.truetype(F,110); small=ImageFont.truetype(F,38)
    t1,t2=lines; w1=d.textlength(t1,font=big); w2=d.textlength(t2,font=small)
    y=300 if pos=="center" else 520
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    sd.text(((W-w1)/2+4,y+4),t1,font=big,fill=(0,0,0,200)); sd.text(((W-w2)/2+2,y+132),t2,font=small,fill=(0,0,0,200))
    im=Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(im)
    d.text(((W-w1)/2,y),t1,font=big,fill=(255,248,235,255)); d.text(((W-w2)/2,y+128),t2,font=small,fill=(255,230,200,255))
    # red hanko stamp
    sx,sy=int((W+w1)/2)+18,y+8; d.rectangle([sx,sy,sx+70,sy+70],fill=(200,30,30,235))
    st=ImageFont.truetype(F,30); d.text((sx+5,sy+3),"乾",font=st,fill="white"); d.text((sx+36,sy+3),"杯",font=st,fill="white"); d.text((sx+5,sy+35),"四",font=st,fill="white"); d.text((sx+36,sy+35),"十",font=st,fill="white")
    im.save(out)
card(("乾杯クエスト","KANPAI QUEST"),"img/title.png")
card(("また来年","Happy Birthday to me"),"img/end.png",pos="low")
