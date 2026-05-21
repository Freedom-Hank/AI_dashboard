# Usage Dashboard

一個用 Python 做的使用量 dashboard，先支援 Cursor，之後可以接 Gemini、Claude、GPT。

## 特色

- 先用 Cursor 官方 Admin API 抓每日用量
- 資料存進 SQLite，方便做歷史趨勢
- 用標準庫做成可直接跑的本地 dashboard
- 預留多供應商資料模型

## 目前支援

- `cursor`

## 準備

先設定環境變數：

```bash
export CURSOR_API_KEY="key_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

可選：

```bash
export USAGE_DASHBOARD_DB="$HOME/.usage-dashboard/usage.sqlite3"
export USAGE_DASHBOARD_HOST="127.0.0.1"
export USAGE_DASHBOARD_PORT="8501"
```

## 抓資料

```bash
python3 -m usage_dashboard.collector cursor --start 2026-05-01 --end 2026-05-21
```

## 開 dashboard

```bash
python3 -m usage_dashboard.server
```

然後打開 `http://127.0.0.1:8501`

## 匯出成單一 HTML

```bash
python3 -m usage_dashboard.export_html
```

會輸出一個可直接用瀏覽器打開的 `usage-dashboard.html`。

## GitHub Actions + Pages

專案也可以用 GitHub Actions 每 30 分鐘更新一次，然後把靜態頁部署到 GitHub Pages。

- workflow: `.github/workflows/usage-dashboard.yml`
- 需要設定 `CURSOR_API_KEY` secret
- SQLite 會存在 `.usage-dashboard/usage.sqlite3`
- Pages 頁面會直接讀 workflow 產生的靜態 HTML
- 頁面可以切 `provider`、`model`，以及 `剩餘用量 / 趨勢圖`

## 背後的資料庫

有，預設是 SQLite。

- 預設路徑：`$HOME/.usage-dashboard/usage.sqlite3`
- 可用 `USAGE_DASHBOARD_DB` 改位置
- `collector` 會把資料寫進資料庫
- `server` 和 `export_html` 會從資料庫讀資料再產生頁面

## 後續可以加的供應商

- Gemini
- Claude
- GPT

建議都用同一個 `UsageRecord` 模型進庫，dashboard 就不用改太多。
