from pathlib import Path
import sys,os,shutil,zipfile,tempfile,subprocess
root=Path(__file__).resolve().parent
out=root/'outputs'
dest=Path(sys.argv[1]).resolve()
dest.mkdir(exist_ok=True,parents=True)
base=Path(sys.base_prefix)
site=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(sys.prefix)/'Lib/site-packages'
assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32
tmp=tempfile.TemporaryDirectory()
stage=Path(tmp.name)
d=stage/'WushuOracle-Lite'
app=d/'app'
rt=d/'runtime'
app.mkdir(parents=True)
rt.mkdir()
shutil.copyfile(root/'LICENSE',d/'LICENSE')
for n in 'Oracle.ico battle.demo market.demo 55项祝福说明.html recognition.py deckreader.py handrules.py live.py planner.py reminder.py rules.py session15.py settings.py shopguide.py strategy.py backs.npz blessings.npz features.npz hand11.npz ranks.npz remind.npz shop19.npz status15.npz table.npz turns.npz wiki_shapes.npz'.split():
 shutil.copyfile(out/n,app/n)
guide=(root/'使用说明.txt').read_text('utf-8-sig').splitlines()
guide[2:4]=['1. Windows 10 / 11 x64。完整解压到可写目录，保留 app 和 runtime 文件夹。','2. 双击「巫数先知.exe」。无需安装 Python 或 OBS，首次启动也可离线使用。']
(d/'快速开始.txt').write_text('\r\n'.join(guide),'utf-8-sig',newline='')
for n in ['Observer.cs','Brand.cs','Options.cs']:
 s=(out/n).read_text('utf-8-sig')
 s=s.replace('string app=AppDomain.CurrentDomain.BaseDirectory;', 'string app=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"app");').replace(r'..\work\venv\Scripts\python.exe',r'..\runtime\python.exe').replace('-X utf8','-B -X utf8').replace('首次使用请先运行外层目录的 Start.cmd。','缺少运行文件，请完整解压后再启动。').replace('需要初始化','文件不完整')
 s=s.replace('if(own)Application.Run(new Desk());','''if(own){
 var dir=AppDomain.CurrentDomain.BaseDirectory;
 if(!File.Exists(Path.Combine(dir,"app","live.py")) || !File.Exists(Path.Combine(dir,"runtime","python.exe"))){MessageBox.Show("请完整解压压缩包，保留 app 和 runtime 文件夹。");return;}
 try{Directory.CreateDirectory(Path.Combine(dir,"work"));}catch(Exception){MessageBox.Show("请解压到可写目录，例如桌面。");return;}
 Application.Run(new Desk());}''')
 (stage/n).write_text(s,'utf-8-sig')
csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
cmd=[csc,'/nologo','/codepage:65001','/target:winexe','/platform:x64','/win32icon:'+str(app/'Oracle.ico'),'Observer.cs','Brand.cs','Options.cs']
subprocess.run(cmd[:-3]+['/out:'+str(d/'巫数先知.exe')]+cmd[-3:],cwd=stage,check=True)
for n in 'LICENSE.txt python.exe python3.dll python312.dll vcruntime140.dll vcruntime140_1.dll'.split():
 shutil.copyfile(base/n,rt/n)
(rt/'python312._pth').write_text('python312.zip\n.\nDLLs\nLib/site-packages\n../app\n','ascii')
with zipfile.ZipFile(rt/'python312.zip','w',zipfile.ZIP_DEFLATED) as z:
 for folder,dirs,files in os.walk(base/'Lib'):
  dirs[:]=[i for i in dirs if i not in 'site-packages __pycache__ tests test idlelib ensurepip turtledemo venv'.split()]
  for i in files:
   p=Path(folder)/i
   if i.endswith('.py'): z.write(p,p.relative_to(base/'Lib'))
shutil.copytree(base/'DLLs',rt/'DLLs',ignore=shutil.ignore_patterns('*test*','_msi.pyd'))
for n in ['tcl8.6','tk8.6','tcl8']:
 shutil.copytree(base/'tcl'/n,rt/'tcl'/n,ignore=shutil.ignore_patterns('demos','*.lib'))
for n in ['numpy','numpy.libs','cv2']:
 shutil.copytree(site/n,rt/'Lib/site-packages'/n,ignore=shutil.ignore_patterns('__pycache__','tests','*.pyi','opencv_videoio_ffmpeg*.dll','*.xml'))
shutil.copytree(next(site.glob('numpy-*.dist-info/licenses')),rt/'numpy-licenses')
zipname=dest/'WushuOracle-Lite-win-x64.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in sorted(d.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(stage))
with zipfile.ZipFile(zipname) as z:
 assert z.testzip() is None
 print(len(z.namelist()),zipname.stat().st_size,sum(i.file_size for i in z.infolist()))
tmp.cleanup()


