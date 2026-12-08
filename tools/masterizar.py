# Masterização simples: compressor de bus suave (2:1) + ganho + limitador (soft clip) + fade. Uso: masterizar.py entrada.wav saida.wav ganho_dB [hpf_Hz=25]
# hpf_Hz: passa-alto (a 40 Hz tira o sub extremo do final, que faz distorcer o altifalante do telemóvel).
import wave, sys, numpy as np
src,dst,gain=sys.argv[1],sys.argv[2],float(sys.argv[3]); HPF=float(sys.argv[4]) if len(sys.argv)>4 else 25.0
w=wave.open(src); sr=w.getframerate(); ch=w.getnchannels(); raw=w.readframes(w.getnframes())
b=np.frombuffer(raw,np.uint8).reshape(-1,3).astype(np.int32); x=(b[:,0]|(b[:,1]<<8)|(b[:,2]<<16)); x=np.where(x>=1<<23,x-(1<<24),x)/8388608.; x=x.reshape(-1,ch)
# EQ de masterização (fase zero, via FFT): passa-alto 25 Hz, -1.5 dB a 250 Hz, +2 dB de brilho acima de 8 kHz, +1 dB de ar acima de 12 kHz
def eq(x):
    N=len(x); X=np.fft.rfft(x,axis=0); f=np.fft.rfftfreq(N,1/sr)[:,None]
    g=1/np.sqrt(1+(HPF/np.maximum(f,1e-3))**8)             # HPF (por defeito 25 Hz)
    g=g*10**((-1.5*np.exp(-0.5*(np.log2(np.maximum(f,1)/250)/0.7)**2))/20)
    g=g*10**((2.0/(1+(8000/np.maximum(f,1))**2))/20)
    return np.fft.irfft(X*g,N,axis=0)
x=eq(x)
blk=int(sr*0.01); n=len(x)//blk
env=np.sqrt(np.mean((x[:n*blk].reshape(n,blk,ch)**2).mean(2),1))+1e-9; db=20*np.log10(env)
thr,ratio=-24.0,2.0; gr=np.minimum(0,(thr-db)*(1-1/ratio))*-1   # redução desejada (dB, positiva)
a,r=np.exp(-1/3),np.exp(-1/25); s=np.zeros(n); c=0
for i in range(n): c=a*c+(1-a)*gr[i] if gr[i]>c else r*c+(1-r)*gr[i]; s[i]=c
g=np.repeat(10**(-s/20),blk); g=np.concatenate([g,np.full(len(x)-len(g),g[-1])])
y=x*g[:,None]*10**(gain/20)
ceil=0.891; y=np.where(abs(y)>0.7,np.sign(y)*(0.7+(ceil-0.7)*np.tanh((abs(y)-0.7)/(ceil-0.7))),y)
fo=int(2*sr); y[-fo:]*=np.linspace(1,0,fo)[:,None]
print('pico %.3f reducao max %.1f dB media %.1f dB'%(abs(y).max(),s.max(),s.mean()))
q=(np.clip(y,-1,1)*8388607).astype(np.int32); o=np.zeros((len(q),ch,3),np.uint8)
for i in range(3): o[:,:,i]=(q>>(8*i))&255
w2=wave.open(dst,'wb'); w2.setnchannels(ch); w2.setsampwidth(3); w2.setframerate(sr); w2.writeframes(o.tobytes()); w2.close()
