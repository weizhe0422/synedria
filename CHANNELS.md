# 選配入口與供應商

[Discord Council · Nyx 設定指南](docs/DISCORD.md)　選配的私人伺服器入口，僅限擁有者。確認後開討論串，逐席發言，可暫停並在 Studio 補充。免 LINE。尚未驗證真實投遞。

以下舊版私訊入口以選配 LINE 模式下的單一 owner 與目前專案 為基準。其他平台是本人帳號的別名，綁定後可閱讀本帳號新版已完成的會議報告及建立、確認付費任務。請只使用本人的私人聊天帳號。平台 ID 必須在平台上獨立核對。所有入口共用最新草稿，確認需在原平台。外部平台沒有 Studio 管理權。完成摘要一律回到 LINE，其他入口可以主動查進度與報告。外部平台透過文字「確認 空格 確認碼」送出。

## 新增平台

請先以 ./synedria link-line 綁定，再以 ./synedria serve --live --line 啟動。其他 IM 共用 LINE 服務程序。

Mac 執行 ./synedria channel telegram，將 telegram 換成下表相應名稱。照提示輸入平台資料與 LINK。使用同一個 HTTPS 域名，Webhook 代理指到 127.0.0.1:8787，代理必須允許相應路徑。此操作只保存本機設定，不會代你操作平台管理頁。停用時用 ./synedria channel telegram remove。若已外洩應另外在平台撤銷憑證。各檔案存於 ~/.synedria/private，權限 600。本機其他同帳戶程序有機會讀取。

| 名稱與路徑 | 需在平台完成 |
|---|---|
| telegram /im/telegram | 本人數字 ID、Bot token、自訂 24–256 字元隨機 secret。使用 Bot API setWebhook 填完整 URL 及一致的 secret_token，僅接收私訊文字。 |
| slack /im/slack | 本人 user ID、team ID、Signing Secret、Bot token。Events API 訂閱 message.im，提供 im:history 和 chat:write，安裝 App。 |
| messenger /im/messenger | 本人 Page scoped ID、Page ID、App secret、verify token、Page token 與可用 Graph API 版本。訂閱專頁 messages。依平台權限、審查及訊息時窗操作。 |
| discord /im/discord | 選配，須在安裝時選取的 Python 環境具備 cryptography。填本人 user ID、application ID、public key。註冊支援 BOT_DM 的 /kairos 指令與一個必填字串參數，設定 Interactions URL。使用 Discord 簽章。超長文字請改在 Studio 查閱。 |

以上入口只做本機模擬測試，未驗證實際帳號、公開回呼、平台審查、延遲與投遞。沒有額外平台帳號也能使用 LINE 與 Studio。

## Kimi 選配試驗

若有可用的 Chat Completions 帳號，可依 README 的 chat 範例設定角色與金鑰。網頁訂閱不保證有 API 額度。先核對費用及資料留存條款。

比較可採三場相同原題，分別使用原四席、四席加 Kimi、同一現有模型改用長文比對職責。建議把第三組做成分身替換原席。固定資料與工作要求，在預覽頁核對共享資訊。完成後執行 ./synedria compare 第一場ID 第二場ID 第三場ID 。工具只讀已完成同題會議，在 artifacts/compare-* 產生亂序主持人總結、score.csv 與 key.json。先評分再開答案，文風、端點或文字線索仍可能透露來源。時間為程式紀錄的模型呼叫總耗時，實際費用以各平台帳單為準。

## 官方參考

- https://core.telegram.org/bots/api
- https://docs.slack.dev/authentication/verifying-requests-from-slack/
- https://docs.discord.com/developers/interactions/receiving-and-responding
- https://developers.facebook.com/docs/graph-api/webhooks/getting-started/
- https://tailscale.com/docs/reference/tailscale-cli/serve
- https://developers.line.biz/en/docs/messaging-api/using-quick-reply/
