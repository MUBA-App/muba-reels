# -*- coding: utf-8 -*-
"""Pista original sintetizada desde cero, sin material de terceros."""
import numpy as np, wave, os, json, sys
BASE=sys.argv[1]
T=json.load(open(BASE+"/t.json")); TOTAL,HITS,TURN,BRAND,ARP=T["TOTAL"],T["HITS"],T["TURN"],T["BRAND"],T["ARP"]
SEED=T.get("SEED",41)
SR=48000; BPM=[100.0,104.0,108.0,112.0][SEED%4]; TR=2**([0,-2,2,-4,3][SEED%5]/12.0); BEAT=60.0/BPM; N=int(TOTAL*SR); rng=np.random.default_rng(SEED)
L,R=np.zeros(N),np.zeros(N)
def put(buf,t,sig):
    i=int(t*SR)
    if i>=N or i<0: return
    k=min(len(sig),N-i); buf[i:i+k]+=sig[:k]
def st(t,sig,pan=0.0): put(L,t,sig*(1-pan)*0.5); put(R,t,sig*(1+pan)*0.5)
def sub(f,dur,amp,dec=9.0):
    n=int(dur*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.22*np.sin(2*np.pi*f*2*t))*np.exp(-t*dec)*amp
def boom(amp):
    n=int(0.75*SR); t=np.arange(n)/SR; f=95*np.exp(-t*17)+41
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.6)*amp
def tick(amp,dec=70):
    n=int(0.07*SR); t=np.arange(n)/SR
    return np.convolve(rng.normal(0,1,n),np.array([1.,-0.85]),"same")*np.exp(-t*dec)*amp
def rise(dur,amp):
    n=int(dur*SR); t=np.arange(n)/SR; w=np.cumsum(rng.normal(0,1,n)); w/=(np.abs(w).max()+1e-9)
    return w*(t/dur)**2.6*amp
def pad(freqs,dur,amp,atk=0.5):
    n=int(dur*SR); t=np.arange(n)/SR; out=np.zeros(n)
    for j,f in enumerate(freqs):
        w=np.zeros(n)
        for h,ha in ((1,1.0),(2,0.28),(3,0.10)):
            w+=ha*np.sin(2*np.pi*f*h*(1+(rng.random()-0.5)*0.0015)*t+rng.random()*6.28)
        out+=w/(1+j*0.6)
    e=np.minimum(t/atk,1.0)*np.minimum((dur-t)/0.6,1.0).clip(0,1)
    return out*e*amp
def pluck(f,amp,dec=9.0):
    n=int(0.9*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.3*np.sin(2*np.pi*f*2*t))*np.exp(-t*dec)*amp
# Re menor: Dm add9 y Si bemol maj7, alternando cada dos compases
CH=[[f*TR for f in c] for c in [[146.83,220.0,329.63,349.23],[116.54,174.61,220.0,349.23]]]
BAR=BEAT*4; b=0; t0=0.0
while t0<TOTAL:
    amp=0.26 if t0<ARP else (0.34 if t0<BRAND else 0.30)
    st(t0,pad(CH[(b//2)%2],BAR*1.05,amp),pan=0.1 if b%2 else -0.1); t0+=BAR; b+=1
k=0; t=0.0
while t<BRAND-0.25:
    root=CH[((int(t/BAR))//2)%2][0]
    st(t,sub(root/2,0.5,0.42 if k%2==0 else 0.26))
    if k%2==1: st(t+BEAT/2,tick(0.05),pan=0.25)
    t+=BEAT; k+=1
t,i=ARP,0
while t<TURN:
    ch=CH[((int(t/BAR))//2)%2]
    st(t,pluck(ch[(i%3)+1]*2,0.115 if i%2==0 else 0.07),pan=0.3 if i%2 else -0.3); t+=BEAT/2; i+=1
for h in HITS:
    st(h,boom(0.60)); st(max(0.0,h-0.55),rise(0.55,0.12)); st(h,tick(0.10,dec=40))
st(TURN-0.7,rise(0.7,0.15)); st(TURN,boom(0.52)); st(BRAND,boom(0.46))
st(BRAND,pad([f*TR for f in (146.83,220.0,293.66,440.0)],TOTAL-BRAND,0.34,atk=0.25))
mix=np.stack([L,R],axis=1); mix*=0.86/(np.abs(mix).max()+1e-9)
fi,fo=int(0.25*SR),int(1.5*SR)
mix[:fi]*=np.linspace(0,1,fi)[:,None]; mix[-fo:]*=np.linspace(1,0,fo)[:,None]**1.4
with wave.open(BASE+"/musica.wav","w") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype("<i2").tobytes())
