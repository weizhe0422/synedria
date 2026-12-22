# Synedria 2.2 · Incident Council 開發規格草案

這是最初的設計提案。2.2.0 實作範圍以 [案件操作指南](INCIDENT.md) 為準，採用追加式日誌，未自動發布為核准記憶。首批使用者是初步處置後仍須追查原因的 DBA 與 SRE，當班緊急止血沿用既有程序。

## 入口與資料邊界

先問能否外送。未知時只允許離線草稿，限地端時只開核准且已驗證的內部推論服務。使用者貼上文字或 log 即能建立未命名 Case 和第一筆 Evidence，標題、影響與結果可後補。送模型前顯示去識別化後的文字、目的地、成本上限，另行確認。原始附件預設留本機，紀錄內容雜湊、來源及行號範圍，修訂建立新證據。資料視為引文，不能改變工具權限。公開示例僅用合成資料。

## 五個實體

所有 ID 使用不可重用識別碼。關聯同驗 project、case_id，所有時間存 UTC，未知不得假填。每次變更追加 actor、recorded_at 與來源。以下為邏輯欄位。

| 實體 | 必要欄位與約束 |
|---|---|
| Case | case_id、project、created_at、classification、title?、status。以 case_meetings 連多場會議，同案可沒有決策 |
| Evidence | evidence_id、case_id、occurred_at?、known_at、captured_at、excerpt、source_ref、digest、supersedes?。無可信得知時間時以收件時間為上界並標記 |
| Hypothesis | hypothesis_id、case_id、revision、claim、test、support_ids、counter_ids、state、speaker_ref。待驗、支持、排除、無法判定可並存於不同假設，允許多因，支持不自動等同根因 |
| Decision | decision_id、revision、case_id、adopted_text、hypothesis_refs、items、confirmed_at、supersedes、memory_id?。items 含 item_id、kind、text、author、evidence_refs。kind 為前提、預測、異議或推翻條件。未變條目沿用 ID，改寫須新 ID 並指向前身 |
| Outcome | outcome_id、case_id、decision_ref?、observed_at、known_at、evidence_ids、assessments、lesson、supersedes?。逐條引用特定版本與 item_id 或 hypothesis_ref，判定成立、未成立或無法判定，另記是否採納。無決策也能結案 |

## 時序與試驗

- T0 凍結當時可見的原題和證據版本。重演只用 known_at 不晚於截點且有來源佐證的資料，排除後見補記、後續摘要和結果。發生於事故前、事後才取得的 log 不得帶入。
- T1 同題獨立作答。隱去模型、人格、角色提示、其他提案與歷史案例統計。必要操作限制始終生效。保存各席輸入快照、模型版本、提示版本及用量。
- T2 全部獨立答案封存後，才揭露可分享歷史記憶和核准案例，附案例 ID、樣本數和篩選條件。輪派支持、反駁與查核，記錄輪派種子，不自評。人可確認決策或只留下假設。
- T3 人工回填結果與證據，允許多次觀測及無法判定。Lesson 須另審才成為可共享記憶。T0 到 T3 均追加保存，更正另建快照，既有快照不可被改寫。

## 遷移及驗收

1. 停寫、備份 Schema 5、空白還原演練。比對舊表欄位、主鍵、逐列內容與完整性。新版排除舊寫入者。
2. 在 BEGIN IMMEDIATE 內複查版本，再新增五類表、case_meetings、快照與只追加稽核表、版本唯一鍵及跨案外鍵。索引 project、case_id、known_at。禁止更新或刪除已封存列。舊文字保留原狀，只能經人工連結，禁止事後推算預測。最後設定 user_version=6 再提交。重跑驗證後跳過，未知版本拒絕。
3. 決策確認時檢查 expected_revision，永久保留版本計數，撤銷也遞增。發布記憶時依 M4「核准新版時，撤銷舊版、寫入新版與記錄事件在同一筆交易中完成。」同交易維護關聯及 revision，衝突退回重審。未核准不可注入。
4. 驗收同案多會、沒有決策的結案、多根因、失效前提、晚到證據、盲評隔離、並發與 ABA、故障回滾、舊資料一致。恢復寫入前失敗即還原原版與備份。已產生新版寫入時先停寫並保留兩版對帳，不可直接覆蓋。
5. 初期記錄主動重開舊案次數、回填次數和逐次回答「這次查閱有改變做法嗎？」結果分有、無、不確定、未答。排除自動曝光。不以小樣本排名。盲評試行另見 docs/INCIDENT-PILOT.md。
