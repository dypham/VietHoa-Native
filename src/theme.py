"""Canvas controls in logical pixels. Font files are private to this process."""
import ctypes
import os
import sys
import struct
import zlib
from functools import lru_cache
import tempfile
import tkinter as tk
import tkinter.font as tkfont
import zipfile
from pathlib import Path

BG='#2a1042'
INK='#fff4e7'
SOFT='#d8bce7'
MINT='#68edce'
GOLD='#ffb959'
PANEL='#371750'
EDGE='#58366b'
CHIP='#48235e'
DEEP='#241035'

def assets(root):
    temp=tempfile.TemporaryDirectory()
    folder=Path(temp.name)
    loaded=[]
    for name in ['app.ico','fonts/Montserrat_400Regular.ttf','fonts/Montserrat_700Bold.ttf']:
        file=folder/Path(name).name
        try:
            if not getattr(sys,'frozen',False) and zipfile.is_zipfile(sys.argv[0]):
                with zipfile.ZipFile(sys.argv[0]) as z:
                    file.write_bytes(z.read('assets/'+name))
            else:
                base=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
                file=base/'assets'/name
            if name.endswith('.ico'):
                root.iconbitmap(default=str(file))
            elif os.name=='nt' and ctypes.windll.gdi32.AddFontResourceExW(str(file),16,0):
                loaded.append(file)
        except (KeyError,OSError,tk.TclError):
            pass
    def release():
        for f in loaded:
            ctypes.windll.gdi32.RemoveFontResourceExW(str(f),16,0)
        temp.cleanup()
    return release

def mix(a,b,t):
    return '#'+''.join('%02x'%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))

@lru_cache(maxsize=32)
def soft_shape(w,h,r,a,b):
    """Generate an RGBA control surface. Each corner pixel uses 64 coverage samples."""
    def chunk(kind,body):
        return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body))
    colors=[bytes.fromhex(mix(a,b,i/max(1,w-1))[1:]) for i in range(w)]
    solid=b''.join(rgb+b'\xff' for rgb in colors)
    rows=[]
    for y in range((h+1)//2):
        row=bytearray(solid)
        if y<r:
            for x in range(r):
                if (r-x)**2+(r-y)**2<=r*r:continue
                if (r-x-1)**2+(r-y-1)**2>=r*r:
                    alpha=0
                else:
                    alpha=round(255*sum((r-x-(i+.5)/8)**2+(r-y-(j+.5)/8)**2<=r*r
                                        for i in range(8) for j in range(8))/64)
                row[4*x+3]=row[4*(w-x-1)+3]=alpha
        rows.append(b'\0'+row)
    pixels=b''.join(rows+rows[:h//2][::-1])
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))
            +chunk(b'IDAT',zlib.compress(pixels,3))+chunk(b'IEND',b''))

class Surface(tk.Canvas):
    def __init__(self,parent):
        super().__init__(parent,bg=BG,highlightthickness=0,bd=0,takefocus=True)
        self.family='Montserrat' if 'Montserrat' in tkfont.families() else 'Segoe UI'
        self.fonts={}
        self.images={}
        self.actions=[]
        self.focus_index=-1
        self.bind('<Motion>',self.hover)
        self.bind('<Button-1>',self.click)
        self.bind('<Tab>',lambda e:self.move_focus(1))
        self.bind('<Shift-Tab>',lambda e:self.move_focus(-1))
        self.bind('<Return>',self.activate)
        self.bind('<space>',self.activate)

    def clear(self):
        self.delete('all')
        self.actions=[]
        self.focus_index=-1

    def hit(self,x,y,w,h,fn):
        self.actions.append((x,y,x+w,y+h,fn))

    def target(self,e):
        return next((row for row in reversed(self.actions) if row[0]<=e.x<=row[2] and row[1]<=e.y<=row[3]),None)

    def click(self,e):
        self.focus_set()
        row=self.target(e)
        if row:row[-1]()

    def hover(self,e):
        self.configure(cursor='hand2' if self.target(e) else '')

    def move_focus(self,step):
        if self.actions:
            self.focus_index=(self.focus_index+step)%len(self.actions)
            x,y,x2,y2,_=self.actions[self.focus_index]
            self.delete('ring')
            self.create_rectangle(x,y,x2,y2,outline=GOLD,width=2,tags='ring')
        return 'break'

    def activate(self,event):
        if 0<=self.focus_index<len(self.actions):
            self.actions[self.focus_index][-1]()

    def font(self,size,bold):
        key=(size,bold)
        if key not in self.fonts:
            self.fonts[key]=tkfont.Font(family=self.family,size=-size,weight='bold' if bold else 'normal')
        return self.fonts[key]

    def text(self,x,y,s,size=14,color=INK,bold=False,anchor='w',limit=None,width=0):
        f=self.font(size,bold)
        if limit and f.measure(s)>limit:
            head=s[:4]
            while s and f.measure(head+'…'+s)>limit:s=s[1:]
            s=head+'…'+s
        self.create_text(x,y,text=s,font=f,fill=color,anchor=anchor,width=width)

    def rect(self,x,y,w,h,c):
        self.create_rectangle(x,y,x+w,y+h,fill=c,outline='')

    def roundbox(self,x,y,w,h,r,c):
        self.gradient(x,y,w,h,c,c,r)

    def gradient(self,x,y,w,h,a,b,r=0):
        key=(w,h,r,a,b)
        if key not in self.images:
            self.images[key]=tk.PhotoImage(master=self,data=soft_shape(*key),format='png')
        self.create_image(x,y,anchor='nw',image=self.images[key])

    def button(self,x,y,w,h,label,fn,style='soft'):
        fg=INK
        if style=='main':
            self.gradient(x,y,w,h,GOLD,'#ff718b',h//2)
            fg=DEEP
        else:
            self.roundbox(x,y,w,h,h//2,{'active':INK,'dark':DEEP,'muted':'#533064'}.get(style,CHIP))
            if style=='active':fg=DEEP
        self.text(x+w/2,y+h/2,label,14 if h>37 else 13,fg if fn else '#c49ed2',True,'center')
        if fn:self.hit(x,y,w,h,fn)

    def badge(self,x,y,ok):
        self.roundbox(x,y-16,32,32,16,CHIP)
        if ok:
            self.create_line(x+9,y,x+14,y+5,x+23,y-6,width=2,fill=MINT)
        else:
            self.text(x+16,y,'!' if ok is False else '·',18,GOLD if ok is False else SOFT,True,'center')

    def sunset(self,x,y,w):
        h=112
        for i in range(h):
            self.rect(x,y+i,w,1,mix('#a52776','#ff9055',i/h))
        cx=x+int(w*.72)
        self.roundbox(cx-69,y+16,138,138,69,'#ffe38b')
        for i in range(12):
            ht=[36,52,29,58,73,42,33,54,37,66,45,25][i]
            l=x+i*w//12
            ww=w//12-3
            self.rect(l,y+h-ht,ww,ht,'#6c225f')
            for j in range(2):
                self.rect(l+6+8*j,y+h-ht+7,4,6,'#ffdb85')
        self.rect(x,y+h,w,44,PANEL)
        for i in range(4):
            self.roundbox(cx-47+i*9,y+h+5+i*8,94-i*18,3,1,mix(GOLD,PANEL,i/5))
