"""Vietnamese desktop UI. All file I/O runs outside the Tk event loop."""
import os
import sys
import zipfile
import queue
import tempfile
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from datetime import datetime
from discovery import LABELS, NAMES, check, discover
from viet import diagnose, install, reserve, translate, undo, unpack, require

from theme import Surface, assets, BG, INK, SOFT, GOLD, MINT, PANEL, EDGE, DEEP, mix
from preflight import VERSION, inspect, final_check, summary, closed

LOG=Path(os.getenv('LOCALAPPDATA',Path.home()))/'VietHoaNative'/'VietHoa-test.log'

def record(text):
    try:
        LOG.parent.mkdir(exist_ok=True,parents=True)
        with LOG.open('a', encoding='utf-8') as f:
            f.write(f'{datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n')
    except OSError:
        pass

def can_install(paths,accepted):
    return bool(accepted and LABELS.keys() <= paths.keys())

def work(paths,action,output=None,expected=None):
    if action=='restore':
        closed()
        undo(paths['mods'])
        return 'Đã khôi phục thư mục mods. Bạn có thể chọn lại Legacy.'
    if action=='install':
        old=final_check(paths)
        require(expected is None or old==expected,'Danh sách tệp đã đổi. Hãy kiểm tra lại.')
        parent=paths['mods'].parent
    else:
        parent=None
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        stage=Path(temp)/'payload'
        report=unpack(paths['zip'],stage)
        record(report)
        if action=='install':
            closed()
            install(paths['mods'],stage)
            return 'Đã cài A1. Chọn Native, English và bật phụ đề trong game.'
        src,dst=output
        total,found,changed=translate(stage,src,dst)
        return f'Đã thay {changed:,} câu. Khớp {found:,}/{total:,} mục.\n{dst}'

