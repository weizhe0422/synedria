# Research Agent · CE v1.0.0-beta.5

## Public GitHub files

Choose GitHub · README、文件或程式碼 in the Research Agent panel. Enter weizhe0422/synedria for the default README or weizhe0422/synedria/app/research.py#L1-L60 for a line range. Consent applies to a single GET to api.github.com on the public default branch. No personal access token, arbitrary URL, redirects or repository execution. Default 100 lines, maximum 300 lines per request. Only UTF-8 files up to 350,000 bytes and responses up to 512 KiB. Up to 24 passages of 30 lines and 1,200 characters each. Blank or suspected sensitive passages are omitted. Long lines can prevent a result. Select up to five passages. The file digest and stored excerpt identify the captured data even if a branch link later changes. Check the original source before publishing conclusions.

公開檔案調查限人工指定 GitHub 路徑。獨立提案後才分享勾選的摘錄。資料經過濾仍可能含敏感內容或誤導指令，送出前請逐段檢查。

## Investigate a public question

Use a configured workspace. Finish pending jobs, back up the workspace and stop older services before upgrading. Start Studio in a terminal with `SYNEDRIA_RESEARCH=1 synedria serve --live`. Use `./synedria` for a source checkout. The public search panel is off by default. Demo and SYNEDRIA_LOCAL_ONLY=1 block it even with the switch enabled.

1. Open the owner dashboard and expand **Research Agent · 唯讀調查**. Choose Chinese or English Wikipedia, public GitHub repositories or Brave Web Search. Brave requires your own SYNEDRIA_BRAVE_KEY in the service environment. Keep credentials out of prompts, command history and source files.
2. Enter public keywords such as SQLite WAL. Check the destination and explicitly consent. The selected search provider receives only the search phrase and standard request metadata. Limits or charges may apply. Never submit private incident data.
3. Inspect the snippets and open original sources independently. Following a link leaves Studio. Select up to five records across searches within 15 minutes of each retrieval. Clear the results manually to start over.
4. Preview a new quick, standard or blind council. Review the list of recipients and selected excerpts before confirming. Live model calls can cost money. Independent proposals see no search results. Peer reviewers and the host receive the same selected records. Quick mode shares only with the host. Outputs may include quotes in configured notifications or Room.
5. In meeting history, open the sources panel to see titles, HTTPS links, retrieval times and excerpt fingerprints. Compare citations such as [R1]「database engine」 with the captured snippets. Exact matching checks at least eight contiguous characters of a normalized snippet. Missing citations and mismatches flag the check without blocking publication. A match does not establish truth or entailment.

## Boundaries

The Research Agent is a deterministic retrieval worker. No additional LLM call, autonomous browsing, full-page crawling, URL fetch, shell, write tool or database migration. Tools return public search snippets or selected file passages, never approved memories. Selection tickets are random, scoped to project and owner, cached in process and lost on restart. Preview stores selected data in the local job, including cancelled drafts. Completed runs retain the snapshot in SQLite. Subsequent follow-ups may include quotations in prior discussion. Research attachments are excluded from incident replay and continuation requests.

Studio owner API (POST /api using existing Studio authentication): research_tools lists providers and availability. research takes tool (wiki.zh, wiki.en, github or web), query and consent=true. Pass selected tickets as research_ids to command at preview. sources takes a meeting id. Providers use fixed HTTPS GET endpoints with no redirect following, a 512 KiB response limit and two simultaneous requests per process. Only provider-defined fields enter the council. Treat sources as untrusted. Credential checks are heuristic. Local-only disables this feature, not an OS network sandbox.

## 繁體中文

在已設定完成的工作區執行 `SYNEDRIA_RESEARCH=1 synedria serve --live`。工作台展開「唯讀調查」，選服務、填公開關鍵字並同意外送。勾選摘錄後預覽新快議、圓桌或盲評。搜尋與模型費用分開計算。Brave 全網搜尋需自行提供 SYNEDRIA_BRAVE_KEY。中文、英文維基百科與 GitHub 公開專案搜尋免填金鑰。地端限定與示範模式禁止搜尋。

獨立提案後才分享摘錄。會議紀錄可回看網址、時間及摘錄指紋。引用核對只檢查文字吻合，不判定事實真偽。搜尋內容可能包含誤導或惡意指令。請先檢查來源，切勿送出公司 SQL、日誌或個資。關閉時移除環境設定並重啟，既有紀錄仍保留。
