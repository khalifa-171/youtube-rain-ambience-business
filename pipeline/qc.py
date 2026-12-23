"""qc.py file.mp4 : codec/size/duration, loudness, loop-seam test for picture and sound"""
import sys,subprocess as sp,json,numpy as np,re
for f in sys.argv[1:]:
    j=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',f])); v,a=[next(s for s in j['streams'] if s['codec_type']==t) for t in('video','audio')]
    W,H=v['width'],v['height']; w,h=W//4,H//4
    r=sp.run(['ffmpeg','-v','error','-i',f,'-t','60','-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout; X=np.frombuffer(r,np.uint8).reshape(-1,h,w).astype(np.int16)
    d=np.abs(np.diff(X,axis=0)).mean((1,2)); seam=np.abs(X[0]-X[-1]).mean()
    e=sp.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-vn','-f','null','-'],capture_output=True,text=True).stderr; I=re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]; P=re.findall(r'Peak:\s+(-?[\d.]+)',e)[-1]
    print(f"{f.split('/')[-1]}: {W}x{H} {v['codec_name']} {v['avg_frame_rate']} {float(j['format']['duration']):.2f}s {int(j['format']['size'])/1e6:.1f}MB | {a['codec_name']} {a['sample_rate']}Hz {I} LUFS peak {P} dB | frame-change avg {d.mean():.2f} max {d.max():.2f} seam {seam:.2f} -> {'LOOP OK' if seam<=d.max()*1.15 else 'SEAM VISIBLE'} | {'SOUND OK' if float(P)<=-.5 else 'SOUND PEAK TOO HIGH'}")
