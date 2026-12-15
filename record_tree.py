"""Capture the web scene at fixed timesteps. Requires Playwright, Chrome and FFmpeg."""
import base64
import functools
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "render"
WIDTH, HEIGHT, FPS = 3840, 2160, 60
FRAMES = 18 * FPS
SILENT = OUTPUT / "tree-4k60.mp4"

# Only render the frame requested by the offline clock. Collect pixels before
# the browser composites the canvas so window and network timing cannot drop frames.
CAPTURE = """
async ({width, height, fps, start, count, destination, titleURL}) => {
    const {makeScene, smooth} = await import('/scene.js');
    const {readScene} = await import('/renderer.js');
    const data = readScene(await (await fetch('/scene.bin')).arrayBuffer());
    const canvas = document.querySelector('canvas');
    const gl = canvas.getContext('webgl2', {alpha:false, depth:false, antialias:false});
    const scene = makeScene(gl, data);
    scene.resize(width, height);
    const title = new Image();
    title.src = titleURL;
    await title.decode();
    const composite = new OffscreenCanvas(width, height);
    const ctx = composite.getContext('2d',{alpha:false,willReadFrequently:true});
    ctx.translate(0, height);
    ctx.scale(1, -1);
    const raw = new Uint8Array(width * height * 4);
    const controls = {yaw:0, pitch:0, zoom:1};
    for (let i=start; i<count; ++i) {
        const t = i/fps;
        scene.render(t, controls);
        let pixels = raw;
        if (t>14.8) {
            ctx.globalAlpha = 1;
            ctx.drawImage(canvas, 0, 0);
            ctx.globalAlpha = smooth(14.8, 16, t);
            ctx.drawImage(title, 0, 0);
            pixels = ctx.getImageData(0, 0, width, height).data;
        } else {
            gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,raw);
        }
        if (gl.isContextLost() || gl.getError()) throw Error('WebGL frame '+i);
        const reply = await fetch(destination+i, {method:'POST', body:pixels});
        if (!reply.ok) throw Error('Failed to write frame '+i);
    }
}
"""


class FrameReceiver(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle(self):
        try:
            super().handle()
        except ConnectionResetError:
            # Idle HTTP keep-alive sockets close when a capture segment finishes.
            if not self.server.finished.is_set():
                raise

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != self.server.destination:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(self.server.page)))
        self.end_headers()
        self.wfile.write(self.server.page)

    def do_POST(self):
        server = self.server
        if self.path == server.destination + "error":
            server.error = self.rfile.read(min(4096, int(self.headers["Content-Length"]))).decode()
            server.finished.set()
            self.send_response(204)
            self.end_headers()
            return
        size = WIDTH * HEIGHT * 4
        if (self.path != server.destination + str(server.received)
                or self.headers.get("Origin") != server.origin
                or self.headers.get("Content-Length") != str(size)):
            self.send_error(400)
            return
        copied = 0
        while copied < size:
            block = self.rfile.read(min(1024 * 1024, size - copied))
            if not block:
                self.send_error(400)
                return
            server.pipe.write(block)
            copied += len(block)
        server.received += 1
        server.last_frame = time.monotonic()
        if server.received % FPS == 0 or server.received == 1:
            print(f"Rendered {server.received}/{FRAMES}", flush=True)
        self.send_response(204)
        self.end_headers()
        if server.received == server.stop:
            server.finished.set()


def send_frames(server, title, chrome):
    config = dict(width=WIDTH, height=HEIGHT, fps=FPS, start=server.received, count=server.stop,
                  destination=server.destination,
                  titleURL="data:image/png;base64," + base64.b64encode(title).decode())
    server.page = f"""<!doctype html><canvas></canvas><script type="module">
        try {{ await ({CAPTURE})({json.dumps(config)}); }}
        catch (e) {{ await fetch('{server.destination}error', {{method:'POST',body:String(e)}}); }}
    </script>""".encode()
    server.finished = Event()
    server.last_frame = time.monotonic()
    server.error = None
    # Keep raw frame transfers out of the browser automation protocol.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        process = subprocess.Popen([
            chrome, "--headless", "--no-first-run", "--no-default-browser-check",
            "--no-proxy-server", "--disable-background-networking", "--user-data-dir=" + profile,
            server.origin + server.destination,
        ], stdout=subprocess.DEVNULL)
        try:
            while not server.finished.wait(1):
                if process.poll() is not None or time.monotonic() - server.last_frame > 60:
                    raise RuntimeError(f"Chrome stopped sending frames (exit {process.poll()})")
            if server.error:
                raise RuntimeError(server.error)
        finally:
            process.terminate()
            process.wait()


def capture(start=0, output=SILENT):
    OUTPUT.mkdir(exist_ok=True)
    temp = output.with_suffix(".partial.mp4")
    command = [
        "ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS), "-i", "pipe:0",
        "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-profile:v", "high",
        "-rc", "vbr", "-cq", "15", "-b:v", "110M", "-maxrate", "185M",
        "-bufsize", "250M", "-g", "120", "-bf", "3", "-rc-lookahead", "20",
        "-movflags", "+faststart", str(temp),
    ]
    handler = functools.partial(FrameReceiver, directory=str(ROOT / "site"))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        server.origin = f"http://127.0.0.1:{server.server_port}"
        server.destination = "/" + secrets.token_hex(16) + "/"
        server.received = start
        server.finished = Event()
        Thread(target=server.serve_forever, daemon=True).start()
        chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        browser = pw.chromium.launch(executable_path=chrome, args=["--no-proxy-server"])
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.route("**/main.js", lambda route: route.fulfill(content_type="text/javascript", body=""))
        page.goto(server.origin)
        page.add_style_tag(content="""
            body {background:transparent}
            #status,nav,canvas {display:none}
            #greeting {opacity:1}
        """)
        title = page.screenshot(omit_background=True)
        browser.close()
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            server.pipe = encoder.stdin
            try:
                while server.received < FRAMES:
                    server.stop = min(FRAMES, server.received + 360)
                    send_frames(server, title, chrome)
            finally:
                server.shutdown()
        if encoder.returncode != 0 or server.received != FRAMES:
            raise RuntimeError(f"Encoder exit {encoder.returncode}, frames {server.received}")
    temp.replace(output)
    print("Captured", output.name)


if __name__ == "__main__":
    capture()
