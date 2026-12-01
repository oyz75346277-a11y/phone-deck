# Phone Deck — 用手機當電腦的快捷控制面板

類似 Elgato Stream Deck：電腦跑一個小伺服器，手機用瀏覽器打開網頁，點按鈕就在電腦上按快捷鍵、輸入文字、開網址或執行程式。不用裝 App。

## 使用方式（Windows）

1. 安裝 Python（安裝時勾選 **Add python.exe to PATH**）。
2. 雙擊 `啟動PhoneDeck.bat`（第一次會自動安裝需要的套件）。
3. 視窗會顯示網址和 QR Code，手機連**同一個 Wi-Fi**，掃描或輸入網址即可。
4. 第一次 Windows 可能跳出防火牆詢問，請按「允許存取」（私人網路）。
5. iPhone 可在 Safari 按「分享 → 加入主畫面」，之後像 App 一樣全螢幕開啟。

> 網址裡的 `?t=...` 是 32 碼存取密碼，每次啟動會隨機產生，避免同網路的人亂按（直接掃 QR Code 最方便）。
> 想固定密碼：啟動前設定環境變數 `PHONE_DECK_TOKEN=你的密碼`；改連接埠用 `PHONE_DECK_PORT`（預設 8800）。

## 自訂按鈕：編輯 `config.json`

改完存檔，手機按右上角 ⟳ 就會更新，不用重開程式。

```json
{ "id": "lock", "label": "鎖定電腦", "icon": "🔒", "color": "#ff453a",
  "action": { "type": "hotkey", "keys": ["win", "l"] } }
```

| type | 用途 | 參數 |
|---|---|---|
| `hotkey` | 組合鍵 | `keys`: `["ctrl","shift","esc"]` |
| `press` | 單鍵 / 媒體鍵 | `key`: `"f5"`、`"volumeup"`、`"playpause"`…；`times`: 次數 |
| `text` | 輸入文字（支援中文） | `text`；`enter`: `true` 會順便按 Enter |
| `open` | 開網址、檔案、資料夾 | `target`: `"https://..."` 或 `"C:\\Users\\..."` |
| `run` | 執行指令 | `command`: `"notepad"` |
| `wait` | 等待（用在 multi 裡） | `seconds` |
| `multi` | 依序執行多個動作 | `steps`: `[ 動作, 動作, ... ]` |
| `obs` | 控制 OBS（見下方） | `do` 和其他參數 |

- 每個按鈕的 `id` 不能重複。
- 每頁可用 `"columns": 4` 改成 4 欄。
- 按鍵名稱清單：<https://pyautogui.readthedocs.io/en/latest/keyboard.html#keyboard-keys>

## 開關型按鈕

加上 `"toggle": true`，按一下開、再按一下關。開的時候按鈕會發光、右上角亮燈，並套用 `"on"` 裡的外觀：

```json
{ "id": "mute", "label": "靜音", "icon": "🔈", "color": "#636366", "toggle": true,
  "on": { "label": "已靜音", "icon": "🔇", "color": "#ff453a" },
  "action": { "type": "press", "key": "volumemute" } }
```

- 從關→開執行 `action`；從開→關執行 `action_off`（沒設定就再執行一次 `action`）。
- 狀態記在電腦上，多支手機看到的一樣；重開程式後會回到「關」。
- 這種按鈕不知道電腦實際狀態，若在電腦上直接操作可能會不同步，再按一下即可。OBS 按鈕沒有這個問題（見下方）。

## OBS 連動

直接控制 OBS，不需要設定快捷鍵，而且按鈕會**即時顯示 OBS 的真實狀態**：目前的場景會亮、錄影/直播中變紅、麥克風靜音時顯示 🔇。在 OBS 裡直接操作，手機也會同步。

**設定步驟**

1. OBS（28 版以上）選單「工具 → WebSocket 伺服器設定」，勾選「啟用 WebSocket 伺服器」。
2. 按「顯示連線資訊」看密碼，填到 `config.json` 最上面的 `"obs": { "password": "..." }`（也可以取消勾選「啟用驗證」，密碼留空）。
3. 把 `config.json` 裡的場景、來源名稱改成和你 OBS 裡的**完全一樣**（含空格）。
4. 重新啟動 `啟動PhoneDeck.bat`。手機右上角的 **OBS** 燈：🟢 已連線、🟠 連線中、🔴 未連線（點一下看原因）。

OBS 晚點才開、或中途關掉都沒關係，會自動重新連線。OBS 密碼不會傳到手機。

| `do` | 用途 | 其他參數 | 按鈕亮起的時機 |
|---|---|---|---|
| `scene` | 切換場景 | `scene`: 場景名稱 | 正在這個場景 |
| `toggle_record` / `start_record` / `stop_record` | 錄影 | — | 錄影中 |
| `toggle_stream` / `start_stream` / `stop_stream` | 直播 | — | 直播中 |
| `toggle_mute` / `mute` / `unmute` | 音訊靜音 | `input`: 音訊來源名稱（例如 `麥克風/Aux`） | 已靜音 |
| `toggle_source` / `show_source` / `hide_source` | 顯示/隱藏來源 | `scene`、`source` | 來源顯示中 |

```json
{ "id": "rec", "label": "錄影", "icon": "⏺️", "color": "#ff453a",
  "on": { "label": "錄影中", "icon": "🔴" },
  "action": { "type": "obs", "do": "toggle_record" } }
```

- OBS 按鈕不用寫 `"toggle": true`，狀態會自動從 OBS 讀取。
- `start_*` / `stop_*` 在已經是該狀態時會自動略過，適合放在 `multi` 組合裡（例如範例的「開播組合」）。
- 名稱打錯時，手機下方會顯示「找不到這個場景或來源」。
- 不用 OBS 的話，把 `config.json` 的 `"obs"` 區塊刪掉即可。

## 安全防護

- **只接受區域網路連線**：來自外網的連線一律拒絕（403）。
- **防暴力猜密碼**：同一裝置連續猜錯 5 次，封鎖 5 分鐘。
- **建議**：Windows 防火牆只允許「私人網路」，不要在咖啡廳等公共 Wi-Fi 使用（連線未加密，同網路的人可能攔截到密碼）；不要設定「關機」「刪除檔案」這類危險按鈕。

## 注意

- 若要控制「以系統管理員身分執行」的程式，`啟動PhoneDeck.bat` 也要用系統管理員身分執行。
- macOS 需在「系統設定 → 隱私權 → 輔助使用」允許終端機控制鍵盤。
