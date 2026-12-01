"""Phone Deck：把手機變成類似 Stream Deck 的電腦快捷鍵控制面板。

在電腦上執行本程式，手機（同一個 Wi-Fi）用瀏覽器打開畫面上顯示的網址，
點按鈕就會在電腦上執行對應的快捷鍵 / 輸入文字 / 開網址 / 執行指令。

按鈕設定在同資料夾的 config.json，修改後重新整理手機頁面即可生效（不用重開程式）。
"""

import ipaddress
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import pyautogui
except ImportError:
    print("[錯誤] 缺少 pyautogui，請先執行：pip install pyautogui")
    sys.exit(1)

from obs_bridge import OBSBridge

pyautogui.FAILSAFE = False  # 不要因為滑鼠在角落就中斷

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
INDEX_PATH = BASE / "index.html"
PRESETS_PATH = BASE / "presets.json"
ICONS_PATH = BASE / "icons.js"
PORT = int(os.environ.get("PHONE_DECK_PORT", "8800"))
# 存取密碼：避免同網路的其他人亂按。可用環境變數固定，否則每次啟動隨機產生 32 碼。
TOKEN = os.environ.get("PHONE_DECK_TOKEN") or secrets.token_urlsafe(24)

# 防暴力猜密碼：同一個 IP 連續猜錯 MAX_FAILS 次，就封鎖 LOCK_SECONDS 秒。
MAX_FAILS = 5
LOCK_SECONDS = 300
_fails = {}          # ip -> (連續失敗次數, 封鎖到期時間)
_fails_lock = threading.Lock()


def is_local_network(ip):
    """只接受區域網路（192.168.x.x、10.x.x.x、172.16-31.x.x）與本機的連線。"""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if getattr(addr, "ipv4_mapped", None):
        addr = addr.ipv4_mapped
    return addr.is_private or addr.is_loopback


def lock_remaining(ip):
    with _fails_lock:
        _, until = _fails.get(ip, (0, 0))
        return max(0, int(until - time.time()))


def record_fail(ip):
    with _fails_lock:
        count, until = _fails.get(ip, (0, 0))
        if until and until <= time.time():
            count = 0  # 上次封鎖已過期，重新計算
        count += 1
        until = time.time() + LOCK_SECONDS if count >= MAX_FAILS else 0
        _fails[ip] = (count, until)
    if until:
        print(f"  ⚠ {ip} 連續猜錯密碼 {MAX_FAILS} 次，封鎖 {LOCK_SECONDS // 60} 分鐘")


def record_success(ip):
    with _fails_lock:
        _fails.pop(ip, None)


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    with open(PRESETS_PATH, encoding="utf-8") as f:
        presets = json.load(f)
    for page in config.get("pages", []):
        page["buttons"] = [apply_preset(btn, presets) for btn in page.get("buttons", [])]
    seen = set()
    for page in config.get("pages", []):
        for btn in page["buttons"]:
            if btn.get("id") in seen:
                raise ValueError(f"按鈕 id「{btn.get('id')}」重複了；同一個 preset 用兩次時，請幫其中一個加上不同的 \"id\"")
            seen.add(btn.get("id"))
    return config


def apply_preset(btn, presets):
    """{"preset": "copy"} → 套用 presets.json 的內建按鈕；按鈕裡寫的欄位會覆蓋預設值。"""
    name = btn.get("preset")
    if not name:
        return btn
    if name not in presets or name.startswith("_"):
        raise ValueError(f"找不到內建按鈕「{name}」，請查看 presets.json")
    merged = {k: v for k, v in presets[name].items() if k != "group"}
    merged.update({k: v for k, v in btn.items() if k != "preset"})
    merged.setdefault("id", name)
    return merged


_last_good_config = {}


def load_config_safe():
    """給背景執行緒用：config.json 暫時格式錯誤時，沿用上一次讀到的設定。"""
    global _last_good_config
    try:
        _last_good_config = load_config()
    except Exception:
        pass
    return _last_good_config


OBS = OBSBridge(load_config_safe)

# 開關型按鈕（"toggle": true）目前的狀態，所有手機共用；重開程式後會回到「關」。
TOGGLES = {}
_toggles_lock = threading.Lock()


def press_button(btn):
    """按下按鈕。開關型按鈕：從關→開執行 action，從開→關執行 action_off（沒設定就用 action）。"""
    if not btn.get("toggle"):
        run_action(btn["action"])
        return
    with _toggles_lock:
        turning_on = not TOGGLES.get(btn["id"], False)
        action = btn["action"] if turning_on else btn.get("action_off", btn["action"])
        run_action(action)
        TOGGLES[btn["id"]] = turning_on


def current_state(config):
    """每個按鈕目前是否為「開」（亮燈），以及 OBS 連線狀態。"""
    active = {}
    for page in config.get("pages", []):
        for btn in page.get("buttons", []):
            if btn.get("toggle"):
                active[btn["id"]] = TOGGLES.get(btn["id"], False)
            else:
                on = OBS.is_active(btn.get("action"))
                if on is not None:
                    active[btn["id"]] = on
    obs = {"status": OBS.status, "message": OBS.message} if config.get("obs") else None
    return {"active": active, "obs": obs}


def public_config(config):
    """傳給手機的設定：拿掉 obs 區塊，避免 OBS 密碼外流。"""
    return {k: v for k, v in config.items() if k != "obs"}


def find_button(config, button_id):
    for page in config.get("pages", []):
        for btn in page.get("buttons", []):
            if btn.get("id") == button_id:
                return btn
    return None


