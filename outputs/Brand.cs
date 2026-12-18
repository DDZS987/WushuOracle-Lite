using System;
using System.Drawing;
using System.IO;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Windows.Forms;

static class Brand {
 public static readonly Color Ink=Color.FromArgb(17,19,22),Tile=Color.FromArgb(30,33,38),Key=Color.FromArgb(255,223,36),White=Color.FromArgb(244,245,242),Dim=Color.FromArgb(171,179,188),Line=Color.FromArgb(61,66,74),Green=Color.FromArgb(103,236,172),Red=Color.FromArgb(255,118,92);
 public static void Box(Graphics g,Color c,int x,int y,int w,int h){using(var b=new SolidBrush(c))g.FillRectangle(b,x,y,w,h);}
 public static void Type(Graphics g,string t,int x,int y,int w,int size,Color c,bool bold=false,bool mono=false){
  using(var f=new Font(mono?"Consolas":"Microsoft YaHei UI",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
  TextRenderer.DrawText(g,t,f,new Rectangle(x,y,w,size+12),c,TextFormatFlags.SingleLine|TextFormatFlags.NoPrefix|TextFormatFlags.EndEllipsis|TextFormatFlags.NoPadding);
 }
 public static void Stripes(Graphics g,int x,int y,int n,Color c){
  using(var p=new Pen(c,4))for(int i=0;i<n;i++)g.DrawLine(p,x+i*9,y+11,x+i*9+5,y);
 }
 public static void Mark(Graphics g,float x,float y,float size){
  var state=g.Save();g.SmoothingMode=SmoothingMode.AntiAlias;g.TranslateTransform(x,y);g.ScaleTransform(size/100,size/100);
  using(var yellow=new SolidBrush(Key))using(var black=new SolidBrush(Ink)){
   g.FillPolygon(yellow,new[]{new Point(3,3),new Point(79,3),new Point(97,21),new Point(97,97),new Point(21,97),new Point(3,79)});
   g.FillPolygon(black,new[]{new Point(9,50),new Point(50,19),new Point(91,50),new Point(50,81)});
   g.FillEllipse(yellow,29,29,42,42);g.FillEllipse(black,36,36,28,28);
   g.FillPolygon(yellow,new[]{new Point(50,39),new Point(57,50),new Point(50,61),new Point(43,50)});
   g.FillRectangle(black,12,12,16,5);g.FillRectangle(black,72,83,16,5);
  }
  g.Restore(state);
 }
 public static void Panel(Graphics g,int x,int y,int w,int h,string id,string name){
  Box(g,Tile,x,y,w,h);Box(g,Key,x,y,3,20);
  Type(g,id,x+18,y+17,36,15,Key,true,true);Type(g,name,x+54,y+11,w-68,18,White,true);
 }
}
