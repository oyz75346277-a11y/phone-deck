"""與 OBS 連線（OBS 28 以上內建的 WebSocket 伺服器）。

- 背景執行緒每 0.5 秒讀一次 OBS 狀態（目前場景、錄影、直播、靜音、來源顯示），
  讓手機上的按鈕能即時亮燈；OBS 沒開或斷線時會自動重連，不影響其他按鈕。
- 執行 obs 類型的動作（切場景、開關錄影/直播、靜音、顯示/隱藏來源）。
"""

import logging
import threading
import time

try:
    import obsws_python
except ImportError:  # 沒裝套件時，OBS 功能停用，其他功能照常
    obsws_python = None

logging.getLogger("obsws_python").setLevel(logging.CRITICAL)  # 錯誤由我們自己顯示

POLL_SECONDS = 0.5
RETRY_SECONDS = 3


def obs_state_key(action):
    """從 obs 動作推斷按鈕要顯示的狀態，回傳 (種類, 參數) 或 None。"""
    if not action or action.get("type") != "obs":
        return None
    do = action.get("do")
    if do == "scene":
        return ("scene", action["scene"])
    if do in ("toggle_record", "start_record", "stop_record"):
        return ("record", None)
    if do in ("toggle_stream", "start_stream", "stop_stream"):
        return ("stream", None)
    if do in ("toggle_mute", "mute", "unmute"):
        return ("mute", action["input"])
    if do in ("toggle_source", "show_source", "hide_source"):
        return ("source", (action["scene"], action["source"]))
    return None


