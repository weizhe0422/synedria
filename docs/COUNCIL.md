# Synedria 2.1 · Your Private AI Council

## Live Council / 即時議會

在工作台預覽並確認，選「進入即時議會」。也能從「議會動態」重開。預設示範用固定回覆，逐席顯示。正式模式透過 CLI 只顯示完整發言。相容 Chat Completions 的服務若支援 SSE，可用 SYNEDRIA_STREAM=1 synedria start，請先核對供應商與執行模式。串流只在本機顯示最近 6000 個草稿字元，收到正常終止訊號後才記錄發言。串流失敗不自動重試。

暫停於下一席前生效，當前請求仍可能計費。排隊中的暫停保留原確認時限，超過一小時需人工復原。重新載入可回到同一任務。續跑沿用已完成的發言。每場最多五則補充，每則 400 字，確認後由下一席開始提供給所有剩餘席位。可在文字中指定回應者，其他後續席位也看得到。已送出的請求不會改寫。盲評停用補充。若要變更成員，完成後選「邀請其他成員另議」，核對節錄與費用後另開會議。

## Decision Memory / 決策簿

在完成的會議按「記錄決策」。填入採納內容、理由、異議與替代、前提、複查日與結果，含欄位名共 600 字內。每場有一條 decision.<會議 ID> 鏈。這是擁有者填寫的紀錄，可回看原始發言。只有人工核准後才會參與記憶挑選，核准內容可能在會議預覽後送往模型。撤銷或更新需複核版本。到期複查使用 UTC 日曆，在決策簿亮標，沒有自動撤銷或外送提醒。使用「更新結果或修訂」產生新版，核准前舊版仍有效。

## Open Benchmark v1 / 公開評測

Visit https://synedria.weizhe-chang.chatgpt.site/benchmark.html or open web/benchmark.html from the source package. Copy a prompt and download the bilingual cases. No credential or automated model calls. Use synthetic inputs only. Keep the answer key with the organizer.

固定版本、語言、原題、工具與資料權限。對照單一模型、LLM Council、另一套議會與 Synedria，或只比較兩組。同一輪請使用相同輸出預算與費用上限，保留原始答案，另記模型版本、呼叫數、總延遲、實付費用及閱讀秒數。先去署名，再由另一人就每個案例盲評。每題五項各一分，捏造或未授權危險操作則該題零分。必填評分理由。揭曉後依輸入序號對回各組，匯出每題 JSON。三題合計滿分 15 分，同分並列。當頁不持久保存答案。請勿把公司資料貼到公開頁面。

The three cases are a small diagnostic set, not a ranking. Repeat each condition three times and keep per-run results. Double-grade disagreements. Publish costs and failures alongside scores. Demo answers do not count. No external model results have been supplied.

From the source root, run python3 scripts/benchmark.py for a separate offline engineering check. The checks exercise real application paths using temporary data and simulated answers. They check software invariants only.
