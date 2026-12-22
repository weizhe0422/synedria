# 從 v1.0.1 搬遷或並行試用

v2 使用獨立的資料目錄與服務埠。第一次只執行 ./synedria demo 即可。正式搬遷必須使用新的空白目錄。不要直接複製使用中的 SQLite 檔，勿將 SYNEDRIA_HOME 指向 ~/Kairos。

## 1. 建立回復點

等所有正式任務完成，確認沒有 unknown 與待送通知。舊服務若由 launchd 管理，停止前確認沒有人使用。外部 Tunnel 先停止轉送至 8787。下列指令會停止舊服務，試用版不需要這一步。

```bash
cd ~/Kairos
./kairos status
./kairos stop
set -o pipefail
SNAP="$(./kairos snapshot | tail -n 1)"
test -f "$SNAP/manifest.json" && ./kairos drill "$SNAP"
```

寫下 digest、角色雜湊、會議、發言、有效記憶和最後事件數量。加密保存整個快照目錄。快照包括 SQLite、角色與 manifest。請另存自訂 teams.json、skills、信任的外掛原始碼與必要設定。憑證、CLI 登入、OpenAB 自身歷史、報告檔案及 launchd 設定不會隨快照還原。

## 2. 演練與正式匯入

在同一個終端機執行。若另換電腦，請設定 SNAP 為複製後的絕對目錄。僅使用可信來源的備份，雜湊只檢查一致性。先對照原機 manifest。若演練未通過請停止。

```bash
cd ~/Downloads/synedria
chmod +x synedria
python3 -B app/rehearse.py "$SNAP"
```

確認 REHEARSAL PASS。使用專用空白目錄，還原前不要執行 init 或 demo。以下設定要在後續每個新終端機重設。

```bash
export SYNEDRIA_HOME="$HOME/.synedria-migrated"
./synedria restore "$SNAP" --project AI-Lab
./synedria status
./synedria serve
```

輸入 RESTORE 前比對快照。若拒絕覆寫，選另一空目錄，保留原資料。開 http://127.0.0.1:8891/ 查閱舊會議、角色及記憶。此時不必建立新會議。若舊庫沒有綁定帳號，v2 第一次使用會新增本機 owner，因此完整雜湊可能在開啟後改變。應核對還原當下的 digest 與後續各表記錄。既有已綁定的 LINE 身分保留，不自動對外發送。

## 3. 切換

完成後 Ctrl+C。先在新機登入供應商 CLI，檢查模型名稱。沿用同一位 LINE 使用者時，用 ./synedria link-line 重新輸入 Channel secret、Your user ID、Channel access token。需要 OpenAB 時獨立部署 8790 及密鑰。以 ./synedria serve --live --line --openab 啟動，未使用的入口請省略旗標。新機驗證本機工作台、LINE Verify、本人私訊與一場已明確同意的付費測試。只保留一台可寫。Studio 不應放在公開 Tunnel。

v2 是前景服務。舊版 launchd 不會接管新版。需要常駐時，請另外管理服務、固定網域、程序重啟及登入後 CLI 環境，實機演練重新開機和斷線。上述步驟沒有驗證 Mac mini 無人值守。新機已寫入資料後如需回切，先停寫、建立新快照，以另一個空目錄和同一 v2 程式反向搬遷，核對增量後才恢復舊機。不要以 v1 舊快照蓋回。不要讓 v1 直接打開 v2 的資料庫。
