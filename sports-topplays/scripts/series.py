"""Series motion graphics for PyAV/Pillow video pipelines. No project or file writes."""
import os
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

WIDE, TALL = (1920,1080), (1080,1920)
INK, PAPER, ACCENT = "#061614", "#FFF8E9", "#FF5A24"
FONTS = Path("/System/Library/Fonts")
@lru_cache(None)
def font(size, face="cn"):
    paths = {"cn":"Hiragino Sans GB.ttc","num":"Supplemental/DIN Condensed Bold.ttf",
             "en":"Supplemental/Arial Bold.ttf","it":"Supplemental/Arial Bold Italic.ttf"}
    key = "TOPPLAYS_" + face.upper()
    override = os.getenv(key)
    if override:
        return ImageFont.truetype(override, size, index=int(os.getenv(key+"_INDEX", "0")))
    windows = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"
    win = {"cn":"msyhbd.ttc", "num":"impact.ttf", "en":"arialbd.ttf", "it":"arialbi.ttf"}
    linux = Path("/usr/share/fonts")
    suffix = "BoldOblique" if face == "it" else "Bold"
    fallback = ([(linux/"opentype/noto/NotoSansCJK-Bold.ttc", 2)] if face == "cn" else
                [(linux/f"truetype/dejavu/DejaVuSansCondensed-{suffix}.ttf", 0),
                 (linux/f"truetype/dejavu/DejaVuSans-{suffix}.ttf", 0),
                 (linux/("truetype/liberation2/LiberationSans-Bold" +
                         ("Italic" if face == "it" else "") + ".ttf"), 0)])
    for path, idx in [(FONTS/paths[face], int(face=="cn")), (windows/win[face], 0)] + fallback:
        if path.is_file():
            return ImageFont.truetype(str(path), size, index=idx)
    raise OSError(f"Set {key} to a local font file; for TTC set {key}_INDEX if needed.")

def write(im,x,y,value,sz,face="cn",align="m",gap=0,width=1000,stroke=0,color=PAPER):
    if not value: return
    if "\n" in value: raise ValueError("One line per layer")
    while True:
        f=font(sz,face)
        length=sum(f.getlength(ch) for ch in value)+gap*(len(value)-1)
        if length<=width: break
        sz-=1
        if sz<26: raise ValueError("Shorten text: "+value)
    x-=length*{"l":0,"m":.5,"r":1}[align]
    if x<0 or x+length>im.width: raise ValueError("Outside canvas: "+value)
    _,a,_,b=f.getbbox(value)
    d=ImageDraw.Draw(im)
    for ch in value:
        d.text((round(x),round(y-(a+b)/2)),ch,font=f,fill=color,stroke_width=stroke)
        x+=f.getlength(ch)+gap

@lru_cache(32)
def digits(rank,h):
    m=Image.new("L",(1280,960))
    ImageDraw.Draw(m).text((16,4),f"{rank:02d}",font=font(640,"num"),fill=255)
    m=m.crop(m.getbbox())
    w=min(round(.95*h),round(m.width*h/m.height))
    m=m.resize((w,h),Image.Resampling.LANCZOS)
    return m.transform((round(w+.16*h),h),Image.Transform.AFFINE,
                       (1,.16,-.16*h,0,1,0),Image.Resampling.BICUBIC)

def number(im,cx,y,rank,h):
    m=digits(rank,h); x=round(cx-m.width/2)
    im.paste(PAPER,(x,y,x+m.width,y+h),m)

def shade(im,box,start,end,horizontal=False):
    w,h=box[2]-box[0],box[3]-box[1]
    mask=Image.linear_gradient("L").point(lambda a:start+(end-start)*a/255)
    if horizontal: mask=mask.transpose(Image.Transpose.ROTATE_90)
    im.paste(INK,box,mask.resize((w,h)))

def dot(im,x,y,r):
    ImageDraw.Draw(im).ellipse((x-r,y-r,x+r,y+r),fill=ACCENT)

def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def check(size,name,rank,total=None):
    if size not in (WIDE,TALL): raise ValueError("Use 1080p upright frames")
    if not 1<=len(name.strip())<=7: raise ValueError("Use a short, specific play name")
    if rank is not None and (not 1<=rank<=99 or (total is not None and not rank<=total<=99)):
        raise ValueError("Invalid rank")

