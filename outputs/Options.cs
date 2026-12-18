using System;
using System.Drawing;
using System.Windows.Forms;
using System.IO;

class Options:Form{
 public int Mode;
 public string Model="",Endpoint="",Token="",LocalModel="qwen3.5:9b-q4_K_M",LocalUrl="http://127.0.0.1:11434";
 public bool PreferLeft; public int Alpha=96;
 RadioButton[] modes=new RadioButton[3];
 TextBox address,model,password;
 Label note;
 CheckBox side,full; public bool Full;
 TrackBar opacity;
 int current;
 string file=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"preferences.ini");
 void Caption(string name,int y){Controls.Add(new Label{Text=name,Bounds=new Rectangle(25,y,108,32),ForeColor=Brand.Dim});}
 TextBox Input(string name,int y){
  Caption(name,y);
  var b=new TextBox{Bounds=new Rectangle(140,y-2,362,30),BackColor=Brand.Tile,ForeColor=Brand.White,BorderStyle=BorderStyle.FixedSingle};Controls.Add(b);return b;
 }
 public Options(){
  Text="巫数先知  /  偏好设置";ClientSize=new Size(530,492);BackColor=Brand.Ink;ForeColor=Brand.White;Font=new Font("Microsoft YaHei UI",11);
  FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=MinimizeBox=false;StartPosition=FormStartPosition.CenterParent;

  try{
   var lines=File.ReadAllLines(file);if(lines.Length==6){
    LocalUrl=lines[0];LocalModel=lines[1];PreferLeft=lines[2]=="1";Alpha=Math.Max(65,Math.Min(100,int.Parse(lines[3])));Mode=lines[4]=="1"?1:0;Full=lines[5]=="full";
   }
  }catch{}
  Caption("分析方式",26);
  int i=0;
  foreach(string n in new[]{"本地规则","Ollama","API"}){
   int id=i;
   modes[i]=new RadioButton{Text=n,Bounds=new Rectangle(140+i*125,20,118,32),ForeColor=Brand.Key};Controls.Add(modes[i]);
   modes[i].CheckedChanged+=(s,e)=>{if(modes[id].Checked)Switch(id);};i++;
  }
  address=Input("服务地址",78);model=Input("模型名称",125);password=Input("API Key",172);password.UseSystemPasswordChar=true;
  note=new Label{Bounds=new Rectangle(25,215,480,68),ForeColor=Brand.Key};Controls.Add(note);
  Caption("悬浮窗",296);
  side=new CheckBox{Text="优先放左侧，空间不足时自动换边",Bounds=new Rectangle(140,290,368,34)};Controls.Add(side);
  Caption("不透明度",345);
  opacity=new TrackBar{Minimum=65,Maximum=100,TickFrequency=5,Bounds=new Rectangle(135,340,364,50)};Controls.Add(opacity);
  full=new CheckBox{Text="显示完整面板（对手明细、祝福和构筑）",Bounds=new Rectangle(25,383,483,32)};Controls.Add(full);
  var ok=new Button{Text="保存设置",FlatStyle=FlatStyle.Flat,ForeColor=Brand.Ink,BackColor=Brand.Key,Bounds=new Rectangle(351,422,151,44)};
  ok.FlatAppearance.BorderSize=0;ok.Click+=(s,e)=>SaveMode();Controls.Add(ok);
  Controls.Add(new Label{Text="API 地址和密钥仅本次启动有效",Bounds=new Rectangle(25,432,325,35),ForeColor=Brand.Dim});
  FormClosing+=(s,e)=>{if(DialogResult!=DialogResult.OK)DialogResult=DialogResult.Cancel;};
 }
 string[] urls=new string[3],models=new string[3];
 void Switch(int id){
  if(current>=0){urls[current]=address.Text;models[current]=model.Text;}
  current=id;address.Text=urls[id];model.Text=models[id];address.Enabled=model.Enabled=id!=0;password.Enabled=id==2;
  note.Text=new[]{"不需要 AI 或联网。使用本地规则给出抽牌、购物和构筑建议。","填写本机 Ollama 地址和已安装的模型名。模型离线时自动使用本地规则。","填兼容 Chat Completions 的地址（含 /v1）。开启建议后会自动发送牌局数据，不发截图。服务商可能按次收费。"}[id];
 }
 public void Setup(Form owner){
  current=-1;urls=new[]{"",LocalUrl,Endpoint};models=new[]{"",LocalModel,Model};
  password.Text=Token;full.Checked=Full;side.Checked=PreferLeft;opacity.Value=Alpha;
  if(modes[Mode].Checked)Switch(Mode);else modes[Mode].Checked=true;
  ShowDialog(owner);password.Clear();
 }
 void SaveMode(){
  string url=address.Text.Trim().TrimEnd('/'),name=model.Text.Trim();Uri u;
  if(current!=0&&(!Uri.TryCreate(url,UriKind.Absolute,out u)||u.UserInfo!=""||u.Query!=""||u.Fragment!=""||name==""||
    (u.Scheme!="https"&&!(u.IsLoopback&&u.Scheme=="http"))||(current==1&&!u.IsLoopback))){
   MessageBox.Show(this,"请检查服务地址和模型名。远程地址须使用 HTTPS，本地 Ollama 仅连接本机。");return;
  }
  if(current==1){LocalUrl=url;LocalModel=name;}
  if(current==2){Endpoint=url;Model=name;Token=password.Text.Trim();}else Token="";
  Mode=current;Full=full.Checked;PreferLeft=side.Checked;Alpha=opacity.Value;
  try{File.WriteAllLines(file,new[]{LocalUrl,LocalModel,PreferLeft?"1":"0",Alpha.ToString(),Mode==1?"1":"0",Full?"full":""});}catch{MessageBox.Show(this,"设置仅在本次启动有效。");}
  DialogResult=DialogResult.OK;Hide();
 }
 public void Apply(System.Diagnostics.ProcessStartInfo info){
  if(Mode==0)return;
  info.EnvironmentVariables["ORACLE_MODE"]=Mode==2?"api":"local";
  info.EnvironmentVariables["ORACLE_URL"]=Mode==2?Endpoint:LocalUrl;
  info.EnvironmentVariables["ORACLE_MODEL"]=Mode==2?Model:LocalModel;
  if(Mode==2)info.EnvironmentVariables["ORACLE_TOKEN"]=Token;
 }
}