def run_action(action):
    """執行單一動作。支援的 type 請見 README.md。"""
    kind = action.get("type")
    if kind == "hotkey":            # 組合鍵，例如 ["ctrl", "shift", "esc"]
        pyautogui.hotkey(*action["keys"])
    elif kind == "press":           # 單一按鍵，例如 "volumeup"、"playpause"、"f5"
        pyautogui.press(action["key"], presses=int(action.get("times", 1)))
    elif kind == "text":            # 輸入文字（中文用剪貼簿貼上，比逐字輸入可靠）
        paste_text(action["text"])
        if action.get("enter"):
            pyautogui.press("enter")
    elif kind == "open":            # 開網址或檔案/資料夾/程式
        target = action["target"]
        if target.startswith(("http://", "https://")):
            webbrowser.open(target)
        elif sys.platform == "win32":
            os.startfile(target)  # noqa: S606 - 使用者自己設定的路徑
        else:
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([opener, target])
    elif kind == "run":             # 執行指令列指令
        subprocess.Popen(action["command"], shell=True)
    elif kind == "obs":             # OBS 控制：切場景、錄影、直播、靜音、來源顯示
        OBS.run(action)
    elif kind == "wait":            # 多步驟之間的延遲（秒）
        time.sleep(float(action.get("seconds", 0.3)))
    elif kind == "multi":           # 依序執行多個動作（類似 Stream Deck 的 Multi Action）
        for step in action["steps"]:
            run_action(step)
    else:
        raise ValueError(f"未知的動作類型：{kind}")


def paste_text(text):
    if sys.platform == "win32":
        # 用 PowerShell 寫入剪貼簿，支援中文
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $input"],
            input=text.encode("utf-8"), check=False,
        )
        pyautogui.hotkey("ctrl", "v")
    elif sys.platform == "darwin":
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=False)
        pyautogui.hotkey("command", "v")
    else:
        pyautogui.write(text, interval=0.01)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8", cache="no-store"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def _check_access(self):
        """檢查來源 IP、封鎖狀態與密碼。通過回傳 True，否則已回應錯誤並回傳 False。"""
        if not self._check_ip():
            return False
        ip = self.client_address[0]
        remaining = lock_remaining(ip)
        if remaining:
            self._send(429, json.dumps(
                {"error": f"密碼錯誤太多次，請 {remaining // 60 + 1} 分鐘後再試"}, ensure_ascii=False))
            return False
        query = parse_qs(urlparse(self.path).query)
        token = self.headers.get("X-Token") or query.get("t", [""])[0]
        if not secrets.compare_digest(token.encode(), TOKEN.encode()):
            record_fail(ip)
            self._send(401, '{"error":"密碼錯誤"}')
            return False
        record_success(ip)
        return True

    def _check_ip(self):
        ip = self.client_address[0]
        if is_local_network(ip):
            return True
        print(f"  ⚠ 拒絕非區域網路的連線：{ip}")
        self._send(403, '{"error":"只允許區域網路連線"}')
        return False

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            if not self._check_ip():
                return
            self._send(200, INDEX_PATH.read_bytes(), "text/html; charset=utf-8")
        elif path == "/icons.js":
            if not self._check_ip():
                return
            self._send(200, ICONS_PATH.read_bytes(), "text/javascript; charset=utf-8",
                       cache="public, max-age=86400")
        elif path == "/api/config":
            if not self._check_access():
                return
            try:
                cfg = load_config()
            except Exception as e:  # config.json 格式錯誤時回報給手機
                return self._send(500, json.dumps({"error": f"config.json 讀取失敗：{e}"}, ensure_ascii=False))
            self._send(200, json.dumps(public_config(cfg), ensure_ascii=False))
        elif path == "/api/state":
            if not self._check_access():
                return
            self._send(200, json.dumps(current_state(load_config_safe()), ensure_ascii=False))
        else:
            self._send(404, '{"error":"not found"}')

    def do_POST(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/press/"):
            return self._send(404, '{"error":"not found"}')
        if not self._check_access():
            return
        button_id = path.rsplit("/", 1)[-1]
        config = load_config_safe()
        btn = find_button(config, button_id)
        if not btn:
            return self._send(404, '{"error":"找不到按鈕"}')
        try:
            press_button(btn)
            print(f"  ▶ {btn.get('label', button_id)}")
            self._send(200, json.dumps({"ok": True, "state": current_state(config)}, ensure_ascii=False))
        except Exception as e:
            print(f"  ✖ {btn.get('label', button_id)}：{e}")
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False))

    def log_message(self, *args):  # 安靜一點，只印按鈕動作
        pass


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # 不會真的送出封包，只用來取得本機區網 IP
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def print_qr(url):
    try:
        import qrcode
    except ImportError:
        print("（安裝 qrcode 套件可顯示 QR Code：pip install qrcode）")
        return
    qr = qrcode.QRCode(border=1)
    qr.add_data(url)
    qr.print_ascii(invert=True)


def main():
    url = f"http://{local_ip()}:{PORT}/?t={TOKEN}"
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("=" * 52)
    print("  Phone Deck 已啟動")
    print(f"  手機（同一個 Wi-Fi）用瀏覽器打開：\n\n    {url}\n")
    print(f"  存取密碼：{TOKEN}")
    if load_config_safe().get("obs"):
        print("  OBS 連動：已啟用（OBS 需開啟並啟用 WebSocket 伺服器）")
    print(f"  安全防護：只接受區域網路連線；猜錯 {MAX_FAILS} 次封鎖 {LOCK_SECONDS // 60} 分鐘")
    print("  按鈕設定檔：config.json（改完手機重新整理即可）")
    print("  要結束請關閉此視窗或按 Ctrl+C")
    print("=" * 52)
    print_qr(url)
    OBS.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
