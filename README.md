# Epic Seven Guild War Rotation Bot

Automates weekly conveyor-belt fortress defense rotations (**Small Towers -> Defense Towers (2 weeks) -> Stronghold (1 week)**) across **Domino**, **Crown**, and **Log** fortresses.

## Features
- **Automatic Sunday Resets (03:05 UTC):** Rotates all 3 fortresses independently when GW prep opens and cleans up old lineup posts.
- **Captain Reminders (23:00 UTC):** Pings `@Captain` 4 hours before war lock if defenses have not been marked as assigned in-game.
- **Member Self-Service:** Members run `/link` once to save their E7 IGN, then check `/schedule` anytime for their exact upcoming Defense Tower and Stronghold dates.
- **Full Captain Controls:** Built-in slash commands for swaps, benches, roster edits, and one-click undo.

## Full Setup Guide

### Step 1: Create Your Discord Bot
1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to the **Bot** tab on the left, click **Reset Token**, and copy your token somewhere safe.
3. Scroll down on the **Bot** tab, enable **Server Members Intent**, and click **Save Changes**.
4. Go to **OAuth2 -> URL Generator**:
   - Under **Scopes**, check `bot` and `applications.commands`.
   - Under **Bot Permissions**, check `View Channels`, `Send Messages`, `Embed Links`, `Read Message History`, and `Manage Messages`.
   - Copy the generated URL at the bottom, open it in your browser, and invite the bot to your Discord server.

### Step 2: Grab Your Discord IDs
1. In Discord, open **User Settings -> Advanced** and turn on **Developer Mode**.
2. Right-click your server icon and click **Copy Server ID** (this is your `guild_id`).
3. Right-click your Guild War channel (for example, `#gw-rotation`) and click **Copy Channel ID** (this is your `channel_id`).

### Step 3: Configure and Run
1. Download all files from this repository into a folder.
2. Rename `config.example.json` to `config.json` and paste your values (`token`, `channel_id`, `guild_id`, `captain_role`).
   - *Cloud host tip (FPS.ms, Railway, etc.):* You can set `DISCORD_TOKEN`, `CHANNEL_ID`, `GUILD_ID`, and `CAPTAIN_ROLE` as environment variables instead.
3. Install `discord.py` and start the bot:
   - `pip install -r requirements.txt`
   - `python bot.py`
4. `roster.json` is created automatically on first launch.

### Step 4: Add Your Guild Roster
Once the bot is online in your server, run `/add` in Discord to assign your 30 members across `Domino`, `Crown`, and `Log` (10 members per fortress).

## Commands

### Everyone
| Command | Description |
| :--- | :--- |
| `/lineup` | View the active fortress defense assignments |
| `/schedule` | Check your upcoming Defense Tower and Stronghold dates |
| `/link` | Link your Discord account to your Epic Seven IGN |
| `/roster` | View the full rotation order across all 3 fortresses |
| `/help` | Show available bot commands |

### Captains and Admins
| Command | Description |
| :--- | :--- |
| `/rotate` | Manually advance the rotation by 1 week |
| `/swap` | Trade two members' exact spots in the rotation |
| `/bench` / `/unbench` | Pause or resume a member taking a break |
| `/add` / `/remove` / `/move` | Add, remove, or transfer members between fortresses |
| `/rebalance` | Evenly balance member counts across fortresses |
| `/undo` | Revert the last roster change |