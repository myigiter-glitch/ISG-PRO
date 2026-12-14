import os, sys, sqlite3, shutil, subprocess, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import date, datetime

BASE=Path.home()/"ISG_PRO_DATA"
ARCH=BASE/"Evrak_Arsivi"
BACK=BASE/"Yedekler"
for p in (BASE,ARCH,BACK): p.mkdir(parents=True,exist_ok=True)
DB=BASE/"isg_pro_v3.db"
DOC_TYPES=["Risk Değerlendirmesi","Acil Durum Planı","Patlamadan Korunma Dokümanı","Yıllık Çalışma Planı","Yıllık Değerlendirme Raporu","İSG Kurul Kararı","İSG Tespit ve Öneri Kaydı","Yangın/Tahliye Tatbikatı","Saha Denetim Raporu","Düzeltici Faaliyet","İş Kazası Raporu","İşe Giriş Evrakı","Sağlık Muayenesi/Ek-2","İSG Eğitim Belgesi","MYK/Mesleki Yeterlilik","İlk Yardım Belgesi","Mesleki Eğitim Belgesi","Operatörlük Belgesi","Görevlendirme Yazısı","Periyodik Kontrol Raporu","Ortam Ölçüm Raporu","Elektrik/Topraklama Raporu","Yangın Ekipmanı Raporu","Bakım Raporu","Alt İşveren Evrakı","Diğer"]
EQUIP=["Forklift","Vinç","Caraskal","Platform","Basınçlı Hava Tankı","Kompresör","Buhar Kazanı","Hidrofor","Torna","Freze","CNC","Pres","Kaynak Makinesi","Elektrik Panosu","Topraklama Sistemi","Paratoner","Yangın Söndürücü","Yangın Tesisatı","Havalandırma/Lokal Emiş","Diğer"]
MEASURE=["Gürültü","Toz","Kimyasal Maruziyet","Kaynak Dumanı","Titreşim","Aydınlatma","Termal Konfor","Havalandırma","Gaz/Buhar","Kişisel Maruziyet","Diğer"]
CERT=["MYK/Mesleki Yeterlilik","İlk Yardımcı Belgesi","Mesleki Eğitim","Ustalık/Kalfalık","Operatörlük Belgesi","Forklift Operatörlüğü","Vinç Operatörlüğü","Elektrik Yetkinlik Belgesi","Kaynakçı Belgesi","Yüksekte Çalışma Eğitimi","Kapalı Alan Eğitimi","Sıcak Çalışma Eğitimi","Yangın Eğitimi","Diğer"]

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS company(id INTEGER PRIMARY KEY CHECK(id=1),name TEXT,address TEXT,contact TEXT)")
        c.execute("INSERT OR IGNORE INTO company VALUES(1,'','','')")
        schemas={
        "employees":"name TEXT, tc TEXT, dept TEXT, job TEXT, start_date TEXT, status TEXT",
        "credentials":"employee TEXT, kind TEXT, doc_no TEXT, issue_date TEXT, expiry TEXT, status TEXT, notes TEXT",
        "accidents":"employee TEXT, accident_date TEXT, location TEXT, description TEXT, notification TEXT, report_no TEXT, return_date TEXT, return_training TEXT, actions TEXT, status TEXT",
        "assignments":"person TEXT, role TEXT, assign_date TEXT, end_date TEXT, method TEXT, status TEXT, notes TEXT",
        "equipment":"code TEXT, name TEXT, kind TEXT, brand TEXT, serial TEXT, dept TEXT, qty TEXT, last_check TEXT, next_check TEXT, responsible TEXT, status TEXT, notes TEXT",
        "measurements":"kind TEXT, area TEXT, point TEXT, measure_date TEXT, next_date TEXT, provider TEXT, report_no TEXT, result TEXT, status TEXT, notes TEXT",
        "documents":"category TEXT,title TEXT,link_type TEXT,link_name TEXT,doc_date TEXT,expiry TEXT,path TEXT,notes TEXT,uploaded TEXT"}
        for t,s in schemas.items(): c.execute(f"CREATE TABLE IF NOT EXISTS {t}(id INTEGER PRIMARY KEY AUTOINCREMENT,{s})")

def gooddate(s):
    if not s:return True
    try: datetime.strptime(s,"%Y-%m-%d"); return True
    except: return False

