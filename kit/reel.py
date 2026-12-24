# -*- coding: utf-8 -*-
"""Kit de reels de MUBA. Uso: python reel.py guion.json [check|preview|render]
check: valida el guion. preview: genera las pantallas y una hoja de contacto.
render: genera el MP4 final 1080x1920 con música original sintetizada."""
import os, sys, json, base64, subprocess, re, hashlib
BASE=os.path.dirname(os.path.abspath(__file__))
W,H=1080,1920; SAFE_TOP,SAFE_H=235,1245
BG,ACC,WHITE,MUTED="#0B1619","#5EF5DE","#F7F8F5","#8AA0A0"
def b64(p): return base64.b64encode(open(p,"rb").read()).decode()
LOGO="data:image/svg+xml;base64,"+b64(BASE+"/iso.svg")
def face(fam,file,wt): return f"@font-face{{font-family:'{fam}';src:url(data:font/otf;base64,{b64(BASE+'/fonts/'+file)}) format('opentype');font-weight:{wt}}}"
FONTS="".join([face("MubaD","InterDisplay-Regular.otf","400 499"),face("MubaD","InterDisplay-Medium.otf","500 599"),
               face("MubaD","InterDisplay-SemiBold.otf","600 699"),face("MubaD","InterDisplay-Bold.otf","700 900"),face("MubaT","Inter-Regular.otf","400 900")])
