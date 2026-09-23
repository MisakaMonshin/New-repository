#!/usr/bin/env python3
"""小车数据面板（验收展示用）：一屏看相机画面 + 遥测回传 + 雷达实时扫描。

    python3 tools/web_view.py [--port 8080]        # 车上运行后，PC 浏览器开 http://<车IP>:8080

- 相机：MJPEG 实时流；遥测：电量/固件/车型/姿态/编码器/速度（1Hz，串口被运动程序
  占用时优雅降级显示"占用中"）；雷达：最新一圈点云极坐标（canvas，2Hz）。
- 与 patrol/follow 不同时使用串口；相机与雷达可与其并行。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import math
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import cv2  # noqa: E402

PAGE = """<!doctype html><meta charset=utf-8>
<title>ROSMASTER X3 智能小车数据面板</title>
<style>
 body{margin:0;background:#0f172a;color:#e2e8f0;font:14px/1.5 "Microsoft YaHei",sans-serif}
 header{background:#1e293b;padding:10px 18px;font-size:18px;font-weight:700}
 .grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:12px}
 .card{background:#1e293b;border-radius:10px;padding:10px}
 .card h3{margin:0 0 8px;font-size:14px;color:#94a3b8}
 img{width:100%;border-radius:6px;background:#000}
 button{background:#334155;color:#e2e8f0;border:0;border-radius:8px;padding:12px 6px;
        font-size:15px;font-weight:700;cursor:pointer}
 button:active{background:#38bdf8;color:#0f172a}
 button.stop{background:#b91c1c}
 table{width:100%;border-collapse:collapse}
 td{padding:4px 6px;border-bottom:1px solid #334155}
 td.v{text-align:right;font-family:Consolas,monospace;color:#38bdf8}
 #scan{width:100%;aspect-ratio:1/1;max-height:46vh;display:block;margin:auto}
 .wide{grid-column:1/2 / span 2}
</style>
<header>ROSMASTER X3 智能小车 · 实时数据面板（自研轻量栈）</header>
<div class=grid>
 <div class=card><h3>相机实时画面</h3><img src=/stream></div>
 <div class=card><h3>遥测回传（1Hz）</h3><table id=t></table>
   <h3 style="margin-top:10px">遥控（点击即动；X = 急停）</h3>
   <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px">
    <span></span><button onclick="cmd('F')">▲ 前进</button><span></span>
    <button onclick="cmd('L')">⟲ 左转</button><button class=stop onclick="cmd('X')">■ 停</button><button onclick="cmd('R')">⟳ 右转</button>
    <span></span><button onclick="cmd('B')">▼ 后退</button><span></span>
    <button onclick="cmd('J')">⇤ 横移左</button><span></span><button onclick="cmd('K')">⇥ 横移右</button>
   </div>
   <h3 style="margin-top:10px">演示程序（限时自停；启动后人退车头 1m）</h3>
   <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:6px">
    <button onclick="run('patrol')">▶ 自动寻路 45s</button>
    <button onclick="run('light')">▶ 灯光跟随 60s</button>
    <button onclick="run('person')">▶ 跟随人 60s</button>
    <button class=stop onclick="stopRun()">■ 停止演示</button>
   </div></div>
 <div class="card wide"><h3>激光雷达实时扫描（0°=车头，顺时针为右）</h3>
   <canvas id=scan></canvas></div>
 <div class="card wide"><h3>运行日志（演示程序决策流，实时）</h3>
   <pre id=log style="margin:0;color:#a5f3fc;font:12px/1.5 Consolas,monospace;white-space:pre-wrap"></pre></div>
</div>
<script>
const C=document.getElementById('scan'),X=C.getContext('2d');
function draw(pts){C.width=C.clientWidth;C.height=C.clientWidth;
 const R=C.width/2-18,cx=C.width/2,cy=C.height/2,s=R/12;
 X.clearRect(0,0,C.width,C.height);
 X.strokeStyle='#334155';
 for(const r of [1,4,8,12]){X.beginPath();X.arc(cx,cy,r*s,0,7);X.stroke();}
 X.beginPath();X.moveTo(cx-R,cy);X.lineTo(cx+R,cy);X.moveTo(cx,cy-R);X.lineTo(cx,cy+R);X.stroke();
 X.fillStyle='#38bdf8';
 for(const [deg,d] of pts){const th=-deg*Math.PI/180;
  X.fillRect(cx+d*s*Math.sin(th)-1.5, cy-d*s*Math.cos(th)-1.5, 3, 3);}}
async function cmd(c){try{await fetch('/api/cmd?c='+c)}catch(e){}}
async function run(p){if(confirm('启动演示程序？人请退到车头 1m 外')){await fetch('/api/run?prog='+p)}}
async function stopRun(){await fetch('/api/stop')}
async function tick(){
 try{const r=await fetch('/api/status');const j=await r.json();
  const rows=[['固件版本',j.version],['车型',j.cartype],['电池',j.battery],
   ['速度 vx/vy/vz',j.vel],['姿态 r/p/y',j.att],['编码器 M1..M4',j.enc],
   ['雷达点数',j.lidar_n],['相机',j.cam],['串口',j.serial],
   ['演示程序',j.run||'未运行']];
  document.getElementById('t').innerHTML=rows.map(([k,v])=>
   `<tr><td>${k}</td><td class=v>${v}</td></tr>`).join('');
  const L=document.getElementById('log'); if(L) L.textContent=j.log||'（未运行演示程序）';}catch(e){}
 try{const r=await fetch('/api/scan');draw(await r.json());}catch(e){}}
setInterval(tick,500);tick();
</script>"""


def main() -> int:
    ap = argparse.ArgumentParser(description="小车数据面板（验收展示）")
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()

    state = {"frame": None, "cam": "不可用", "serial": "占用中/不可用", "tel": {},
             "run": None, "proc": None, "logfile": None}
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # 相机
    cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if cap.isOpened():
        state["cam"] = "在线"
        def grab():
            while True:
                ok, f = cap.read()
                if ok:
                    state["frame"] = f
                else:
                    time.sleep(0.05)
        threading.Thread(target=grab, daemon=True).start()
    else:
        print("相机不可用（面板其余部分照常）", flush=True)

    # 雷达
    lidar = None
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from car.lidar_a1 import LidarA1
        lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
        lidar.start()
        print("雷达在线", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"雷达不可用: {exc}", flush=True)

    # 遥测（串口；演示程序运行时让出，结束后自动接管）
    def poll():
        while True:
            if state.get("run") is not None:
                state["serial"] = "演示程序占用（遥测暂停）"
                time.sleep(2)
                continue
            try:
                from car import protocol as P
                from car.rosmaster import Rosmaster
                car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_X3)
                car.start_receive()
                car.set_auto_report(True)
                state["car"] = car
                state["serial"] = "在线"
                while state.get("run") is None:
                    car.request(P.FUNC_VERSION)
                    v = car.get_version()
                    b = car.get_battery_voltage()
                    e = car.get_motor_encoder()
                    a = car.get_imu_attitude()
                    m = car.get_motion_data()
                    state["tel"] = {
                        "version": f"{v:.1f}", "cartype": "X3",
                        "battery": f"{b} raw ≈ {b / 10:.1f}V",
                        "vel": " ".join(f"{x:+.2f}" for x in m),
                        "att": " ".join(f"{x:+.2f}" for x in a),
                        "enc": " ".join(str(x) for x in e),
                    }
                    time.sleep(1.0)
                try:
                    car.close()
                except Exception:  # noqa: BLE001
                    pass
                state["car"] = None
            except Exception:  # noqa: BLE001
                state["serial"] = "占用中/不可用"
                time.sleep(2)

    threading.Thread(target=poll, daemon=True).start()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *k):  # noqa: ARG002
            pass

        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                body = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/stream":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.end_headers()
                last = -1
                n = 0
                try:
                    while True:
                        f = state["frame"]
                        if f is None:
                            time.sleep(0.1)
                            continue
                        ok, jpg = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 80])
                        if ok:
                            n += 1
                            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n")
                            self.wfile.write(jpg.tobytes())
                            self.wfile.write(b"\r\n")
                        time.sleep(0.07)
                except (BrokenPipeError, ConnectionResetError):
                    return
            elif self.path == "/api/status":
                if state.get("run") and state.get("proc") and state["proc"].poll() is not None:
                    state["run"] = None                      # 演示程序自然结束
                tel = dict(state["tel"])
                tail = ""
                if state.get("logfile") and os.path.exists(state["logfile"]):
                    with open(state["logfile"], "r", errors="replace") as f:
                        tail = "".join(f.readlines()[-8:])
                tel.update({"cam": state["cam"], "serial": state["serial"],
                            "lidar_n": len(lidar.latest_frame()) if lidar else 0,
                            "run": state.get("run") or "", "log": tail})
                self._json(tel)
            elif self.path.startswith("/api/cmd"):
                c = self.path[-1:].upper()
                car = state.get("car")
                if car is not None:
                    steer = state.get("steer", 0.0)
                    if c == "F":
                        car.drive_arc(25, steer)
                    elif c == "B":
                        car.drive_arc(-25, steer)
                    elif c == "L":
                        state["steer"] = -45.0
                        car.rotate(-45.0)
                    elif c == "R":
                        state["steer"] = 45.0
                        car.rotate(45.0)
                    elif c == "J":
                        car.strafe(-30)
                    elif c == "K":
                        car.strafe(30)
                    else:
                        state["steer"] = 0.0
                        car.stop_motion()
                self._json({"ok": car is not None, "cmd": c})
            elif self.path.startswith("/api/run"):
                prog = self.path.split("prog=")[-1].split("&")[0] if "prog=" in self.path else ""
                presets = {
                    "patrol": ["python3", "car/patrol.py", "--seconds", "45", "--speed", "20"],
                    "light": ["python3", "car/follow_light.py", "--seconds", "60", "--speed", "20"],
                    "person": ["python3", "car/follow_person.py", "--seconds", "60", "--speed", "20"],
                }
                cmdv = presets.get(prog)
                ok = False
                if cmdv and state.get("run") is None:
                    state["run"] = prog
                    state["logfile"] = "/tmp/demo_run.log"
                    with open(state["logfile"], "wb") as lf:
                        state["proc"] = subprocess.Popen(
                            cmdv, stdout=lf, stderr=subprocess.STDOUT, cwd=ROOT)
                    ok = True
                self._json({"ok": ok, "run": state.get("run")})
            elif self.path.startswith("/api/stop"):
                proc = state.get("proc")
                if proc and proc.poll() is None:
                    proc.terminate()
                os.system("pkill -f '[p]atrol.py'; pkill -f '[f]ollow_light.py';"
                          " pkill -f '[f]ollow_person.py'")
                state["run"] = None
                self._json({"ok": True})
            elif self.path == "/api/scan":
                pts = []
                if lidar:
                    for a, d in lidar.latest_frame():
                        pts.append([round(math.degrees(a), 1), round(d, 2)])
                self._json(pts)
            else:
                self.send_response(404)
                self.end_headers()

        def _json(self, obj) -> None:
            body = json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(("0.0.0.0", args.port), H)
    print(f"[web_view] 数据面板就绪：PC 浏览器打开 http://192.168.1.99:{args.port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if lidar:
            lidar.stop()
        cap.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
