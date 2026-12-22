# Synedria 首次安裝

適用 macOS、Linux，請準備 Python 3.11 以上。安裝精靈直接使用解壓目錄中的程式，請保留此目錄。無需 sudo，不改 shell 設定，不會安裝模型 CLI、建立背景服務或開通外部連線。

```sh
cd ~/Downloads/synedria
chmod +x install.sh synedria
./install.sh
```

| 頁面 | 操作與預設 |
|---|---|
| 01 工作區 | 顯示名稱 Kairos，專案 AI-Lab。名稱只用於工作台，模型身分與角色另由成員管理設定。 |
| 02 議會 | ↑ ↓ 移動，空白鍵取消或加入，Enter 繼續。選中順序決定發言順序。預設四席快議。 |
| 03 服務 | 預設 8891，可換成其他空閒埠。示範使用模擬文字。正式模式啟動時須再輸入 LIVE。 |
| 04 確認 | Y 寫入，E 回頭修改，N 或 Enter 取消。文字欄位可用 /q，選單可按 Esc 離開。 |

席位列表只檢查能否找到 CLI，未確認登入或額度。未選的內建成員停用，可於 Studio 重啟。精靈保留適用的團隊範本。安裝不會自動啟用 LINE 或 OpenAB。若需要 LINE，先停服務，再執行 `./synedria link-line`，依序輸入 Channel secret、Your user ID、Channel access token。依 [頻道指南](../CHANNELS.md) 操作。

## 啟動及驗收

```sh
./synedria status
./synedria start
```

開啟顯示的本機網址，輸入私人登入碼。未顯示時另開終端機，在相同目錄及相同環境變數下執行 `./synedria token`。請勿分享登入碼。核對名稱、專案、成員順序與討論方式。在示範模式提交一個測試議題，確認完成後才停止服務。按 Ctrl+C 結束。

- `./synedria start` 採用儲存的偏好。`./synedria serve` 強制以示範模式啟動，`./synedria serve --live` 明確指定正式模式。正式模式可能將內容交給外部服務，亦會接續同模式已核准的排隊任務。
- 終端機小於 68 欄或 22 列時自動改為逐行輸入。也可用 `SYNEDRIA_PLAIN=1 ./install.sh`。使用 `NO_COLOR=1` 關閉色彩。
- 自訂資料目錄時先執行 `export SYNEDRIA_HOME="$HOME/.synedria-lab"`，之後每個終端機都要沿用。指定尚不存在的目錄。初始化失敗或取消不會覆蓋既有工作區。
- 名稱、啟動偏好、連接埠及預設席位位於資料目錄下的 studio-settings.json。備份搬機時另存此檔與 teams.json。Vault 快照涵蓋資料庫及成員，未含這兩份偏好、登入碼或其他憑證。
- 舊版 `./kairos` 保留相容入口，使用不同資料目錄。舊版資料不會自動搬入。需要匯入快照請先讀[搬遷說明](MIGRATION.md)，勿先在還原目標執行首次安裝。

## 2.2 事故案件

完成設定後，排空任務、取消草稿並停止工作台。以原始碼安裝時執行 `./synedria upgrade-cases`，一行安裝時執行 `~/.local/bin/synedria upgrade-cases`，再執行同一路徑的 `serve`。Schema 5 升級前會建立備份。詳見 [案件指南](INCIDENT.md)。