def card(frame,name,rank,total,t,*,side="right",player="",tag="PLAY",focus=(.5,.5)):
    """RGB frame, t in [0,1]. The source frame may itself be moving. No score spoilers."""
    check(frame.size,name,rank,total)
    if rank is None or total is None or side not in ("left","right"): raise ValueError("Specify rank, total and side")
    w,h=frame.size
    scale=1+.09*ease(t)
    dw,dh=w-round(w/scale),h-round(h/scale)
    x,y=round(dw*focus[0]),round(dh*focus[1])
    crop=frame.crop((x,y,x+w-dw,y+h-dh)).resize((w,h),Image.Resampling.BILINEAR)
    im=ImageOps.colorize(crop.convert("L"),"#021211","#F1EFE2",mid="#51625F")
    d=ImageDraw.Draw(im)
    dy=round(100*(1-ease(t/.24)))
    if w>h:
        right=side=="right"; cx=1492 if right else 428
        shade(im,(0,0,w,h),15 if right else 248,248 if right else 15,True)
        for a in (166,898): d.line((cx-285,a,cx+285,a),PAPER,2)
        write(im,cx-281,120,tag,32,"en","l",6,385)
        write(im,cx+284,120,f"/  {total:02d}",34,"it","r",2)
        number(im,cx-14,246+dy,rank,474)
        dot(im,cx+247,679+dy,26)
        write(im,cx,816,name,71,gap=10,width=560,stroke=2)
    else:
        shade(im,(0,0,w,520),222,10);shade(im,(0,820,w,h),0,254)
        for a in (225,1642):d.line((75,a,1005,a),PAPER,2)
        write(im,75,171,tag,33,"en","l",5,600)
        write(im,1003,171,f"TOP {total:02d}",32,"it","r",4)
        number(im,276,1134+dy,rank,422)
        dot(im,524,1517+dy,39)
        write(im,991,1377 if player else 1345,name,73,align="r",gap=4,width=405,stroke=2)
        write(im,991,1502,player,42,align="r",gap=5,width=405)
        for j in range(total):
            left=75+930*j/total
            d.line((left,1710,left+800/total,1710),ACCENT if j==total-rank else PAPER,8 if j==total-rank else 3)
    a=round(w*ease(t/.13))
    if a<w:
        d.rectangle((a,0,w,h),INK);d.line((a,0,a,h),ACCENT,14)
    if t>.93: shade(im,(0,0,w,h),int(188*ease((t-.93)/.07)),int(188*ease((t-.93)/.07)))
    return im

def corner(size,name,rank=None,*,player="",context="",replay=""):
    """RGBA. Use rank=None for non-ranked highlights. Context and replay share one slot."""
    check(size,name,rank)
    w,h=size; wide=w>h
    im=Image.new("RGBA",size)
    shade(im,(0,0,w,300 if wide else 495),229,0)
    d=ImageDraw.Draw(im)
    x,y=(210,81) if wide else (211,144)
    if rank is not None:
        number(im,118 if wide else 109,45 if wide else 96,rank,73 if wide else 90)
    else: x=104
    d.line((x-27,y-34,x-39,y+34),ACCENT,7)
    write(im,x,y,name,46 if wide else 50,align="l",gap=2,width=650 if wide else 405,stroke=1)
    right=w-(95 if wide else 68)
    if replay:
        write(im,right,y,replay,33,"en","r",2,390)
    else:
        write(im,right,y-26 if context else y,player,37 if wide else 43,align="r",gap=3,width=375)
        write(im,right,y+32 if player else y,context,31,align="r",width=386)
    return im

def caption(size,line,review=False):
    """One RGBA subtitle layer; avoid shrinking a long analysis to fit."""
    if size not in (WIDE,TALL): raise ValueError("Unexpected canvas")
    w,h=size; wide=w>h
    if not line.strip() or len(line)>(28 if wide else 20): raise ValueError("Split this subtitle")
    im=Image.new("RGBA",size)
    if not review: shade(im,(0,758 if wide else 1538,w,h),0,243)
    write(im,w//2,950 if wide else 1687,line,53 if wide else 52,
          gap=2 if wide else 0,width=w-140,stroke=1)
    y=1017 if wide else 1768
    ImageDraw.Draw(im).line((w//2-33,y,w//2+33,y),ACCENT,6)
    return im
