# Jed Aurora Christmas Tree · 极光圣诞树

**[打开互动圣诞树 · Launch the live demo](https://jedliuai.github.io/jed-aurora-Christmas-Tree/)** · [English](#english) · [本地运行](#本地运行)

三条星河交汇，金色和冰蓝色的光带从星海中盘旋而上，松枝沿着光带一层层展开。18 秒后，镜头停在全景，树和星空继续旋转。拖动画面就能绕到树后，看看藏在枝梢的玻璃挂球。

[![极光下的圣诞树、金色树顶星和两侧的烟花 · A glowing Christmas tree beneath the aurora](preview.jpg)](https://jedliuai.github.io/jed-aurora-Christmas-Tree/)

## 互动方式

| 操作 | 电脑 | 手机 |
| --- | --- | --- |
| 旋转视角 | 鼠标拖动 | 单指拖动 |
| 缩放 | 滚轮 | 双指捏合 |
| 恢复视角 | 双击画面 | 双击画面 |
| 暂停或继续 | 空格或暂停按钮 | 暂停按钮 |

轻触画面或移动鼠标即可唤出控制栏。点扬声器开启原创配乐《Starlit Waltz》，点回转箭头从头播放。全屏按钮仅在浏览器支持时显示。

## 本地运行

网页通过 WebGL 2 实时绘制。仓库包含场景数据和配乐，下载后在项目根目录运行以下命令即可预览。

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

浏览器打开 [http://127.0.0.1:8000/](http://127.0.0.1:8000/)。也可以直接将 `site/` 的内容部署到静态网站。

## 修改与导出

| 目标 | 文件 |
| --- | --- |
| 改祝福语、字体和控制栏 | [site/index.html](site/index.html) |
| 调整镜头、树的生长节奏和烟花时间 | [site/scene.js](site/scene.js) |
| 调整松针、星河、光带和挂饰 | [shaders.js](site/shaders.js) · [effects.js](site/effects.js) · [jewels.js](site/jewels.js) |
| 调整极光、辉光与色调映射 | [site/renderer.js](site/renderer.js) |
| 修改三维模型或原始镜头轨迹 | [christmas_tree_video.py](christmas_tree_video.py) · [build_web_scene.py](build_web_scene.py) |
| 录制 4K 视频、编排配乐 | [record_tree.py](record_tree.py) · [tree_score.py](tree_score.py) |

修改 Python 模型后，运行 `python -m pip install -r requirements.txt` 和 `python build_web_scene.py` 重建 `site/scene.bin`。只改网页文字、颜色或动画时，刷新浏览器即可。

<details>
<summary>可选的 4K 录制与配乐工具</summary>

录制脚本按 Windows、标准路径安装的 Google Chrome 和支持 H.264 NVENC 的 NVIDIA 显卡配置。请确保 FFmpeg 在命令行中可用。配乐脚本使用 TimGM6mb 的弦乐采样，可从 pretty_midi 读取，也可将自己的 `TimGM6mb.sf2` 放到项目根目录。

```sh
python -m pip install playwright scipy pretty_midi==0.2.10
python record_tree.py
python tree_score.py
```

录制脚本按 60 帧每秒绘制 1,080 帧，保留片尾文字并隐藏控制栏。配乐脚本生成 WAV、更新网页音轨，并将音画合成为 `render/Christmas-Tree-4K60.mp4`。另有 [Python 离线视频和手机版贺卡工具](RENDERING.md)。

</details>

## English

Three streams of stardust meet above a sea of light. Follow the twin spirals as they weave a fir tree into view, then watch the gold star light up above the fireworks. The scene stays interactive after the 18-second opening.

**[Open the WebGL 2 experience](https://jedliuai.github.io/jed-aurora-Christmas-Tree/)** in a desktop or mobile browser. Drag to orbit, scroll or pinch to zoom, and double-click to reset the view. Tap the speaker to play *Starlit Waltz*. Use the replay button to watch the opening again.

To run locally, serve the included `site/` folder over HTTP using the command [above](#本地运行). All browser assets are included. Edit `site/index.html` to personalize the greeting, or adjust the choreography in `site/scene.js`.

To rebuild the geometry and camera path, install the Python packages in `requirements.txt` and run `python build_web_scene.py`. The optional 4K capture pipeline uses Windows, Chrome, Playwright, FFmpeg and NVIDIA NVENC. Run `record_tree.py` followed by `tree_score.py` to produce a 3840 × 2160, 60 fps MP4 with stereo sound. The score uses the TimGM6mb string samples supplied with pretty_midi.
