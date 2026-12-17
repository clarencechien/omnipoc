import librosa, numpy as np
y,sr=librosa.load("audio/song.mp3",sr=22050)
H,P=librosa.effects.hpss(y)
S=np.abs(librosa.stft(H,n_fft=2048,hop_length=512)); f=librosa.fft_frequencies(sr=sr,n_fft=2048)
band=S[(f>300)&(f<3400)].sum(0); flat=librosa.feature.spectral_flatness(S=S)[0]
t=librosa.frames_to_time(np.arange(S.shape[1]),sr=sr,hop_length=512)
bt=np.load("beats.npy"); bars=bt[::4]
for i in range(len(bars)-1):
    m=(t>=bars[i])&(t<bars[i+1]); print(f"{i:3d} {bars[i]:6.1f} {'#'*int(band[m].mean()/band.mean()*25)}")