class OBSBridge:
    def __init__(self, get_config):
        self._get_config = get_config  # 回傳最新 config 的函式（config.json 可隨時修改）
        self._client = None
        self._lock = threading.Lock()  # 同一條 WebSocket 不能多執行緒同時使用
        self._item_ids = {}            # (場景, 來源) -> sceneItemId 快取
        self.status = "disabled"       # disabled / connecting / connected / error
        self.message = ""
        self.state = {"scene": None, "record": False, "stream": False, "mute": {}, "source": {}}

    # ---------- 連線 ----------
    def settings(self):
        return self._get_config().get("obs")

    def start(self):
        if not self.settings():
            return
        if obsws_python is None:
            self.status, self.message = "error", "缺少 obsws-python 套件（pip install obsws-python）"
            print(f"  ⚠ OBS：{self.message}")
            return
        self.status = "connecting"
        threading.Thread(target=self._loop, daemon=True).start()

    def _connect(self):
        s = self.settings() or {}
        self._client = obsws_python.ReqClient(
            host=s.get("host", "localhost"), port=int(s.get("port", 4455)),
            password=s.get("password", ""), timeout=3,
        )
        self._item_ids.clear()

    def _disconnect(self):
        if self._client:
            try:
                self._client.disconnect()
            except Exception:
                pass
        self._client = None

    def _loop(self):
        while True:
            if not self.settings():
                time.sleep(RETRY_SECONDS)
                continue
            try:
                with self._lock:
                    if self._client is None:
                        self.status = "connecting"
                        self._connect()
                        print("  ✔ 已連線到 OBS")
                    self._poll()
                self.status, self.message = "connected", ""
                time.sleep(POLL_SECONDS)
            except Exception as e:
                was_connected = self.status == "connected"
                with self._lock:
                    self._disconnect()
                self.status, self.message = "error", friendly_error(e)
                if was_connected:
                    print(f"  ⚠ OBS 連線中斷：{self.message}")
                time.sleep(RETRY_SECONDS)

    # ---------- 讀取狀態 ----------
    def _send(self, request, data=None):
        return self._client.send(request, data, raw=True) or {}

    def _poll(self):
        keys = self._tracked_keys()
        st = {"scene": None, "record": False, "stream": False, "mute": {}, "source": {}}
        st["scene"] = self._send("GetCurrentProgramScene").get("currentProgramSceneName")
        st["record"] = bool(self._send("GetRecordStatus").get("outputActive"))
        st["stream"] = bool(self._send("GetStreamStatus").get("outputActive"))
        for kind, arg in keys:
            try:
                if kind == "mute":
                    st["mute"][arg] = bool(self._send("GetInputMute", {"inputName": arg}).get("inputMuted"))
                elif kind == "source":
                    scene, source = arg
                    res = self._send("GetSceneItemEnabled",
                                     {"sceneName": scene, "sceneItemId": self._item_id(scene, source)})
                    st["source"][f"{scene}/{source}"] = bool(res.get("sceneItemEnabled"))
            except Exception as e:
                if not is_request_error(e):  # 名稱打錯只略過該按鈕；連線問題才往外丟
                    raise
        self.state = st

    def _tracked_keys(self):
        keys = set()
        for page in self._get_config().get("pages", []):
            for btn in page.get("buttons", []):
                key = obs_state_key(btn.get("action"))
                if key and key[0] in ("mute", "source"):
                    keys.add(key)
        return keys

    def _item_id(self, scene, source):
        if (scene, source) not in self._item_ids:
            res = self._send("GetSceneItemId", {"sceneName": scene, "sourceName": source})
            self._item_ids[(scene, source)] = res["sceneItemId"]
        return self._item_ids[(scene, source)]

    def is_active(self, action):
        """按鈕對應的 OBS 狀態是否為「開」。None 表示此按鈕沒有 OBS 狀態。"""
        key = obs_state_key(action)
        if not key or self.status != "connected":
            return None
        kind, arg = key
        if kind == "scene":
            return self.state["scene"] == arg
        if kind in ("record", "stream"):
            return self.state[kind]
        if kind == "mute":
            return self.state["mute"].get(arg)
        if kind == "source":
            return self.state["source"].get(f"{arg[0]}/{arg[1]}")
        return None

    # ---------- 執行動作 ----------
    def run(self, action):
        if not self.settings():
            raise RuntimeError("config.json 沒有設定 obs 區塊")
        if self.status != "connected":
            raise RuntimeError(f"OBS 未連線：{self.message or '連線中'}")
        do = action.get("do")
        with self._lock:
            try:
                if do == "scene":
                    self._send("SetCurrentProgramScene", {"sceneName": action["scene"]})
                elif do in ("toggle_record", "start_record", "stop_record",
                            "toggle_stream", "start_stream", "stop_stream"):
                    verb, what = do.split("_")
                    what = what.capitalize()
                    running = bool(self._send(f"Get{what}Status").get("outputActive"))
                    # 已經是想要的狀態就略過，讓「開播組合」重複按也不會出錯
                    if verb == "toggle" or (verb == "start") != running:
                        self._send(f"{verb.capitalize()}{what}")
                elif do == "toggle_mute":
                    self._send("ToggleInputMute", {"inputName": action["input"]})
                elif do in ("mute", "unmute"):
                    self._send("SetInputMute", {"inputName": action["input"], "inputMuted": do == "mute"})
                elif do in ("toggle_source", "show_source", "hide_source"):
                    scene, source = action["scene"], action["source"]
                    item = self._item_id(scene, source)
                    if do == "toggle_source":
                        cur = self._send("GetSceneItemEnabled", {"sceneName": scene, "sceneItemId": item})
                        enabled = not cur.get("sceneItemEnabled")
                    else:
                        enabled = do == "show_source"
                    self._send("SetSceneItemEnabled",
                               {"sceneName": scene, "sceneItemId": item, "sceneItemEnabled": enabled})
                else:
                    raise ValueError(f"未知的 OBS 動作：{do}")
                self._poll()  # 立刻更新狀態，手機馬上看到結果
            except Exception as e:
                if is_request_error(e) or isinstance(e, (ValueError, KeyError)):
                    raise RuntimeError(friendly_error(e)) from None
                self._disconnect()
                self.status, self.message = "error", friendly_error(e)
                raise RuntimeError(f"OBS 連線中斷：{self.message}") from None


def is_request_error(e):
    return obsws_python is not None and isinstance(e, obsws_python.error.OBSSDKRequestError)


def friendly_error(e):
    if is_request_error(e):
        code = getattr(e, "code", None)
        if code == 600:
            return "找不到這個場景或來源，請確認 config.json 裡的名稱和 OBS 完全一樣"
        if code in (500, 501):
            return "目前狀態不能執行（例如已經在錄影/直播中）"
        return str(e)
    text = str(e)
    low = text.lower()
    if isinstance(e, ConnectionRefusedError) or "refused" in low:
        return "連不到 OBS（請開啟 OBS，並在「工具 → WebSocket 伺服器設定」啟用）"
    if "lost" in low or "closed" in low or isinstance(e, (ConnectionError, TimeoutError)):
        return "OBS 已關閉或連線中斷，正在自動重新連線…"
    if "auth" in low or "password" in low:
        return "OBS 密碼錯誤，請確認 config.json 的 obs.password"
    if isinstance(e, KeyError):
        return f"動作缺少參數：{e}"
    return text or type(e).__name__
