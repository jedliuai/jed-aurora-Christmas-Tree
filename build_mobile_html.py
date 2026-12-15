#!/usr/bin/env python3
"""
将生成的 cosmic_christmas_tree.mp4 压制为约 6 MB 原生 720p 手机兼容离线 HTML 贺卡。
用法：python build_mobile_html.py [输入MP4路径] [输出HTML路径]
"""
import base64
import os
import subprocess
import sys

in_mp4 = sys.argv[1] if len(sys.argv) > 1 else "cosmic_christmas_tree.mp4"
out_html = sys.argv[2] if len(sys.argv) > 2 else "merry_christmas_card.html"
tmp_mp4 = "_mobile_720p_tmp.mp4"
tmp_jpg = "_poster_tmp.jpg"
log_prefix = "_ff2p_tmp"

if not os.path.exists(in_mp4):
    raise FileNotFoundError(f"找不到输入视频：{in_mp4}")

# 2-pass 720p 高码率暗场粒子优化压制（约 4.3 MB MP4 -> 约 6.0 MB HTML）
vf = "unsharp=3:3:0.35:3:3:0.0"
common = [
    "-vf", vf, "-r", "24",
    "-c:v", "libx264", "-profile:v", "high", "-level", "3.1",
    "-preset", "veryslow",
    "-x264-params", "aq-mode=3:aq-strength=0.9:deblock=-1,-1",
    "-b:v", "1930k", "-maxrate", "3000k", "-bufsize", "4000k",
    "-pix_fmt", "yuv420p", "-passlogfile", log_prefix,
]
null_out = "NUL" if os.name == "nt" else "/dev/null"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_mp4, *common, "-pass", "1", "-an", "-f", "mp4", null_out], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_mp4, *common, "-pass", "2", "-c:a", "aac", "-b:a", "80k", "-ac", "2", "-movflags", "+faststart", tmp_mp4], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "16.5", "-i", in_mp4, "-vframes", "1", "-q:v", "3", tmp_jpg], check=True)

with open(tmp_mp4, "rb") as f:
    mp4_b64 = base64.b64encode(f.read()).decode("ascii")
with open(tmp_jpg, "rb") as f:
    poster_b64 = base64.b64encode(f.read()).decode("ascii")

html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover">
<title>Merry Christmas · 星空圣诞树</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;background:#030612;color:#f7e7c4;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif}}
body{{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px;background:radial-gradient(circle at 50% 35%,#0b1530 0%,#030612 72%)}}
.card{{width:100%;max-width:820px;display:flex;flex-direction:column;align-items:center;gap:14px}}
.title{{text-align:center;letter-spacing:.14em}}
.title h1{{font-family:Georgia,"Times New Roman",serif;font-size:clamp(22px,6vw,32px);font-weight:600;color:#fae8be;text-shadow:0 0 18px rgba(246,204,116,.45)}}
.title p{{margin-top:4px;font-size:clamp(12px,3.2vw,14px);color:rgba(247,231,196,.75);letter-spacing:.22em}}
.stage{{width:100%;aspect-ratio:16/9;border-radius:14px;overflow:hidden;background:#000;box-shadow:0 14px 40px rgba(0,0,0,.75),0 0 0 1px rgba(246,214,142,.24)}}
video{{width:100%;height:100%;display:block;object-fit:contain;background:#000}}
.tip{{font-size:12px;color:rgba(247,231,196,.55);letter-spacing:.08em;text-align:center}}
</style>
</head>
<body>
<div class="card">
  <div class="title">
    <h1>Merry Christmas</h1>
    <p>愿你圣诞快乐 · 星河长明</p>
  </div>
  <div class="stage">
    <video id="v" controls playsinline webkit-playsinline x5-playsinline preload="metadata" loop poster="data:image/jpeg;base64,{poster_b64}" src="data:video/mp4;base64,{mp4_b64}"></video>
  </div>
  <div class="tip">点击播放按钮开启星空与音乐</div>
</div>
<script>
(function(){{
  var v=document.getElementById("v"),done=false;
  v.addEventListener("error",function(){{
    if(done)return;done=true;
    try{{
      var s=v.getAttribute("src")||"",i=s.indexOf("base64,");
      if(i<0)return;
      var bin=atob(s.slice(i+7)),u8=new Uint8Array(bin.length);
      for(var k=0;k<bin.length;k++)u8[k]=bin.charCodeAt(k);
      v.src=(window.URL||window.webkitURL).createObjectURL(new Blob([u8],{{type:"video/mp4"}}));
      v.load();
    }}catch(e){{}}
  }});
}})();
</script>
</body>
</html>'''

with open(out_html, "w", encoding="utf-8") as f:
    f.write(html)

for tmp in (tmp_mp4, tmp_jpg, f"{log_prefix}-0.log", f"{log_prefix}-0.log.mbtree"):
    if os.path.exists(tmp):
        os.remove(tmp)

print(f"已生成离线贺卡：{out_html} ({os.path.getsize(out_html)/1024/1024:.2f} MB)")
