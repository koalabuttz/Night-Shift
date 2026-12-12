"""Use native SID frequency, gate and waveform changes to synthesize a preview.
The sound is an interpretation of the three voices, not a SID chip emulation."""
from pathlib import Path
import json,subprocess,wave,math
import numpy as np
from PIL import Image
import tempfile
out=Path('Night-Shift-Footwork.mp4')
regs=np.array(json.loads(Path('proof/audio.json').read_text()))
rate=48000;per=rate//25
rng=np.random.default_rng(1982)
waves=np.zeros(len(regs)*per)
for i in range(3):
 base=i*7
 f=(regs[:,base]+256*regs[:,base+1])*.05873
 gate=(regs[:,base+4]&1).astype(float)
 hz=np.repeat(f,per)
 ph=(np.cumsum(hz)/rate)%1
 env=np.repeat(gate,per)
 env=np.convolve(env,np.ones(850)/850,mode='same')
 if i==0:
    voice=((ph<.5).astype(float)-.5)*.64+.27*np.sin(ph*math.tau*2)+.15*np.sin(ph*math.tau*3)
    voice=np.convolve(voice,np.ones(10)/10,mode='same')
    waves+=voice*env*.43
 elif i==1:
    noise=rng.uniform(-1,1,len(waves))
    v=np.convolve(noise,np.ones(18)/4.25,mode='same')
    v-=np.convolve(v,np.ones(80)/80,mode='same')
    waves+=np.where(hz>400,noise*.095,v*.27)*env
 else:
    voice=2*np.abs(ph*2-1)-1
    waves+=.17*voice*env
waves[:1200]*=np.linspace(0,1,1200)
waves[-8500:]*=np.linspace(1,0,8500)
with wave.open('sound.wav','wb') as w:
 w.setparams((1,2,rate,0,'NONE','uncompressed'));w.writeframes((np.clip(waves*1.15,-1,1)*32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','320x200','-r','25','-i','tape.rgba','-i','sound.wav','-vf','scale=1280:800:flags=neighbor,format=yuv420p','-vcodec','libx264','-threads','4','-crf','15','-preset','fast','-acodec','aac','-b:a','128k','-movflags','+faststart','-shortest',str(out)],check=True)
j=np.memmap('tape.rgba',mode='r',dtype='uint8',shape=(len(regs),200,320,4))
sheet=Image.new('RGB',(960,1000))
for n,k in enumerate([0,26,42,67,96,104,119,154,180,200,275,310,343,370,400]):
 sheet.paste(Image.fromarray(j[k]),(n%3*320,n//3*200))
sheet.save('tour.png')
