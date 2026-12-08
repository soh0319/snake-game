# 8-Bit Snake Game 🐍

經典 8-bit 復古像素街機風格的貪吃蛇桌面小遊戲（使用 Python 與 `pygame-ce` 製作）。

> A retro 8-bit pixel arcade Snake desktop game built with Python and `pygame-ce`.

---

## 給朋友：直接下載遊玩（免安裝 Python）

1. 前往右側（或上方分頁）的 **[Releases](../../releases)** 頁面。
2. 依照你的電腦系統下載最新版本的壓縮檔：
   - **macOS**：下載 `8-Bit-Snake-macOS.zip`，解壓縮後打開 `8-Bit Snake.app`（首次開啟若遇到 macOS 安全性提示，請對檔案按**右鍵 →「打開」**）。
   - **Windows**：下載 `8-Bit-Snake-Windows.zip`，解壓縮後執行 `8-Bit Snake.exe`。

---

## 遊戲特色與操作說明

### 特色
- **兩種邊界模式**：經典撞牆（`CLASSIC WALLS`）與穿牆傳送（`WRAP-AROUND`）
- **三段初始速度**：慢（`SLOW`）／中（`NORMAL`）／快（`FAST`），隨分數微幅加速至上限
- **限時金蘋果**：每吃 `5` 顆紅蘋果（`+10` 分）會限時出現閃爍金蘋果（`+50` 分）
- **2 步輸入緩衝**：防止單格內快速連按反向鍵誤撞自己
- **程式合成 8-bit 音效**：免外部音檔，支援即時靜音切換
- **本機最高分紀錄**：依「模式 × 難度」自動儲存最高分

### 按鍵操作
| 按鍵 | 功能 |
| --- | --- |
| `↑ ↓ ← →` / `W A S D` | 選單切換／控制蛇移動方向 |
| `Enter` / `Space` | 開始遊戲／確認 |
| `P` / `Space` | 暫停／繼續 |
| `R` | 快速重新開始 |
| `M` | 音效靜音／開啟 |
| `Esc` | 返回主選單（主選單下按 `Esc` 離開遊戲） |

---

## 開發者：從原始碼執行與測試

本專案使用 [`uv`](https://docs.astral.sh/uv/) 管理套件與虛擬環境（Python 3.9+）：

```bash
# 安裝相依套件並執行遊戲
uv sync
uv run snake-game

# 執行單元測試
uv run pytest -v
```
