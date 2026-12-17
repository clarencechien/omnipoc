import librosa, numpy as np, sys
y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
bt = librosa.frames_to_time(beats, sr=sr)
print("tempo", tempo, "nbeats", len(bt), "first beats", np.round(bt[:8],2))
rms = librosa.feature.rms(y=y)[0]; t = librosa.frames_to_time(np.arange(len(rms)), sr=sr)
for s in range(0, int(t[-1])+1, 4):
    m = rms[(t>=s)&(t<s+4)].mean(); print(f"{s:4d}s {'#'*int(m*150)}")
# structural segmentation
chroma = librosa.feature.chroma_cqt(y=y, sr=sr); mf = librosa.feature.mfcc(y=y, sr=sr)
feat = np.vstack([librosa.util.sync(chroma, beats), librosa.util.sync(mf, beats)])
bounds = librosa.segment.agglomerative(feat, 14)
print("segments", np.round(librosa.frames_to_time(beats[np.clip(bounds,0,len(beats)-1)], sr=sr),1))
np.save("beats.npy", bt)
