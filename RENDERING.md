# 星空圣诞树 · Python 离线渲染与贺卡打包

纯 Python（NumPy + OpenCV + Pillow + FFmpeg）生成的 18 秒 1280×720 30fps 3D 粒子星空圣诞树视频与手机离线 HTML 贺卡打包工具。

## 文件说明

- `christmas_tree_video.py`：核心 3D 渲染与特效源码（含片头三色星河碰撞、波浪星海、仰视双螺旋拉出立体松针圣诞树、树顶双星环大爆发、树体与镜头差速环绕、金蓝粉三色径向烟花、尾声香槟金双语祝福）。
- `build_mobile_html.py`：将渲染好的 MP4 压制并打包为约 6 MB 的手机直开离线 HTML 贺卡。
- `requirements.txt`：Python 依赖列表。

## 环境准备

1. 安装 Python 3.9+ 与 FFmpeg（确保命令行可执行 `ffmpeg`）。
2. 安装 Python 依赖：
   ```bash
   pip install -r requirements.txt
   ```

## 使用方法

### 1. 快速预览关键帧（约 4 秒）
```bash
python christmas_tree_video.py --preview
```
会在当前目录生成 6 宫格预览图 `christmas_tree_keyframes_preview.png`。

### 2. 渲染完整 18 秒高清视频
- **无配乐直接渲染**：
  ```bash
  python christmas_tree_video.py
  ```
- **带背景音乐渲染**（支持 `.flac` / `.mp3` / `.wav`，默认会自动识别同目录下的 `bgm.flac` / `bgm.mp3`，也可以通过参数指定音乐路径与起始秒数）：
  ```bash
  python christmas_tree_video.py --bgm "你的音乐.mp3" --bgm-start 138.71
  ```
  渲染完成后输出 `cosmic_christmas_tree.mp4`。

### 3. 一键打包手机版离线 HTML 贺卡
```bash
python build_mobile_html.py cosmic_christmas_tree.mp4 merry_christmas_card.html
```

## 常用自定义项

- **修改尾声祝福文案**：在 `christmas_tree_video.py` 中搜索 `Merry Christmas`（`draw_christmas_greeting` 函数），修改 `line1` 和 `line2` 即可。
- **调整分辨率或帧率**：修改文件顶部的 `WIDTH`、`HEIGHT`、`FPS` 常量。
- **修改烟花配色或范围**：在 `draw_flanking_fireworks` 函数中调整 `tri_palette` 与 `bursts` 列表参数。
