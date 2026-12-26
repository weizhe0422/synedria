# Discord Council · Synedria CE v1.0.0-beta.4.1

Optional, experimental and single-owner. One Nyx app receives slash commands over the Gateway. A dedicated incoming webhook posts complete seat responses into a thread. Studio uses the same local queue. No LINE, tunnel, message-content intent or inbound port is required. SDK delivery has been simulated only.

## 1. Install in a dedicated environment

Use a new Python 3.11+ virtual environment on macOS or Linux. Stop existing Studio and LINE workers after draining jobs. Back up the workspace and private configuration. The installer selects the Python executable on PATH. Keep this environment after installation.

```sh
python3 -m venv "$HOME/.venvs/synedria-ce2"
. "$HOME/.venvs/synedria-ce2/bin/activate"
python3 -m pip install 'discord.py==2.7.1'
curl -fsSL https://weizhe0422.github.io/synedria/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
synedria --version
```

For a source checkout use the same virtual environment and run `./synedria` instead. Run setup once for a new workspace. The default install without Discord requires no extra Python packages.

## 2. Connect a dedicated private server

1. As the Discord **server owner**, create a dedicated Nyx application at [Discord Developer Portal](https://discord.com/developers/applications). Install it to that server with bot and applications.commands scopes. Keep the Interactions Endpoint URL empty. Use a different application for the old /kairos DM integration.
2. In a regular text channel deny View Channel to @everyone. Grant access only to Nyx (bot or bot-managed role) and the server owner. Give the bot View Channel, Send Messages, Create Public Threads, Send Messages in Threads and Read Message History. Allow the owner to use application commands. Do not grant Administrator. Do not reuse a community server.
3. Create a dedicated incoming webhook in the same channel. Enable developer mode to copy the server, channel and owner IDs. Keep the bot token and webhook URL private.
4. Run `synedria discord-setup` in a private terminal. Enter server ID, channel ID, owner user ID, bot token and webhook URL. Type LINK. Settings are stored locally in private/nyx.json (0600, unencrypted). Other processes running as your account may read them.
5. Run `synedria discord --register` for first use. This synchronizes guild commands for this dedicated application. It declines unrelated existing command names. Wait for Nyx connected. Subsequent starts use `synedria discord`. Studio runs alongside it on localhost. Use `synedria token` in another terminal if necessary.

## 3. Verify with synthetic text

- Select /council in the restricted parent channel. Try topic “3 seconds vs 900 seconds”, mode quick, agents Claude,Codex. Review the private preview. Cancel first, then repeat and confirm. Expect one thread with two proposals and a summary. Confirm within 180 seconds. New drafts replace older drafts across entry points.
- Pause before the next seat, add a note and resume. Check the same meeting in Studio. An active request can still finish and be billed. Notes are shared with remaining seats. Blind meetings hide turns until completion and disable notes. Completed transcripts identify authors.
- For a targeted follow-up choose /council, solo, one agent, and the previous 16-character Discord meeting ID. Review the original topic and summary excerpt. The combined limit is 1,200 characters. Each confirmed follow-up opens another thread.
- /reviews returns pending memory and decision review counts. Nyx checks every five minutes and posts changed nonzero counts. Review and approve in Studio only.
- Verify another account and another channel cannot create jobs. Check a stopped webhook against Studio. Do not resubmit a charged meeting to repair a notification.
- For real calls stop the demo when idle and run `synedria discord --live`. Real providers require local setup and can charge fees. Only enable trusted profiles. Start with synthetic data.

## Boundaries and recovery

This is a **public thread inside a restricted parent**. Administrators and anyone later granted access can read it. The bot does not enforce confidentiality against Discord or administrators. Even demo mode sends text to Discord. Seat icons are fetched from the project Pages site. Discord drafts skip automatic project memory and local skills. Outputs and quoted excerpts can still contain sensitive information. Local-only mode blocks this connector. Never send protected incident data.

Discord and LINE server modes are mutually exclusive per workspace. All Studio controls still apply. During a running process, only Discord-originated meetings are mirrored. The delivery cursor and buttons are session-local. On restart or delivery failure, check Studio for the authoritative transcript. No automatic restart replay, exactly-once delivery guarantee or automatic model retry. Controls expire after an hour of inactivity. Cancel applies to drafts only. If a credential leaks, stop the process, rotate the token and webhook in Discord, then reconfigure. To disable, drain jobs, stop the process, revoke the webhook and bot installation and start ordinary Studio.

## 繁體中文快速操作

依上方指令安裝獨立 Python 環境。使用專屬 Discord 伺服器，由伺服器擁有者操作。建立專用 Nyx Bot、限制一般文字頻道及建立同頻道 Webhook。禁止 @everyone 檢視頻道，只允許本人及 Nyx，勿授予管理員權限。討論串沿用父頻道權限，伺服器管理員仍可閱讀。

執行 `synedria discord-setup`，依序輸入伺服器、頻道、本人 ID 及兩項憑證。首次以 `synedria discord --register` 註冊指令，之後用 `synedria discord`。先用合成資料測試 /council 和 /reviews。示範模式仍會傳送資料至 Discord。確認後每場建立一個討論串，盲評結束才公布發言。草稿可取消，執行中可在下一席前暫停、補充、續跑。指定單席與 previous 可另開追問。審核仍在 Studio 完成。重新啟動後請回 Studio 查閱舊會議。

實際投遞尚待驗證。只在確認外送條款與計費後使用 `synedria discord --live`。禁止傳送公司機密、真實 SQL、客戶資料或憑證。
