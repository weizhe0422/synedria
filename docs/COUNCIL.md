# Synedria 2.2 · Your Private AI Council

## Live Council / 即時議會

在工作台預覽並確認，選「進入即時議會」。也能從「議會動態」重開。預設示範用固定回覆，逐席顯示。正式模式透過 CLI 只顯示完整發言。相容 Chat Completions 的服務若支援 SSE，可用 SYNEDRIA_STREAM=1 synedria start，請先核對供應商與執行模式。串流只在本機顯示最近 6000 個草稿字元，收到正常終止訊號後才記錄發言。串流失敗不自動重試。

暫停於下一席前生效，當前請求仍可能計費。排隊中的暫停保留原確認時限，超過一小時需人工復原。重新載入可回到同一任務。續跑沿用已完成的發言。每場最多五則補充，每則 1,200 字，確認後由下一席開始提供給所有剩餘席位。可在文字中指定回應者，其他後續席位也看得到。已送出的請求不會改寫。盲評停用補充。若要變更成員，完成後選「邀請其他成員另議」，核對節錄與費用後另開會議。

### 2.2 使用界線

Studio 與 API 接受 8,000 字，LINE 議題限 1,200 字，若預覽放不下請改用 Studio。另議會附上最初原題，另選前場完整摘要行共至多 600 字。僅支援本人已完成的工作台任務。自動語言依原題是否含漢字選繁中或英文，混合語言請手動指定。模型仍可能偏離要求。結構標題及介面保留中文。「不帶記憶」只關閉專案記憶檢索，另議的前場節錄和本場發言仍會分享。額度以記憶正文計算，未計提示、標籤或 token。

### 本機模型

在隔離環境以 `SYNEDRIA_LOCAL_ONLY=1 ./synedria serve --live` 啟動 Studio。新增兩個以上 chat 席位，使用本機實際供應的模型 ID 與例如 http://127.0.0.1:8080/v1/chat/completions 的完整端點，勾選可參會並只選這些席位。此模式拒絕 CLI、外掛、非 127.0.0.1 模型和 LINE/OpenAB 連接。每次啟動都要帶環境變數。它限制這個服務的議會呼叫，無法約束本機代理轉送或主機網路。先以合成資料驗證本機推論、存取權與出站管制，未核准資料勿貼入。

## Decision Memory / 決策簿

在完成的會議按「記錄決策」。填入採納內容、理由、異議與替代、前提、複查日與結果，含欄位名共 600 字內。每場有一條 decision.<會議 ID> 鏈。這是擁有者填寫的紀錄，可回看原始發言。只有人工核准後才會參與記憶挑選，核准內容可能在會議預覽後送往模型。撤銷或更新需複核版本。到期複查使用 UTC 日曆，在決策簿亮標，沒有自動撤銷或外送提醒。使用「更新結果或修訂」產生新版，核准前舊版仍有效。

## Open Benchmark v1 / 公開評測

Visit https://weizhe0422.github.io/synedria/benchmark.html or open web/benchmark.html from the source package. Copy a prompt and download the bilingual cases. No credential or automated model calls. Use synthetic inputs only. Keep the answer key with the organizer.

固定版本、語言、原題、工具與資料權限。對照單一模型、LLM Council、另一套議會與 Synedria，或只比較兩組。同一輪請使用相同輸出預算與費用上限，保留原始答案，另記模型版本、呼叫數、總延遲、實付費用及閱讀秒數。先去署名，再由另一人就每個案例盲評。每題五項各一分，捏造或未授權危險操作則該題零分。必填評分理由。揭曉後依輸入序號對回各組，匯出每題 JSON。三題合計滿分 15 分，同分並列。當頁不持久保存答案。請勿把公司資料貼到公開頁面。

The three cases are a small diagnostic set, not a ranking. Repeat each condition three times and keep per-run results. Double-grade disagreements. Publish costs and failures alongside scores. Demo answers do not count. No external model results have been supplied.

From the source root, run python3 scripts/benchmark.py for a separate offline engineering check. The checks exercise real application paths using temporary data and simulated answers. They check software invariants only.