class Window:
    def __init__(self,root):
        self.win=root
        self.release=assets(root)
        root.title('Việt hóa Native  •  '+VERSION)
        root.configure(bg=BG)
        root.geometry(f'1020x{max(640,min(680,root.winfo_screenheight()-90))}')
        root.minsize(890,640)
        self.root=None
        self.manual={}
        self.paths={}
        self.checks={}
        self.choices={}
        self.busy=''
        self.accept=False
        self.page=0
        self.events=queue.Queue()
        self.canvas=Surface(root)
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda e:self.paint())
        self.canvas.focus_set()
        root.protocol('WM_DELETE_WINDOW',self.close)
        root.after(60,self.poll)
        self.refresh()

    def close(self):
        if self.busy:
            messagebox.showinfo('Đang xử lý','Vui lòng đợi thao tác hiện tại hoàn tất.')
            return
        self.win.destroy()

    def start(self,fn,done,msg):
        if self.busy:return
        self.busy=msg
        self.paint()
        def task():
            try:self.events.put((done,fn(),None))
            except Exception as exc:
                record(traceback.format_exc())
                self.events.put((done,None,str(exc) or 'Không thể đọc dữ liệu.'))
        threading.Thread(target=task,daemon=True).start()

    def poll(self):
        try:done,value,error=self.events.get_nowait()
        except queue.Empty:pass
        else:
            self.busy=''
            if error:
                self.checks={}
                self.accept=False
                messagebox.showerror('Không thể hoàn tất',error)
                self.refresh()
            else:done(value)
            self.paint()
        self.win.after(60,self.poll)

    def refresh(self):
        def scan():
            if self.root:
                r=discover(self.root,self.manual)
                paths,options=r.selected,r.options
            else:
                paths,options={},{}
            if 'zip' in self.manual:
                paths['zip']=self.manual['zip']
            return paths,options,inspect(paths)
        def show(result):
            self.paths,self.choices,self.checks=result
            record((self.paths,self.checks))
            if not self.checks.get('zip',(False,''))[0]:
                self.paths.pop('zip',None)
        self.start(scan,show,'Đang kiểm tra…')

    def choose(self,key):
        if key not in ('root','zip','cache') or self.busy:return
        if key=='root':
            val=filedialog.askdirectory(title='Chọn thư mục Vodka Continued',mustexist=True)
        elif key=='cache':
            val=filedialog.askdirectory(title='Chọn cache, native hoặc thư mục chứa larp.exe',mustexist=True)
            if val and Path(val).parent==Path(val):
                messagebox.showwarning('Cache Native','Chọn thư mục cache hoặc native bên trong ổ đĩa.')
                return
        else:
            pattern=NAMES.get(key,'*.zip')
            val=filedialog.askopenfilename(title=LABELS[key],filetypes=[(pattern,pattern)])
        if not val:return
        self.accept=False
        if key=='root':
            self.root=Path(val).resolve()
            self.manual={k:v for k,v in self.manual.items() if k=='zip'}
        else:self.manual[key]=Path(val).absolute()
        self.paths={}
        self.checks={}
        self.refresh()

    def reset(self):
        self.manual={k:v for k,v in self.manual.items() if k=='zip'}
        self.accept=False
        self.refresh()

    def switch(self,i):
        self.page=i
        self.paint()

    def toggle(self):
        self.accept=not self.accept
        self.paint()

    def ready(self):
        return bool(not self.busy and self.root and can_install(self.paths,self.accept)
                    and all(self.checks.get(k,(False,''))[0] for k in ('runtime','process','disk','zip')))

    def backed(self):
        return 'mods' in self.paths and reserve(self.paths['mods']).exists()

    def diagnostics(self):
        if not self.root:return None,'Chọn thư mục Vodka Continued.'
        missing=[LABELS[k] for k in ('exe','lib','host','mods') if k not in self.paths]
        if 'host' not in self.paths and 'cache' in self.manual:
            return False,'Không tìm thấy larp.exe tương thích. Chọn thư mục cache hoặc native, không chọn thư mục chỉ chứa shader.'
        if missing:
            return False,'Thiếu hoặc không khớp: '+', '.join(missing)+'. Kiểm tra thư mục và chạy Native một lần.'
        return True,'Native: '+str(self.paths['host'])+' • Mods: '+str(self.paths['mods'])

    def status(self):
        if self.busy:return self.busy
        if not self.root:return 'Chọn thư mục Vodka Continued'
        if 'zip' not in self.paths:return 'ZIP lỗi · Xem tab Hệ thống' if 'zip' in self.manual else 'Chọn file ZIP Việt hóa'
        if len(self.paths)<5:return 'Kiểm tra thành phần Native'
        for k in ('runtime','process','disk'):
            if not self.checks.get(k,(False,''))[0]:return 'Mở Hệ thống để xem lỗi'
        return 'Sẵn sàng cài đặt' if self.accept else 'Đọc và xác nhận miễn trừ'

    def paint(self):
        c=self.canvas
        w,h=c.winfo_width(),c.winfo_height()
        if w<500:return
        c.clear()
        # Top navigation
        for i in range(64):c.rect(0,i,w,1,mix('#562379','#7b2b7c',i/64))
        c.gradient(22,15,36,35,'#ffb45a','#f45396',10)
        c.text(40,32,'V',24,INK,True,'center')
        c.text(69,32,'Việt hóa Native',16,INK,True)
        x=w//2-180
        c.roundbox(x,10,360,44,22,DEEP)
        for i,label in enumerate(('Cài đặt','Hệ thống','Tiện ích')):
            left=x+4+117*i
            if self.page==i:c.roundbox(left,14,117,36,18,INK)
            c.text(left+58,32,label,14,DEEP if self.page==i else INK,True,'center')
            c.hit(left,14,117,36,lambda i=i:self.switch(i))
        c.text(w-27,32,'VODKA  /  NATIVE',12,INK,True,'e')
        c.text(30,101,['Cài Việt hóa','Kiểm tra hệ thống','Tiện ích'][self.page],29,INK,True)
        c.button(w-184,84,154,35,'Kiểm tra lại',self.refresh)
        c.rect(30,132,w-60,1,EDGE)
        c.rect(30,130,62,3,GOLD)
        right=w-314
        bottom=h-68
        c.roundbox(right,151,284,348,17,EDGE)
        c.roundbox(right+1,152,282,346,16,PANEL)
        c.sunset(right+1,170,282)
        c.text(right+18,339,'Trước khi cài',18,INK,True)
        runtime='Python và Tk đã tích hợp.' if getattr(sys,'frozen',False) else 'Cần Python 3.10+ x64 và Tk.'
        c.text(right+18,362,runtime,13,GOLD,True)
        c.text(right+18,381,'Ứng dụng không tự tải hoặc cài phần mềm hệ thống.',13,SOFT,False,'nw',width=247)
        c.text(right+18,423,'Cài 1 DLL, 3 tệp chữ và 1 font vào thư mục mods.',13,INK,False,'nw',width=245)
        c.text(right+18,482,'Xem danh sách tệp  ›',13,GOLD,True)
        c.hit(right+10,465,240,30,self.details)
        if self.page==0:
            rows=[('root','Thư mục Vodka Continued','Chọn thư mục chứa vodka-continued.exe.'),
                  ('zip','File Zip Việt Hóa','Chọn ZIP Việt hóa 1.4 R9 gốc, không giải nén.')]
            for i,(key,label,hint) in enumerate(rows):
                path=self.root if key=='root' else self.paths.get(key)
                detail=str(path) if path else hint
                ok=True if path else None
                if key=='zip' and not path and 'zip' in self.checks:
                    ok=False
                    detail=self.checks['zip'][1]
                self.row(136+i*73,73,right,label,detail,ok,'Đổi' if path else 'Chọn',lambda k=key:self.choose(k))
            cache=self.manual.get('cache')
            if self.root:
                c.text(32,305,'Cache Native (tùy chọn)',14,INK,True)
                detail=str(cache) if cache else 'Tự dò • Chọn thư mục nếu đã chuyển cache sang ổ khác.'
                c.text(32,329,detail,12,SOFT,limit=right-(264 if cache else 165))
                c.button(right-116,300,92,32,'Đổi' if cache else 'Chọn',lambda:self.choose('cache'))
                if cache:c.button(right-216,300,92,32,'Tự dò',self.reset)
                c.rect(30,352,right-53,1,EDGE)
            c.text(32,377,'Trạng thái cài đặt',18,INK,True)
            errors=[v[1] for v in self.checks.values() if not v[0]]
            if self.busy:tip=self.busy
            elif errors:tip=errors[0]
            elif not self.root:tip='Chọn thư mục và file ZIP. Ứng dụng sẽ tự tìm các tệp cần thiết.'
            elif len(self.paths.keys() & {'exe','lib','host','mods'})<4:
                tip=self.diagnostics()[1]
            elif 'zip' not in self.paths:tip='Đã nhận diện Native. Chọn ZIP Việt hóa để tiếp tục.'
            else:tip='Đã kiểm tra các tệp cần thiết. Bạn có thể cài trực tiếp.'
            c.text(32,402,tip[:112],14,GOLD if errors else SOFT,False,'nw',width=right-65)
            c.button(32,459,170,34,'Xem hệ thống',lambda:self.switch(1))
            y=bottom-49
            c.roundbox(32,y-9,19,19,5,GOLD if self.accept else SOFT)
            if self.accept:c.create_line(36,y,40,y+4,47,y-4,width=2,fill=BG)
            else:c.roundbox(34,y-7,15,15,3,BG)
            c.text(63,y-11,'Tôi hiểu đây là công cụ cá nhân hỗ trợ Native. Tôi tự chịu rủi ro khi cài đặt và đồng ý miễn trừ trách nhiệm cho tác giả công cụ nếu có sự cố.',13,INK,False,'nw',width=w-104)
            c.hit(28,y-15,w-60,55,self.toggle)
        elif self.page==1:
            for i,(k,title) in enumerate([('runtime','Python, Tk và thư viện Windows'),('process','Game và launcher'),('native','Tệp Native và thư mục mods'),('zip','Nội dung ZIP và SHA-256'),('disk','Dung lượng, quyền ghi và mod trùng')]):
                ok,desc=self.diagnostics() if k=='native' else self.checks.get(k,(None,'Chọn ZIP trong Cài đặt.' if k=='zip' else 'Chọn thư mục Vodka Continued.'))
                if k=='runtime' and ok:desc+=f'  •  Tk {tk.TkVersion}'
                self.row(141+i*69,69,right,title,desc,ok,'Chi tiết',lambda t=title,d=desc:messagebox.showinfo(t,d))
            self.canvas.button(32,507,210,36,'Tìm lại tự động',self.reset)
        else:
            actions=[('Khôi phục Legacy','Trả lại các tệp trước khi cài A1.',self.restore if self.backed() else None),
                     ('Nhật ký Việt hóa','Đọc kết quả nạp chữ và font trong game.',self.read if 'mods' in self.paths else None),
                     ('Nhật ký ứng dụng','Mở VietHoa-test.log trong LocalAppData.',lambda:os.startfile(str(LOG))),
                     ('Xuất bảng JSON','Chuyển các bảng tiếng Anh đã xuất sang tiếng Việt.',self.export if 'zip' in self.paths else None),
                     ('Thông tin ứng dụng','Việt hóa Native  •  v'+VERSION,self.about)]
            for i,(title,desc,fn) in enumerate(actions):
                self.row(142+i*70,70,right,title,desc,None,'Mở',fn)
        c.rect(0,bottom,w,68,PANEL)
        c.rect(0,bottom,w,1,EDGE)
        c.button(25,bottom+16,102,36,'v'+VERSION,self.about)
        c.text(147,bottom+24,self.status(),14,INK,True,limit=w-537)
        c.text(147,bottom+46,'Vodka Continued 1.1.4   /   Native',12,SOFT)
        c.button(w-374,bottom+14,157,40,'Khôi phục',self.restore if self.backed() else None)
        c.button(w-206,bottom+12,181,44,'Cài Việt hóa',self.install if self.ready() else None,'main' if self.ready() else 'muted')
        if self.busy:
            c.actions.clear()
            c.rect(0,63,w,2,GOLD)

    def row(self,y,h,right,label,detail,ok,action,fn):
        c=self.canvas
        mid=y+h//2
        c.badge(31,mid,ok)
        c.text(76,mid-10,label,14,INK,True)
        c.text(76,mid+11,detail,12,GOLD if ok is False else SOFT,limit=right-213)
        c.button(right-116,mid-16,92,32,action,fn)
        c.rect(30,y+h-1,right-53,1,EDGE)

    def details(self):
        from viet import CHECK,dest
        lines='\n'.join(str(dest(k)) for k in CHECK)
        messagebox.showinfo('Thay đổi trong mods',lines+'\n\nKhông cài thêm phần mềm hoặc thay đổi save game.')

    def about(self):
        messagebox.showinfo('Việt hóa Native '+VERSION,'Công cụ cá nhân hỗ trợ cài tiếng Việt cho Vodka Continued Native.\n\nGiao diện dùng Montserrat (SIL OFL 1.1).')

    def install(self):
        if not self.ready():return
        paths=self.paths.copy()
        def ask(old):
            if messagebox.askyesno('Xác nhận cài Việt hóa',summary(paths,old)):
                self.start(lambda:work(paths,'install',expected=old),self.finished,'Đang cài Việt hóa…')
        self.start(lambda:final_check(paths),ask,'Kiểm tra trước khi cài…')

    def restore(self):
        if self.backed() and messagebox.askyesno('Khôi phục Legacy','Trả lại các tệp đã sao lưu cho '+str(self.paths['mods'])+'?'):
            self.start(lambda:work(self.paths,'restore'),self.finished,'Đang khôi phục…')

    def finished(self,msg):
        self.accept=False
        messagebox.showinfo('Hoàn tất',msg)
        self.refresh()
    def read(self):
        m=self.paths['mods']
        f=m/'cnf_viethoa.log'
        try:
            state=reserve(m)/'state.json'
            if state.exists() and f.stat().st_mtime<state.stat().st_mtime:
                raise ValueError('Log có trước khi cài A1. Hãy chạy Native và đọc lại.')
            s=f.read_text('utf-8-sig',errors='replace').split('cnf_viethoa.asi loaded from')[-1]
            messagebox.showinfo('Kết quả chạy',diagnose(s)+'\n\n'+s[-650:])
        except (ValueError,OSError) as e:messagebox.showwarning('Chưa có log mới',str(e))

    def export(self):
        src=filedialog.askdirectory(title='Chọn thư mục *.zldbmt.json tiếng Anh')
        if not src:return
        dest=filedialog.askdirectory(title='Chọn thư mục lưu kết quả')
        if not dest:return
        output=Path(dest)/datetime.now().strftime('VI-%Y%m%d-%H%M%S')
        self.start(lambda:work(self.paths,'export',(Path(src),output)),self.exported,'Đang đối chiếu lời thoại…')

    def exported(self,msg):
        messagebox.showinfo('Xuất JSON',msg)

def main():
    try:
        win=tk.Tk()
        Window(win)
        win.mainloop()
    except Exception:
        record(traceback.format_exc())
        raise

if __name__=='__main__':
    main()
