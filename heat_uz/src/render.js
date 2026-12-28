const{chromium}=require('playwright'),{spawn}=require('child_process');const FPS=30,out=process.argv[2];
(async()=>{const b=await chromium.launch();await Promise.all([0,1,2,3].map(async s=>{const p=await b.newPage();p.on('pageerror',e=>{console.log('ERR',e.message);process.exit(1)});await p.goto('file://'+__dirname+'/scene.html');await p.evaluate(()=>ready);
const f=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','17',`${out}/v${s+1}.mp4`],{stdio:['pipe','inherit','inherit']});
for(let i=0;i<150;i++){const d=Buffer.from(await p.evaluate(t=>render(t),s*5+i/FPS+1e-6),'base64');if(!f.stdin.write(d))await new Promise(r=>f.stdin.once('drain',r))}
f.stdin.end();await new Promise(r=>f.on('close',r))}));await b.close()})()
