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

最簡單的方式是使用**內建快捷鍵**（完整清單見下方），一行就是一個按鈕：

```json
"buttons": [
  { "preset": "copy" },
  { "preset": "paste" },
  { "preset": "lock", "color": "#ff9f0a" }
]
```

- 可以覆寫任何欄位，例如換顏色、改名稱：`{ "preset": "copy", "label": "拷貝" }`。
- 同一個 preset 用在兩個地方時，其中一個要加上不同的 `"id"`：`{ "preset": "copy", "id": "copy2" }`。

也可以完全自己定義按鈕：

```json
{ "id": "lock", "label": "鎖定電腦", "icon": "lock", "color": "#ff453a",
  "action": { "type": "hotkey", "keys": ["win", "l"] } }
```

### 圖示

`icon` 填圖示名稱，會顯示類似 Apple SF Symbols 風格的線條圖示。內建全部 1,500 多個 [Lucide 圖示](https://lucide.dev/icons)，到網站搜尋後把名稱（例如 `copy`、`folder-open`、`gamepad-2`）填進來即可。填 emoji（例如 `"🎮"`）也可以。

### 動作類型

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
- 每頁可用 `"columns": 4` 改成 4 欄（按鈕和圖示會自動縮小）。
- 按鍵名稱清單：<https://pyautogui.readthedocs.io/en/latest/keyboard.html#keyboard-keys>

## 內建快捷鍵（Windows）

共 72 個，定義在 `presets.json`，想新增自己常用的也可以直接加進去。

**編輯**

| preset | 名稱 | 快捷鍵 |
|---|---|---|
| `copy` | 複製 | Ctrl + C |
| `cut` | 剪下 | Ctrl + X |
| `paste` | 貼上 | Ctrl + V |
| `paste_plain` | 純文字貼上 | Ctrl + Shift + V |
| `select_all` | 全選 | Ctrl + A |
| `undo` | 復原 | Ctrl + Z |
| `redo` | 重做 | Ctrl + Y |
| `find` | 尋找 | Ctrl + F |
| `replace` | 取代 | Ctrl + H |
| `save` | 儲存 | Ctrl + S |
| `new` | 新增 | Ctrl + N |
| `open_file` | 開啟 | Ctrl + O |
| `print` | 列印 | Ctrl + P |
| `bold` | 粗體 | Ctrl + B |
| `italic` | 斜體 | Ctrl + I |
| `underline` | 底線 | Ctrl + U |
| `clipboard_history` | 剪貼簿 | Win + V |
| `emoji` | 表情符號 | Win + . |
| `zoom_in` | 放大 | Ctrl + = |
| `zoom_out` | 縮小 | Ctrl + - |
| `zoom_reset` | 原始大小 | Ctrl + 0 |

**視窗**

| preset | 名稱 | 快捷鍵 |
|---|---|---|
| `switch_window` | 切換視窗 | Alt + Tab |
| `task_view` | 工作檢視 | Win + Tab |
| `show_desktop` | 顯示桌面 | Win + D |
| `minimize_all` | 全部最小化 | Win + M |
| `maximize` | 最大化 | Win + Up |
| `minimize` | 最小化 | Win + Down |
| `snap_left` | 靠左 | Win + Left |
| `snap_right` | 靠右 | Win + Right |
| `close_window` | 關閉視窗 | Alt + F4 |
| `new_desktop` | 新增桌面 | Ctrl + Win + D |
| `prev_desktop` | 上一個桌面 | Ctrl + Win + Left |
| `next_desktop` | 下一個桌面 | Ctrl + Win + Right |
| `move_monitor` | 移到另一螢幕 | Win + Shift + Right |

**系統**

| preset | 名稱 | 快捷鍵 |
|---|---|---|
| `lock` | 鎖定電腦 | Win + L |
| `explorer` | 檔案總管 | Win + E |
| `settings` | 設定 | Win + I |
| `search` | 搜尋 | Win + S |
| `run` | 執行 | Win + R |
| `screenshot` | 截圖 | Win + Shift + S |
| `screenshot_full` | 全螢幕截圖 | Win + Printscreen |
| `screen_record` | 螢幕錄影 | Win + Alt + R |
| `task_manager` | 工作管理員 | Ctrl + Shift + Esc |
| `notifications` | 通知 | Win + N |
| `quick_settings` | 快速設定 | Win + A |
| `project` | 投影 | Win + P |
| `voice_typing` | 語音輸入 | Win + H |
| `game_bar` | Game Bar | Win + G |
| `switch_input` | 切換輸入法 | Win + Space |
| `calculator` | 小算盤 | 執行 calc |
| `notepad` | 記事本 | 執行 notepad |

**瀏覽器**

| preset | 名稱 | 快捷鍵 |
|---|---|---|
| `new_tab` | 新分頁 | Ctrl + T |
| `close_tab` | 關閉分頁 | Ctrl + W |
| `reopen_tab` | 還原分頁 | Ctrl + Shift + T |
| `prev_tab` | 上一分頁 | Ctrl + Shift + Tab |
| `next_tab` | 下一分頁 | Ctrl + Tab |
| `back` | 上一頁 | Alt + Left |
| `forward` | 下一頁 | Alt + Right |
| `refresh` | 重新整理 | F5 |
| `address_bar` | 網址列 | Ctrl + L |
| `incognito` | 無痕視窗 | Ctrl + Shift + N |
| `downloads` | 下載 | Ctrl + J |
| `history` | 瀏覽紀錄 | Ctrl + H |
| `bookmark` | 加入書籤 | Ctrl + D |
| `fullscreen` | 全螢幕 | F11 |
| `dev_tools` | 開發者工具 | F12 |

**媒體**

| preset | 名稱 | 快捷鍵 |
|---|---|---|
| `play_pause` | 播放 | playpause |
| `prev_track` | 上一首 | prevtrack |
| `next_track` | 下一首 | nexttrack |
| `volume_down` | 音量 − | volumedown |
| `volume_up` | 音量 + | volumeup |
| `mute` | 靜音 | volumemute |

## 開關型按鈕

加上 `"toggle": true`，按一下開、再按一下關。開的時候按鈕會發光、右上角亮燈，並套用 `"on"` 裡的外觀：

```json
{ "id": "mute", "label": "靜音", "icon": "volume-2", "color": "#636366", "toggle": true,
  "on": { "label": "已靜音", "icon": "volume-x", "color": "#ff453a" },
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
{ "id": "rec", "label": "錄影", "icon": "circle-dot", "color": "#ff453a",
  "on": { "label": "錄影中", "icon": "circle-stop" },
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

## 授權

圖示來自 [Lucide](https://lucide.dev)（ISC License），授權聲明保留在 `icons.js` 開頭。
