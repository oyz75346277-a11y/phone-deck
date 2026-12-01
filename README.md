# Phone Deck — 用手機當電腦的快捷控制面板

類似 Elgato Stream Deck：電腦跑一個小伺服器，手機用瀏覽器打開網頁，點按鈕就在電腦上按快捷鍵、輸入文字、開網址或執行程式。不用裝 App。

## 使用方式（Windows）

1. 安裝 Python（安裝時勾選 **Add python.exe to PATH**）。
2. 雙擊 `啟動PhoneDeck.bat`（第一次會自動安裝 `pyautogui`、`qrcode`）。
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

- 每個按鈕的 `id` 不能重複。
- 每頁可用 `"columns": 4` 改成 4 欄。
- 按鍵名稱清單：<https://pyautogui.readthedocs.io/en/latest/keyboard.html#keyboard-keys>
- 「直播」頁的按鈕用 `ctrl+alt+數字`，請在 OBS「設定 → 快捷鍵」綁定同樣的組合鍵。

## 安全防護

- **只接受區域網路連線**：來自外網的連線一律拒絕（403）。
- **防暴力猜密碼**：同一裝置連續猜錯 5 次，封鎖 5 分鐘。
- **建議**：Windows 防火牆只允許「私人網路」，不要在咖啡廳等公共 Wi-Fi 使用（連線未加密，同網路的人可能攔截到密碼）；不要設定「關機」「刪除檔案」這類危險按鈕。

## 注意

- 若要控制「以系統管理員身分執行」的程式，`啟動PhoneDeck.bat` 也要用系統管理員身分執行。
- macOS 需在「系統設定 → 隱私權 → 輔助使用」允許終端機控制鍵盤。
