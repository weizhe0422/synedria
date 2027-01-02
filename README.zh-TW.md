# Synedria Community Edition v1.0.0-rc.1

**RC1 · 發布候選版**。預設安裝 RC1，功能已凍結，正式版仍待實機驗收。執行 `synedria acceptance`，可在暫存工作區預演四席九步和還原。Studio 主要操作可切換中英文，部分進階說明與伺服器訊息保留原文。[實機驗收](RELEASE-CHECKS.md) · [20 題雙語盲評](https://weizhe0422.github.io/synedria/benchmark.html#zh) · [Beta 7](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-beta.7)

**Beta 7 · [任務結案與復原](https://weizhe0422.github.io/synedria/#reliability)**。未結任務可由擁有者核對後結案，保留紀錄且不重送模型。備份會先在空白工作區實際還原。重演並列條件差異、供應商回報用量與人工評分。[驗收清單](RELEASE-CHECKS.md) · [操作指南](docs/OPERATIONS.md)

**Beta 6 · [策略記憶、會後反思與議會重演](https://weizhe0422.github.io/synedria/#strategy)**　從已完成的議會開啟「反思與重演」，核准一條檢查方法，再選擇是否套用到重演。[操作與限制](docs/OPERATIONS.md)

**Beta 5 · 證據與決策回訪**　[讀取 GitHub 公開文件](docs/RESEARCH.md)，並列提案與互評，逐條判讀引文，依核准版本回填實際結果。[操作畫面](https://weizhe0422.github.io/synedria/#evidence) · [三組盲評](https://weizhe0422.github.io/synedria/benchmark.html#zh)

**復原更新** · 在 Studio 開啟中斷的議會，檢查各席時間軸、來源編號及暫存回答。可確認單席重試、略過互評，或指定另一位同場成員代為具名互評。[復原指南](docs/OPERATIONS.md)

[![Community Edition v1.0.0-rc.1](https://img.shields.io/badge/Community_Edition-v1.0.0--rc.1-0e766e?style=flat-square)](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1) [![Public Beta](https://img.shields.io/badge/Public_Beta-854d0e?style=flat-square)](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1)

召集你的 AI 團隊，記住每次決策的理由。

**[下載 CE 候選版 ZIP](https://weizhe0422.github.io/synedria/Synedria-CE-1.0.0-rc.1.zip)** · [安裝指南](https://weizhe0422.github.io/synedria/) · [發行說明與校驗檔](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1) · [歷史版本](https://github.com/weizhe0422/synedria/releases)

**Beta 4 新增 [Research Agent](docs/RESEARCH.md)**　同意後搜尋公開資料，勾選摘錄，獨立提案後才分享。支援逐字引用檢查。[查看操作畫面](https://weizhe0422.github.io/synedria/#research)。

**Beta 3 新增 [議會營運](docs/OPERATIONS.md#agent-operations)**　獨立席位每批最多四席。Studio 每兩秒更新執行狀態，集中處理暫停、異常、提案、記憶及案件複審。[查看實際畫面](https://weizhe0422.github.io/synedria/#operations)。

[Discord Council · Nyx 設定指南](docs/DISCORD.md)　選配的私人伺服器入口，僅限擁有者。確認後開討論串，逐席發言，可暫停並在 Studio 補充。免 LINE。尚未驗證真實投遞。

> 新使用者請從上方的 CE 候選版開始。GitHub 標示為 Latest 的 4.0.0 屬於舊版系列。

社群版沿用 4.0.0 的功能，獨立編號。官網安裝程式預設安裝 CE 候選版。固定版本請指定 `ce-v1.0.0-rc.1`，僅在同一系列內比較版號。切換前請排空任務、停止服務並備份工作區與私人設定。Schema 5、6 均維持原樣。

Studio 監控中心提供執行路徑、用量估算、提案分權與決策回填統計。工作台可依題建議單席或議會。

[CE 操作指南](docs/OPERATIONS.md) · 決策追蹤、唯讀 MCP、選用 Meta Muse、macOS 登入常駐與加密備份副本。

搜尋舊案、核對證據行號，追蹤前提失效和異議。[複審與加密備份](docs/INCIDENT.md) · [五組盲評](docs/INCIDENT-PILOT.md)。Schema 6 不需遷移，更新前先排空工作。

[事故案件與重演](docs/INCIDENT.md) · [五題盲評](docs/INCIDENT-PILOT.md)

各席先獨立判斷，再審查其他假設。可回到指定時間點重演，逐條核對預測、異議和實際結果。啟用案件簿前請停止服務，執行 `synedria upgrade-cases`。

[Live Council · Decision Memory · Open Benchmark](docs/COUNCIL.md)

[Synedria · 安裝與指南](https://weizhe0422.github.io/synedria/)

```sh
curl -fsSL https://weizhe0422.github.io/synedria/install.sh | sh
```

可先下載腳本檢閱。安裝後執行 `~/.local/bin/synedria start`。下方為原始碼安裝方式。

[English](README.md) · [系統架構](docs/ARCHITECTURE.md) · [安全邊界](SECURITY.md) · [資料搬遷](docs/MIGRATION.md) · [參與開發](CONTRIBUTING.md)

單一擁有者、可分權提案的自架的多 Agent 會議工作台。可比較提案、追蹤分歧、審核長期記憶。此版供評估，建議先用模擬資料驗證，Studio 僅供本機使用。

支援 Python 3.11 以上、macOS 或 Linux。預設資料在 ~/.synedria，沒有連到舊版 ~/Kairos。請在解壓目錄執行。

```bash
chmod +x install.sh synedria tests.sh
./install.sh
./synedria start
```

[首次安裝與操作](docs/INSTALL.zh-TW.md)

![安裝精靈席位選擇範例](docs/console.png)

在瀏覽器開啟終端機顯示的網址，預設 http://127.0.0.1:8891/ ，貼上終端機登入碼。若未顯示，在同一資料目錄設定下另開終端機執行 ./synedria token。請勿傳送登入碼。選取工程審查、產品決策或事故研判，填入議題，預覽後確認。示範會產生真正的本機會議與備份，使用固定回覆，不會呼叫模型。工作完成後按 Ctrl+C 停止。

正式使用請另設資料目錄。每次新開終端機要重設同一個 SYNEDRIA_HOME。若要搬遷，請直接看 [遷移指南](docs/MIGRATION.md)，還原前不要 init。

```bash
export SYNEDRIA_HOME="$HOME/.synedria-personal"
./synedria init --project AI-Lab
./synedria agent check
./synedria serve --live
```

請先確認 CLI 登入、模型 ID、權限及服務條款。啟動後會接續同模式的已核准排隊工作。新會議須先預覽，在原入口確認後才會送出。不同平台共用最新草稿。正式模式會將所示議題與相關內容提供給入選的供應商，可能計費。未啟用 OpenAB 時，發布標記代表本機紀錄。若使用本人 LINE，先停服務，執行 ./synedria link-line，再用 ./synedria serve --live --line。選配 OpenAB 加上 --openab。詳見 CHANNELS.md。

## 常用操作

- ./synedria status 檢查資料庫、任務與 CLI 路徑。./synedria rotate 換新登入碼。
- ./synedria agent list 列出角色。成員管理可新增分身，--line on 同時開放工作台與通訊入口。
- ./synedria ingest notes.txt 建立待審知識段落。只接受小型 UTF-8 純文字。逐筆核准前不會注入會議。文件更新後請自行撤銷舊段落。
- ./synedria search 關鍵字 搜尋已核准內容。會議以關鍵字另外挑選記憶，請以預覽為準。
- ./synedria report 會議ID 匯出本機報告。./synedria compare ID1 ID2 產生相同議題的匿名人工評分包。
- ./synedria snapshot 建立手動快照。./synedria drill 目錄 核對內容。python3 app/rehearse.py 目錄 實際還原至暫存目錄。
- 已中斷工作請先對帳。必要時以 ./synedria recover 會議ID 加上原服務相同的 --live、--line、--openab 旗標。重送可能重複計費。

歷史記錄可延續原始問題及上場完整摘要行。引文驗收只比對 [M4]「八字以上的原文」這種格式，無法自行驗證 Oracle 等外部技術事實。請用 REGRESSION.md 人工檢視推論。

目前為單一擁有者、每個資料目錄一個使用中的專案。自訂 teams.json 與 skills/Claude.txt 等技能放在資料目錄。技能只影響文字提示。供應商、Docker 與 SDK 設定請見 README.md 和 docs/API.md。
