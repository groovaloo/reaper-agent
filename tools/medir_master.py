# Mede LUFS integrado, true peak aprox. e crest de um WAV. Uso: medir_master.py ficheiro.wav
import sys, soundfile as sf, numpy as np, pyloudnorm as pyln
x,sr=sf.read(sys.argv[1]); m=pyln.Meter(sr); l=m.integrated_loudness(x)
pk=np.abs(x).max(); up=np.abs(np.stack([np.interp(np.arange(0,len(x)-1,0.25),np.arange(len(x)),x[:,c]) for c in range(x.shape[1])],1)).max() if len(x)<5e6 else pk
print(f"LUFS {l:.2f} | pico amostra {20*np.log10(pk):.2f} dBFS | duração {len(x)/sr:.1f} s | crest {20*np.log10(pk/np.sqrt((x**2).mean())):.1f} dB")