CSS=FONTS+f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;background:{BG};overflow:hidden}}
body{{font-family:'MubaD',sans-serif;color:{WHITE};-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}}
.frame{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
.glow{{position:absolute;width:1200px;height:1200px;border-radius:50%;background:radial-gradient(circle,rgba(94,245,222,0.11) 0%,rgba(94,245,222,0) 64%);top:-200px;right:-420px}}
.glow2{{position:absolute;width:1000px;height:1000px;border-radius:50%;background:radial-gradient(circle,rgba(94,245,222,0.06) 0%,rgba(94,245,222,0) 66%);bottom:-320px;left:-360px}}
.stage{{position:absolute;top:{SAFE_TOP}px;left:0;width:{W}px;height:{SAFE_H}px;padding:70px 84px;display:flex;flex-direction:column}}
.top{{display:flex;align-items:center;gap:14px}} .top img{{height:41px;width:auto}}
.top span{{font-size:26px;font-weight:700;letter-spacing:0.17em}}
.mid{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.num{{font-weight:700;line-height:0.96;letter-spacing:-0.045em;color:{ACC};white-space:nowrap}}
.num span{{font-size:0.46em;font-weight:450;letter-spacing:-0.01em;padding:0 0.22em}}
.cap{{font-size:56px;font-weight:450;line-height:1.3;letter-spacing:-0.015em;margin-top:34px}}
.cap b{{font-weight:650}} .cap.hide{{opacity:0}}
.lead{{font-size:88px;font-weight:650;line-height:1.08;letter-spacing:-0.03em;margin-top:22px}}
.lead+.cap{{font-size:46px;margin-top:30px}}
.big{{font-size:78px;font-weight:600;line-height:1.18;letter-spacing:-0.025em}}
.dim{{color:{MUTED}}} .acc{{color:{ACC}}}
.kick{{font-size:40px;font-weight:500;color:{MUTED};letter-spacing:-0.01em;margin-bottom:30px}}
.it{{display:flex;gap:26px;align-items:flex-start;padding:24px 0;border-top:1px solid rgba(247,248,245,0.1)}}
.it .dot{{width:15px;height:15px;border-radius:50%;background:{ACC};margin-top:22px;flex:none}}
.it h3{{font-size:54px;font-weight:600;line-height:1.15;letter-spacing:-0.02em}} .it.off{{opacity:0.12}}
.src{{font-family:'MubaT',sans-serif;font-size:23px;color:{MUTED};letter-spacing:0.03em;line-height:1.45;border-top:1px solid rgba(247,248,245,0.1);padding-top:20px;padding-right:90px}}
.end{{display:flex;flex-direction:column;align-items:flex-start}}
.end img{{height:149px;width:auto;margin-bottom:46px}}
.end .t{{font-size:92px;font-weight:700;letter-spacing:0.12em}}
.end .s{{font-size:46px;color:{ACC};margin-top:16px;letter-spacing:-0.01em;line-height:1.25}}
.end .u{{font-family:'MubaT',sans-serif;font-size:36px;color:{MUTED};margin-top:44px}}
"""
# Estilo claro: fondo marfil, texto oscuro, verde profundo y barra turquesa a la izquierda. Se elige con "theme": "claro" en el guion.
INK,ACC2,MUTED2,PAPER="#0B1619","#0A7F6C","#586868","#F3F5F1"
CSS+=f"""
body.claro,body.claro .frame{{background:{PAPER};color:{INK}}}
.claro .glow{{background:radial-gradient(circle,rgba(94,245,222,0.42) 0%,rgba(94,245,222,0) 64%)}}
.claro .glow2{{background:radial-gradient(circle,rgba(10,127,108,0.12) 0%,rgba(10,127,108,0) 66%)}}
.claro .num,.claro .acc,.claro .end .s{{color:{ACC2}}}
.claro .dim,.claro .kick,.claro .src,.claro .end .u{{color:{MUTED2}}}
.claro .src,.claro .it{{border-top-color:rgba(11,22,25,0.14)}}
.claro .it .dot{{background:{ACC2}}}
.claro .mid{{border-left:12px solid {ACC};padding-left:46px;flex:none;margin:auto 0}}
.claro .top{{margin-bottom:0}}
"""
THEME="oscuro"
TOP=f'<div class="top"><img src="{LOGO}"><span>MUBA</span></div>'
def page(inner): return f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head><body class="{THEME}"><div class="frame"><div class="glow"></div><div class="glow2"></div><div class="stage">{inner}</div></div></body></html>'
def numfs(num):
    n=len(re.sub(r"<[^>]+>","",num)); return 208 if n<=7 else 176 if n<=9 else 150 if n<=10 else 134 if n<=11 else 118
def build(G):
    """Devuelve lista de (nombre, html, segundos, transición)."""
    src=G.get("source",""); out=[]
    for i,s in enumerate(G["slides"]):
        t=s["type"]; kick=f'<div class="kick">{s["kick"]}</div>' if s.get("kick") else ""
        foot=f'<div class="src">{src}</div>' if (src and s.get("src",t in("data","list"))) else ""
        hold=float(s.get("hold",3.0)); first=(i==0)
        if t=="data":
            def d(show): return page(f'{TOP}<div class="mid">{kick}<div class="num" style="font-size:{s.get("fs") or numfs(s["num"])}px">{s["num"]}</div>{('<div class="lead">'+s["lead"]+'</div>') if s.get("lead") else ""}<div class="cap{"" if show else " hide"}">{s["cap"]}</div></div>{foot}')
            out.append((f"s{i:02d}a",d(False),0.7 if first else 0.8,None if first else 0.40)); out.append((f"s{i:02d}b",d(True),hold,0.25))
        elif t=="statement":
            out.append((f"s{i:02d}",page(f'{TOP}<div class="mid">{kick}<div class="big"{(' style="font-size:%spx;line-height:1.0"'%s["fs"]) if s.get("fs") else ""}>{s["html"]}</div></div>{foot}'),hold,None if first else 0.40))
        elif t=="list":
            n=len(s["items"])
            for j in range(1,n+1):
                its="".join(f'<div class="it{"" if k<j else " off"}"><div class="dot"></div><h3>{x}</h3></div>' for k,x in enumerate(s["items"]))
                out.append((f"s{i:02d}_{j}",page(f'{TOP}<div class="mid">{kick}{its}</div>{foot}'),(1.5 if j==1 else hold if j==n else 1.0),(None if first and j==1 else 0.40 if j==1 else 0.25)))
        elif t=="end":
            out.append((f"s{i:02d}",page(f'<div class="mid end"><img src="{LOGO}"><div class="t">MUBA</div><div class="s">{s["s"]}</div><div class="u">{s.get("u","muba.ar")}</div></div>'),float(s.get("hold",3.4)),0.40))
        else: raise SystemExit(f"tipo de pantalla desconocido: {t}")
    return out
def check(G):
    errs=[]; txt=json.dumps(G,ensure_ascii=False)
    for bad,why in (("—","raya larga"),("·","punto medio")):
        if bad in txt: errs.append(f"hay {why} en el guion")
    S=G.get("slides",[])
    if not S or S[-1]["type"]!="end": errs.append("la última pantalla tiene que ser de tipo end")
    if not G.get("source"): errs.append("falta source (fuente con fecha)")
    if not G.get("slug") or not G.get("filename"): errs.append("faltan slug o filename")
    if S and S[0]["type"] not in("data","statement"): errs.append("la primera pantalla tiene que ser data o statement")
    if S and S[0]["type"]=="data":
        ld=re.sub(r"<[^>]+>","",S[0].get("lead","")).split()
        if not 2<=len(ld)<=6: errs.append("la portada (primera pantalla data) necesita \"lead\" de 2 a 6 palabras, que junto al número diga de qué se trata sin leer nada más (por ejemplo num \"$66.000\" y lead \"pierde una cama vacía por día\")")
    if S and S[0]["type"]=="statement" and len(re.sub(r"<[^>]+>","",S[0]["html"]).split())>12: errs.append("la portada de tipo statement no puede pasar de 12 palabras")
    tot=0
    for nm,_,h,tr in build(G): tot+=h-(tr or 0)
    if not 18<=tot<=45: errs.append(f"duración {tot:.1f}s fuera de 18 a 45 s")
    print(f"duración estimada: {tot:.1f}s; pantallas: {len(S)}")
    if errs: print("ERRORES:\n- "+"\n- ".join(errs)); sys.exit(1)
    print("guion OK")
def shots(G,out):
    from playwright.sync_api import sync_playwright
    seq=build(G); os.makedirs(out+"/png",exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={"width":W,"height":H})
        for nm,html,_,_ in seq:
            f=f"{out}/png/{nm}.html"; open(f,"w",encoding="utf-8").write(html)
            pg.goto("file://"+os.path.abspath(f)); pg.wait_for_timeout(250)
            # control de desborde: el número no puede salirse del cuadro
            ov=pg.evaluate("()=>{const n=document.querySelector('.num');const st=document.querySelector('.stage');let bad=[];if(n&&n.getBoundingClientRect().right>1080-60)bad.push('num');const m=document.querySelector('.mid');if(m&&m.scrollHeight>m.clientHeight+2)bad.push('alto');return bad}")
            if ov: print(f"AVISO desborde en {nm}: {ov}")
            pg.screenshot(path=f"{out}/png/{nm}.png")
        b.close()
    return seq
def contact(seq,out):
    from PIL import Image
    ims=[Image.open(f"{out}/png/{nm}.png").resize((270,480)) for nm,_,_,_ in seq]
    cols=5; rows=(len(ims)+cols-1)//cols; s=Image.new("RGB",(270*cols,480*rows),(0,0,0))
    for i,im in enumerate(ims): s.paste(im,((i%cols)*270,(i//cols)*480))
    s.save(out+"/contacto.png"); print("hoja de contacto:",out+"/contacto.png")
def render(G,seq,out):
    FPS=30; cmd=["ffmpeg","-y","-loglevel","error"]
    for nm,_,h,_ in seq: cmd+=["-loop","1","-framerate",str(FPS),"-t",str(h),"-i",f"{out}/png/{nm}.png"]
    filt=[]; acc=seq[0][2]; prev="[0:v]"; st={seq[0][0]:0.0}
    for i in range(1,len(seq)):
        nm,h,tr=seq[i][0],seq[i][2],seq[i][3]; o=f"[x{i}]"
        filt.append(f"{prev}[{i}:v]xfade=transition=fade:duration={tr}:offset={acc-tr:.3f}{o}"); st[nm]=acc-tr; acc=acc+h-tr; prev=o
    TOTAL=acc
    filt.append(f"{prev}fade=t=out:st={TOTAL-0.7:.3f}:d=0.7:c={"0xF3F5F1" if THEME=="claro" else "black"},format=yuv420p[v]")
    mudo=out+"/mudo.mp4"
    cmd+=["-filter_complex",";".join(filt),"-map","[v]","-r",str(FPS),"-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",mudo]
    assert subprocess.run(cmd).returncode==0
    # marcas para la música: golpes en las primeras pantallas, giro en el primer statement tras los datos, marca en la penúltima
    S=G["slides"]; starts=[]
    for i,s in enumerate(S):
        k=[n for n in st if n.startswith(f"s{i:02d}")][0]; starts.append(st[k])
    datos=[i for i,s in enumerate(S) if s["type"] in("data","list")]
    turn_i=next((i for i,s in enumerate(S) if s["type"]=="statement" and datos and i>datos[-1]),max(1,len(S)-3))
    hits=[0.15]+[starts[i]+0.1 for i in range(1,min(turn_i,4))]
    T=dict(TOTAL=TOTAL,HITS=hits,TURN=starts[turn_i]+0.1,BRAND=starts[max(turn_i+1,len(S)-2)]+0.1,ARP=starts[1] if len(S)>1 else 1.0,
           SEED=int(hashlib.sha1(G["slug"].encode()).hexdigest()[:6],16))
    json.dump(T,open(out+"/t.json","w"))
    assert subprocess.run([sys.executable,BASE+"/musica.py",out]).returncode==0
    final=f'{out}/{G["filename"]}.mp4'
    assert subprocess.run(["ffmpeg","-y","-loglevel","error","-i",mudo,"-i",out+"/musica.wav","-map","0:v","-map","1:a","-c:v","copy",
        "-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:a","aac","-b:a","128k","-ar","48000","-shortest","-movflags","+faststart",final]).returncode==0
    print("FINAL:",final,f"{TOTAL:.2f}s")
if __name__=="__main__":
    gp=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else "check"
    G=json.load(open(gp,encoding="utf-8")); THEME=G.get("theme","oscuro")
    if THEME not in("oscuro","claro"): raise SystemExit("theme tiene que ser oscuro o claro")
    out=os.path.join(os.path.dirname(os.path.abspath(gp)),"out_"+G.get("slug","reel"))
    check(G)
    if mode in("preview","render"):
        seq=shots(G,out); contact(seq,out)
        if mode=="render": render(G,seq,out)
