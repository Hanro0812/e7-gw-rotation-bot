# Epic Seven Guild War Rotation Bot

A verified, open-source Discord bot that automates weekly conveyor-belt fortress defense rotations (**Small Towers -> Defense Towers (2 weeks) -> Stronghold (1 week)**) across **Domino**, **Crown**, and **Log** fortresses.

## Quick Start: 1-Click Invite (No Hosting Required)

Add the hosted bot directly to your guild's Discord server in 30 seconds:

1. **[Click here to Invite GW Rotation Bot to Your Server](https://discord.com/oauth2/authorize?client_id=1573202716165935144&permissions=93184&integration_type=0&scope=bot+applications.commands)**
2. In Discord, run **`/setup`** (`channel: #gw-rotation`, `captain_role: @Captain`) to set your announcement channel and captain permissions.
3. Add your 30 members using **`/bulk_add`** (up to 10 comma-separated names per fortress) or **`/add`**.
4. Run **`/lineup`** to post your active rotation!

---

## Features
- **Automatic Sunday Resets (03:05 UTC):** Rotates all 3 fortresses independently when GW prep opens and cleans up old lineup posts.
- **In-Game Assignment Tracking & Reminders (23:00 UTC):** Includes a **Mark as Assigned in Game** button for captains, and pings your Captain role 4 hours before war lock if defenses haven't been marked assigned yet.
- **Member Self-Service:** Members run `/link` once to save their E7 IGN, then check `/schedule` anytime for their exact upcoming Defense Tower and Stronghold dates.
- **Full Captain Controls:** Built-in slash commands for bulk imports, swaps, vacation benches, roster edits, and one-click undo.
- **Per-Server Data Isolation:** Each server's roster and settings are stored independently (`data/{guild_id}.json`).

---

## Commands

### Everyone
| Command | Description |
| :--- | :--- |
| `/lineup` | View the active fortress defense assignments |
| `/next` | Preview next week's lineup without changing the active rotation |
| `/schedule` | Privately check upcoming Defense Tower and Stronghold dates |
| `/link` | Link your Discord account to your Epic Seven IGN |
| `/about` | View bot version, server count, and developer info |
| `/help` | Show available bot commands |

### Captains and Admins
| Command | Description |
| :--- | :--- |
| `/setup` | Configure the announcement channel and Captain role (Admin only) |
| `/bulk_add` | Add up to 10 comma-separated members to a fortress at once |
| `/rotate` | Manually advance the rotation by 1 week |
| `/swap` | Trade two members' exact spots in the rotation |
| `/bench` / `/unbench` | Pause or resume a member taking a break |
| `/add` / `/remove` / `/move` | Add, remove, or transfer members between fortresses |
| `/rebalance` | Evenly balance member counts across fortresses |
| `/undo` | Revert the last roster change |

---

## Self-Hosting Guide (Optional)

If you prefer to run your own instance instead of using the 1-click invite link:

### Step 1: Create Your Discord Bot
1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to the **Bot** tab on the left, click **Reset Token**, and copy your token somewhere safe.
3. Scroll down on the **Bot** tab, enable **Server Members Intent**, and click **Save Changes**.
4. Go to **OAuth2 -> URL Generator**:
   - Under **Scopes**, check `bot` and `applications.commands`.
   - Under **Bot Permissions**, check `View Channels`, `Send Messages`, `Embed Links`, `Read Message History`, and `Manage Messages`.
   - Copy the generated URL at the bottom, open it in your browser, and invite the bot to your Discord server.

### Step 2: Configure and Run
1. Download all files from this repository into a folder.
2. Rename `config.example.json` to `config.json` and paste your bot token:
   ```json
   {
     "token": "YOUR_DISCORD_BOT_TOKEN_HERE"
   }
   ```
   - *Cloud host tip (FPS.ms, Railway, etc.):* You can set `DISCORD_TOKEN` as an environment variable instead.
3. Install `discord.py` and start the bot:
   - `pip install -r requirements.txt`
   - `python bot.py`
4. Server roster files (`data/{guild_id}.json`) are created automatically on startup.

### Step 3: Configure Your Server in Discord
Once the bot is online in your server, run **`/setup`** to pick your announcement channel and Captain role, then populate your roster with **`/bulk_add`** or **`/add`**.

---

## Policies & License
- [Terms of Service](TERMS.md)
- [Privacy Policy](PRIVACY.md)
- Licensed under the [MIT License](LICENSE)