class App:
 def __init__(self,r):
    self.r=r; r.title("İSG PRO – Kurumsal İSG Yönetim Sistemi"); r.geometry("1300x790"); r.minsize(1000,650)
    st=ttk.Style()
    try: st.theme_use("clam")
    except: pass
    st.configure("Treeview",rowheight=25)
    top=ttk.Frame(r,padding=12); top.pack(fill="x")
    ttk.Label(top,text="İSG PRO",font=("Segoe UI",19,"bold")).pack(side="left")
    ttk.Label(top,text="Kurumsal İSG Yönetim Sistemi | Yerel masaüstü sürüm",foreground="#555").pack(side="left",padx=14)
    ttk.Button(top,text="Veritabanını Yedekle",command=self.backup).pack(side="right")
    self.nb=ttk.Notebook(r); self.nb.pack(fill="both",expand=True,padx=12,pady=8)
    self.pages={}
    for name in ["Genel Bakış","Firma","Çalışanlar","Yetkinlik Belgeleri","İş Kazaları","Görevlendirmeler","Makine-Ekipman","Ortam Ölçümleri","Dijital Evrak Arşivi"]:
        f=ttk.Frame(self.nb,padding=10); self.nb.add(f,text=name); self.pages[name]=f
    self.build_company()
    self.build_table_page("Çalışanlar","employees",[("name","Ad Soyad"),("tc","T.C. Kimlik No"),("dept","Bölüm"),("job","Görev"),("start_date","İşe Giriş Tarihi"),("status","Durum")],{"status":["Aktif","Pasif"]},["name"],{"status":"Aktif"})
    self.build_table_page("Yetkinlik Belgeleri","credentials",[("employee","Çalışan"),("kind","Belge Türü"),("doc_no","Belge No"),("issue_date","Düzenlenme Tarihi"),("expiry","Geçerlilik Tarihi"),("status","Durum"),("notes","Not")],{"kind":CERT,"status":["Geçerli","Süresi Yaklaşıyor","Süresi Geçmiş","Kontrol Edilecek","Eksik"]},["employee","kind"],{"status":"Kontrol Edilecek"})
    self.build_table_page("İş Kazaları","accidents",[("employee","Çalışan"),("accident_date","Kaza Tarihi"),("location","Kaza Yeri/Bölüm"),("description","Olay Açıklaması"),("notification","Bildirim Durumu"),("report_no","Rapor No"),("return_date","İşe Dönüş Tarihi"),("return_training","İşe Dönüş Eğitimi"),("actions","Düzeltici Önlem"),("status","Durum")],{"notification":["Yapıldı","Yapılmadı","Kontrol Edilecek"],"return_training":["Yapıldı","Yapılmadı","Bekliyor","Gerekli Değil"],"status":["Açık","İncelemede","Kapatıldı"]},["employee","accident_date"],{"notification":"Kontrol Edilecek","return_training":"Bekliyor","status":"Açık"})
    self.build_table_page("Görevlendirmeler","assignments",[("person","Görevlendirilen"),("role","Görev/Unvan"),("assign_date","Görevlendirme Tarihi"),("end_date","Bitiş Tarihi"),("method","Yöntem"),("status","Durum"),("notes","Not")],{"method":["İSG-KATİP","Yazılı İç Görevlendirme","Diğer"],"status":["Yapıldı","Yapılmadı","Süresi Doldu","Kontrol Edilecek"]},["person","role"],{"status":"Kontrol Edilecek"})
    self.build_table_page("Makine-Ekipman","equipment",[("code","Makine Kodu"),("name","Makine/Ekipman"),("kind","Tür"),("brand","Marka/Model"),("serial","Seri No"),("dept","Bölüm"),("qty","Adet"),("last_check","Son Kontrol"),("next_check","Sonraki Kontrol"),("responsible","Sorumlu"),("status","Durum"),("notes","Not")],{"kind":EQUIP,"status":["Aktif","Pasif","Bakımda","Kullanım Dışı"]},["name"],{"qty":"1","status":"Aktif"})
    self.build_table_page("Ortam Ölçümleri","measurements",[("kind","Ölçüm Türü"),("area","Bölüm"),("point","Ölçüm Noktası"),("measure_date","Ölçüm Tarihi"),("next_date","Sonraki Takip Tarihi"),("provider","Ölçümü Yapan Kuruluş"),("report_no","Rapor No"),("result","Sonuç"),("status","Durum"),("notes","Not")],{"kind":MEASURE,"status":["Takipte","Uygun","Uygunsuz","Tekrar Ölçüm Gerekli"]},["kind"],{"status":"Takipte"})
    self.build_docs()
    self.build_dash()
    ttk.Label(r,text=f"Veriler bu bilgisayarda tutulur: {BASE}  |  İnternet kullanılmaz",foreground="#666",padding=5).pack(anchor="w")
    self.refresh_all()

 def tree(self,p,cols,heads,widths):
    wrap=ttk.Frame(p); wrap.pack(fill="both",expand=True)
    t=ttk.Treeview(wrap,columns=cols,show="headings")
    sy=ttk.Scrollbar(wrap,orient="vertical",command=t.yview); sx=ttk.Scrollbar(wrap,orient="horizontal",command=t.xview)
    t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
    t.grid(row=0,column=0,sticky="nsew"); sy.grid(row=0,column=1,sticky="ns"); sx.grid(row=1,column=0,sticky="ew")
    wrap.rowconfigure(0,weight=1); wrap.columnconfigure(0,weight=1)
    for c,h,w in zip(cols,heads,widths): t.heading(c,text=h); t.column(c,width=w,anchor="w")
    return t
 def toolbar(self,p,title,add,edit,delete):
    b=ttk.Frame(p); b.pack(fill="x",pady=(0,8)); ttk.Label(b,text=title,font=("Segoe UI",16,"bold")).pack(side="left")
    ttk.Button(b,text="Yeni Kayıt",command=add).pack(side="right"); ttk.Button(b,text="Düzenle",command=edit).pack(side="right",padx=4); ttk.Button(b,text="Sil",command=delete).pack(side="right",padx=4)
 def build_company(self):
    p=self.pages["Firma"]; ttk.Label(p,text="Firma Bilgileri",font=("Segoe UI",17,"bold")).pack(anchor="w",pady=10)
    self.cv={}
    with db() as c: row=c.execute("SELECT * FROM company WHERE id=1").fetchone()
    for i,(k,l) in enumerate([("name","Firma Ünvanı"),("address","Adres"),("contact","Yetkili / İletişim")]):
        ttk.Label(p,text=l,width=25).pack(anchor="w",pady=(10,2)); v=tk.StringVar(value=row[k] or ""); self.cv[k]=v; ttk.Entry(p,textvariable=v,width=100).pack(anchor="w")
    ttk.Button(p,text="Firma Bilgilerini Kaydet",command=self.save_company).pack(anchor="w",pady=15)
 def save_company(self):
    with db() as c:c.execute("UPDATE company SET name=?,address=?,contact=? WHERE id=1",tuple(self.cv[k].get() for k in ("name","address","contact")))
    messagebox.showinfo("Kaydedildi","Firma bilgileri kaydedildi.")
 def build_table_page(self,pagename,table,fields,choices,required,defaults):
    p=self.pages[pagename]; self.toolbar(p,pagename,lambda:self.addrow(table),lambda:self.editrow(table),lambda:self.delrow(table))
    cols=["id"]+[x[0] for x in fields]; heads=["No"]+[x[1] for x in fields]
    widths=[45]+[max(110,min(210,len(x[1])*10)) for x in fields]
    tree=self.tree(p,cols,heads,widths); setattr(self,table+"_tree",tree)
    setattr(self,table+"_fields",fields); setattr(self,table+"_choices",choices); setattr(self,table+"_required",required); setattr(self,table+"_defaults",defaults)
 def form(self,title,fields,choices,values):
    w=tk.Toplevel(self.r); w.title(title); w.transient(self.r); w.grab_set(); w.resizable(True,False); vs={}
    for i,(k,label) in enumerate(fields):
        ttk.Label(w,text=label,width=28).grid(row=i,column=0,padx=9,pady=5,sticky="w")
        v=tk.StringVar(value=str(values.get(k,"") or "")); vs[k]=v
        if k in choices: x=ttk.Combobox(w,textvariable=v,values=choices[k],width=55)
        else:x=ttk.Entry(w,textvariable=v,width=58)
        x.grid(row=i,column=1,padx=9,pady=5,sticky="ew")
    result={}
    def save():
        for k,v in vs.items():
            if any(s in k for s in ["date","expiry","check"]) and v.get() and not gooddate(v.get()):
                messagebox.showerror("Tarih biçimi","Tarihleri YYYY-AA-GG biçiminde girin.",parent=w); return
        result.update({k:v.get().strip() for k,v in vs.items()}); w.destroy()
    ttk.Button(w,text="Kaydet",command=save).grid(row=len(fields),column=1,sticky="e",padx=9,pady=12)
    w.columnconfigure(1,weight=1); self.r.wait_window(w); return result or None
 def addrow(self,t):
    fields=getattr(self,t+"_fields"); choices=getattr(self,t+"_choices"); defaults=getattr(self,t+"_defaults")
    vals=self.form("Yeni Kayıt",fields,choices,defaults)
    if not vals:return
    for k in getattr(self,t+"_required"):
        if not vals[k]:messagebox.showerror("Eksik Bilgi",f"{dict(fields)[k]} zorunludur.");return
    with db() as c:c.execute(f"INSERT INTO {t}({','.join(k for k,v in fields)}) VALUES({','.join('?' for _ in fields)})",tuple(vals[k] for k,v in fields))
    self.refresh_all()
 def editrow(self,t):
    tree=getattr(self,t+"_tree"); sel=tree.selection()
    if not sel:messagebox.showwarning("Seçim","Önce kayıt seçin.");return
    ident=int(tree.item(sel[0],"values")[0]); fields=getattr(self,t+"_fields")
    with db() as c:r=c.execute(f"SELECT * FROM {t} WHERE id=?",(ident,)).fetchone()
    vals=self.form("Kaydı Düzenle",fields,getattr(self,t+"_choices"),dict(r))
    if not vals:return
    with db() as c:c.execute(f"UPDATE {t} SET {','.join(k+'=?' for k,v in fields)} WHERE id=?",tuple(vals[k] for k,v in fields)+(ident,))
    self.refresh_all()
 def delrow(self,t):
    tree=getattr(self,t+"_tree"); sel=tree.selection()
    if not sel:messagebox.showwarning("Seçim","Önce kayıt seçin.");return
    ident=int(tree.item(sel[0],"values")[0])
    if messagebox.askyesno("Sil","Seçili kayıt silinsin mi?"):
        with db() as c:c.execute(f"DELETE FROM {t} WHERE id=?",(ident,))
        self.refresh_all()
 def build_docs(self):
    p=self.pages["Dijital Evrak Arşivi"]; bar=ttk.Frame(p); bar.pack(fill="x",pady=(0,8))
    ttk.Label(bar,text="Merkezi Dijital Evrak Arşivi",font=("Segoe UI",16,"bold")).pack(side="left")
    ttk.Button(bar,text="Taranmış Evrak Yükle",command=self.adddoc).pack(side="right")
    ttk.Button(bar,text="Belgeyi Dışa Aktar",command=self.exportdoc).pack(side="right",padx=4)
    ttk.Button(bar,text="Belgeyi Aç",command=self.opendoc).pack(side="right",padx=4)
    sr=ttk.Frame(p); sr.pack(fill="x",pady=6); ttk.Label(sr,text="Arama:").pack(side="left")
    self.search=tk.StringVar(); e=ttk.Entry(sr,textvariable=self.search,width=45); e.pack(side="left",padx=8); e.bind("<KeyRelease>",lambda ev:self.refresh_docs())
    ttk.Label(p,text="Firma, çalışan, makine, ölçüm, iş kazası, görevlendirme veya bölümle ilişkilendirilmiş PDF/resim/dosya arşivi.",
              foreground="#555").pack(anchor="w",pady=5)
    self.doc_tree=self.tree(p,["id","category","title","link","date","expiry","file","uploaded"],
        ["No","Belge Türü","Belge Adı","İlişkili Kayıt","Belge Tarihi","Geçerlilik","Dosya","Yüklenme"],[45,200,210,190,110,110,220,130])
 def adddoc(self):
    f=[("category","Belge Türü"),("title","Belge Adı"),("link_type","İlişki Türü"),("link_name","İlişkili Firma/Çalışan/Makine/Bölüm"),("doc_date","Belge Tarihi YYYY-AA-GG"),("expiry","Geçerlilik Tarihi"),("path","Dosya Yolu"),("notes","Açıklama")]
    ch={"category":DOC_TYPES,"link_type":["Firma","Çalışan","Makine-Ekipman","Ortam Ölçümü","İş Kazası","Görevlendirme","Bölüm","Diğer"]}
    w=tk.Toplevel(self.r); w.title("Taranmış Evrak Yükle"); w.transient(self.r); w.grab_set(); vs={}
    for i,(k,l) in enumerate(f):
        ttk.Label(w,text=l,width=39).grid(row=i,column=0,padx=8,pady=5,sticky="w"); v=tk.StringVar(); vs[k]=v
        if k in ch:x=ttk.Combobox(w,textvariable=v,values=ch[k],width=55)
        else:x=ttk.Entry(w,textvariable=v,width=58)
        x.grid(row=i,column=1,padx=8,pady=5,sticky="w")
    vs["link_type"].set("Firma")
    def browse():
        p=filedialog.askopenfilename(parent=w,filetypes=[("Belgeler","*.pdf *.jpg *.jpeg *.png *.tif *.tiff *.doc *.docx *.xls *.xlsx"),("Tüm Dosyalar","*.*")])
        if p:vs["path"].set(p)
    ttk.Button(w,text="Dosya Seç",command=browse).grid(row=6,column=2,padx=5)
    def save():
        if not vs["category"].get() or not vs["title"].get():messagebox.showerror("Eksik","Belge türü ve adı zorunludur.",parent=w);return
        for k in ("doc_date","expiry"):
            if vs[k].get() and not gooddate(vs[k].get()):messagebox.showerror("Tarih","Tarih YYYY-AA-GG olmalı.",parent=w);return
        src=Path(vs["path"].get())
        if not src.is_file():messagebox.showerror("Dosya","Önce taranmış dosyayı seçin.",parent=w);return
        safe=lambda s:"".join(x for x in s if x.isalnum() or x in " ._-").strip().replace(" ","_")[:80] or "Diger"
        folder=ARCH/safe(vs["link_type"].get())/safe(vs["link_name"].get() or vs["link_type"].get());folder.mkdir(parents=True,exist_ok=True)
        dest=folder/(datetime.now().strftime("%Y%m%d_%H%M%S_%f")+"_"+safe(src.name))
        try:
            shutil.copy2(src,dest)
            with db() as c:c.execute("INSERT INTO documents(category,title,link_type,link_name,doc_date,expiry,path,notes,uploaded) VALUES(?,?,?,?,?,?,?,?,?)",
                tuple(vs[k].get().strip() for k in ["category","title","link_type","link_name","doc_date","expiry"])+(str(dest),vs["notes"].get(),datetime.now().strftime("%Y-%m-%d %H:%M")))
            w.destroy();self.refresh_all();messagebox.showinfo("Yüklendi","Belge yerel arşive kopyalandı.")
        except Exception as ex:messagebox.showerror("Hata",str(ex),parent=w)
    ttk.Button(w,text="Evrakı Sisteme Kaydet",command=save).grid(row=8,column=1,sticky="e",pady=12)
    self.r.wait_window(w)
 def refresh_docs(self):
    for x in self.doc_tree.get_children():self.doc_tree.delete(x)
    term=self.search.get()
    with db() as c:
        rows=c.execute("SELECT * FROM documents WHERE category LIKE ? OR title LIKE ? OR link_name LIKE ? ORDER BY id DESC",
                       (f"%{term}%",)*3).fetchall()
    for r in rows:self.doc_tree.insert("","end",values=(r["id"],r["category"],r["title"],r["link_type"]+": "+r["link_name"],r["doc_date"],r["expiry"],Path(r["path"]).name,r["uploaded"]))
 def getdoc(self):
    s=self.doc_tree.selection()
    if not s:messagebox.showwarning("Seçim","Arşivden bir belge seçin.");return None
    ident=int(self.doc_tree.item(s[0],"values")[0])
    with db() as c:r=c.execute("SELECT path FROM documents WHERE id=?",(ident,)).fetchone()
    p=Path(r["path"])
    if not p.is_file():messagebox.showerror("Bulunamadı","Dosya arşivde bulunamadı.");return None
    return p
 def opendoc(self):
    p=self.getdoc()
    if p:
        try:
            if os.name=="nt":os.startfile(str(p))
            elif sys.platform=="darwin":subprocess.Popen(["open",str(p)])
            else:subprocess.Popen(["xdg-open",str(p)])
        except Exception as e:messagebox.showerror("Açılamadı",str(e))
 def exportdoc(self):
    p=self.getdoc()
    if p:
        dest=filedialog.asksaveasfilename(initialfile=p.name,defaultextension=p.suffix)
        if dest:
            try:shutil.copy2(p,dest);messagebox.showinfo("Tamam","Belge dışa aktarıldı.")
            except Exception as e:messagebox.showerror("Hata",str(e))
 def build_dash(self):
    p=self.pages["Genel Bakış"]; ttk.Label(p,text="Yönetim Özeti",font=("Segoe UI",17,"bold")).pack(anchor="w",pady=8)
    row=ttk.Frame(p);row.pack(fill="x");self.metrics={}
    for k,l in [("employees","Aktif Çalışan"),("equipment","Aktif Makine/Ekipman"),("overdue","Süresi Geçmiş Tarih"),("docs","Arşiv Belgesi")]:
        b=ttk.LabelFrame(row,text=l,padding=12);b.pack(side="left",fill="x",expand=True,padx=5)
        self.metrics[k]=ttk.Label(b,text="0",font=("Segoe UI",20,"bold"));self.metrics[k].pack(pady=6)
    ttk.Label(p,text="Yaklaşan / Süresi Geçmiş Kontroller",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(18,6))
    self.alerts=self.tree(p,["kind","name","date","state"],["Kayıt Türü","Konu","Tarih","Durum"],[200,400,140,180])
    ttk.Label(p,text="Uyarılar girilen tarihlere göre hesaplanır. Yasal periyot ve uygulanabilirlik işyerine/ekipmana göre yetkili kullanıcı tarafından doğrulanmalıdır.",foreground="#8a4b08",wraplength=1100).pack(anchor="w",pady=8)
 def refresh_all(self):
    for t,cols in [("employees",["id","name","tc","dept","job","start_date","status"]),("credentials",["id","employee","kind","doc_no","issue_date","expiry","status"]),("accidents",["id","employee","accident_date","location","notification","report_no","return_date","return_training","status"]),("assignments",["id","person","role","assign_date","end_date","method","status"]),("equipment",["id","code","name","kind","dept","qty","last_check","next_check","status"]),("measurements",["id","kind","area","point","measure_date","next_date","provider","report_no","status"])]:
        tree=getattr(self,t+"_tree")
        for x in tree.get_children():tree.delete(x)
        with db() as c:rows=c.execute(f"SELECT * FROM {t} ORDER BY id DESC").fetchall()
        for r in rows:tree.insert("","end",values=tuple(r[k] for k in cols))
    self.refresh_docs();self.refresh_dash()
 def refresh_dash(self):
    with db() as c:
        counts={"employees":c.execute("SELECT COUNT(*) FROM employees WHERE status='Aktif'").fetchone()[0],
        "equipment":c.execute("SELECT COUNT(*) FROM equipment WHERE status='Aktif'").fetchone()[0],
        "docs":c.execute("SELECT COUNT(*) FROM documents").fetchone()[0]}
        eq=c.execute("SELECT name,next_check FROM equipment WHERE next_check<>'' AND status='Aktif'").fetchall()
        ms=c.execute("SELECT kind,next_date FROM measurements WHERE next_date<>''").fetchall()
    today=date.today();alerts=[]
    for kind,name,d in [("Makine/Ekipman",r["name"],r["next_check"]) for r in eq]+[("Ortam Ölçümü",r["kind"],r["next_date"]) for r in ms]:
        try:
            dt=datetime.strptime(d,"%Y-%m-%d").date()
            if dt<today:alerts.append((kind,name,d,"Süresi Geçmiş"))
            elif (dt-today).days<=30:alerts.append((kind,name,d,"30 gün içinde"))
        except:pass
    counts["overdue"]=sum(1 for a in alerts if a[3]=="Süresi Geçmiş")
    for k,v in counts.items():self.metrics[k].config(text=str(v))
    for x in self.alerts.get_children():self.alerts.delete(x)
    for a in sorted(alerts,key=lambda x:x[2]):self.alerts.insert("","end",values=a)
 def backup(self):
    dest=BACK/(datetime.now().strftime("isg_pro_yedek_%Y%m%d_%H%M%S.db"))
    try:
        with db() as c:
            target=sqlite3.connect(dest);c.backup(target);target.close()
        messagebox.showinfo("Yedek","Veritabanı yedeği alındı:\n"+str(dest))
    except Exception as e:messagebox.showerror("Yedekleme Hatası",str(e))

if __name__=="__main__":
 init();root=tk.Tk();app=App(root);root.mainloop()
