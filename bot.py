"""
Epic Seven Guild War Defense Rotation Bot
==========================================
Automates weekly conveyor-belt fortress defense assignments (Small Towers ->
Defense Towers -> Stronghold), member schedules, vacation benching, and
captain assignment reminders.

Author: Hanro 
Discord: adoholic
Built with: Python & discord.py
Year: 2026
"""

__author__ = "Hanro"
__version__ = "2.1.2"

import os
import json
import shutil
import datetime
import discord
from discord import app_commands
from discord.ext import commands, tasks

# ================= CONFIGURATION =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
ROSTER_FILE = os.path.join(BASE_DIR, "roster.json")
BACKUP_FILE = os.path.join(BASE_DIR, "roster_backup.json")

_cfg = {}
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        _cfg = json.load(f)

TOKEN = os.environ.get("DISCORD_TOKEN") or _cfg["token"]
ANNOUNCEMENT_CHANNEL_ID = int(
    os.environ.get("CHANNEL_ID") or _cfg["channel_id"]
)
GUILD_ID = int(os.environ.get("GUILD_ID") or _cfg["guild_id"])
CAPTAIN_ROLE_NAME = os.environ.get("CAPTAIN_ROLE") or _cfg["captain_role"]
MY_GUILD = discord.Object(id=GUILD_ID)

# Sunday 03:05 UTC (E7 GW prep unlock) & Sunday 23:00 UTC (4h warning before lock)
POST_TIME_UTC = datetime.time(hour=3, minute=5, tzinfo=datetime.timezone.utc)
REMINDER_TIME_UTC = datetime.time(hour=23, minute=0, tzinfo=datetime.timezone.utc)
TARGET_WEEKDAY = 6  # Monday = 0 ... Sunday = 6
# =================================================

FORTRESS_KEYS = ["domino", "crown", "log"]
FORTRESS_LABELS = {
    "domino": "🏰 Domino Fortress (Left)",
    "crown": "👑 Crown Fortress (Middle)",
    "log": "🪵 Log Fortress (Right)"
}

def load_roster():
    if not os.path.exists(ROSTER_FILE):
        default_data = {
            "domino": {"index": 0, "members": []},
            "crown": {"index": 0, "members": []},
            "log": {"index": 0, "members": []},
            "links": {},
            "benched": [],
            "pending_msg_id": None,
            "assigned_by": None,
            "assigned_at": None
        }
        save_roster(default_data)
        return default_data

    with open(ROSTER_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("links", {})
    data.setdefault("benched", [])
    data.setdefault("pending_msg_id", None)
    data.setdefault("assigned_by", None)
    data.setdefault("assigned_at", None)
    return data

def save_roster(data):
    if os.path.exists(ROSTER_FILE):
        shutil.copy2(ROSTER_FILE, BACKUP_FILE)
    with open(ROSTER_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def user_is_captain(interaction: discord.Interaction) -> bool:
    if interaction.user.guild_permissions.administrator:
        return True
    role_lower = CAPTAIN_ROLE_NAME.lower()
    return any(r.name.lower() == role_lower for r in interaction.user.roles)

def is_captain():
    async def predicate(interaction: discord.Interaction) -> bool:
        if user_is_captain(interaction):
            return True
        await interaction.response.send_message(
            f"❌ Only **{CAPTAIN_ROLE_NAME}** or Admins can use this.",
            ephemeral=True
        )
        return False
    return app_commands.check(predicate)

async def member_autocomplete(
    interaction: discord.Interaction,
    current: str
) -> list[app_commands.Choice[str]]:
    data = load_roster()
    search = (current or "").strip().lower()
    choices = []
    for key in FORTRESS_KEYS:
        for m in data[key]["members"]:
            name = str(m)
            if search in name.lower():
                label = f"{name} ({key.capitalize()})"
                choices.append(
                    app_commands.Choice(name=label[:100], value=name[:100])
                )
    return choices[:25]

async def benched_autocomplete(
    interaction: discord.Interaction,
    current: str
) -> list[app_commands.Choice[str]]:
    data = load_roster()
    search = (current or "").strip().lower()
    choices = []
    for entry in data.get("benched", []):
        name = entry["name"]
        fort = entry["fortress"].capitalize()
        if search in name.lower():
            label = f"{name} (From {fort})"
            choices.append(
                app_commands.Choice(name=label[:100], value=name[:100])
            )
    return choices[:25]

def get_ordered_fortress(data, key):
    members = data[key]["members"]
    total = len(members)
    if total == 0:
        return []
    idx = data[key]["index"] % total
    return [members[(idx + i) % total] for i in range(total)]

def get_next_sunday_utc() -> datetime.datetime:
    now = datetime.datetime.now(datetime.timezone.utc)
    days_ahead = (TARGET_WEEKDAY - now.weekday()) % 7
    target = now.replace(hour=3, minute=5, second=0, microsecond=0)
    target += datetime.timedelta(days=days_ahead)
    if target <= now:
        target += datetime.timedelta(days=7)
    return target

def format_weeks_away(weeks: int, next_sun: datetime.datetime) -> str:
    if weeks == 0:
        return "**This week** (Active now!)"
    target_date = next_sun + datetime.timedelta(weeks=weeks - 1)
    unix_ts = int(target_date.timestamp())
    wk_label = "week" if weeks == 1 else "weeks"
    return f"In **{weeks} {wk_label}** (<t:{unix_ts}:D>)"

def build_lineup_embed(
    data,
    title="⚔️ Weekly Guild War Fortress Lineup",
    offset=0,
    footer_note=None
):
    desc = (
        "Conveyor rotation: **Small Towers → "
        "Defense Towers (2 wks) → Stronghold (1 wk)**.\n"
        "Assign these defenses before Monday's war starts (03:00 UTC)!"
    )

    assigned_by = data.get("assigned_by") if offset == 0 else None
    assigned_at = data.get("assigned_at") if offset == 0 else None
    if assigned_by and assigned_at:
        desc += (
            f"\n\n✅ **Assigned in-game by {assigned_by}** "
            f"(<t:{assigned_at}:f>)"
        )

    embed = discord.Embed(
        title=title,
        description=desc,
        color=discord.Color.gold() if offset == 0 else discord.Color.blurple()
    )

    for key in FORTRESS_KEYS:
        members = data[key]["members"]
        total = len(members)
        if total == 0:
            embed.add_field(
                name=FORTRESS_LABELS[key],
                value="*No members assigned*",
                inline=False
            )
            continue

        idx = (data[key]["index"] + offset) % total
        stronghold = members[idx]
        t1 = members[(idx + 1) % total] if total > 1 else "None"
        t2 = members[(idx + 2) % total] if total > 2 else "None"
        small = [members[(idx + i) % total] for i in range(3, total)]
        small_str = ", ".join(small) if small else "None"

        val = (
            f"**Stronghold (T3):** {stronghold}\n"
            f"**Defense Towers (T2):** {t1}, {t2}\n"
            f"**Small Towers (T1):** {small_str}"
        )
        embed.add_field(
            name=f"{FORTRESS_LABELS[key]} ({total}/10)",
            value=val,
            inline=False
        )

    benched = data.get("benched", [])
    if benched:
        b_names = ", ".join(b["name"] for b in benched)
        embed.add_field(
            name=f"💤 Benched / On Break ({len(benched)})",
            value=b_names,
            inline=False
        )

    if assigned_by and assigned_at:
        default_footer = "Status: Completed"
    else:
        default_footer = (
            "Status: Pending in-game assignment | Type /help for commands"
        )
    embed.set_footer(text=footer_note or default_footer)
    return embed

async def cleanup_rotation_channel(channel, keep_id: int = None):
    if not channel or channel.id != ANNOUNCEMENT_CHANNEL_ID:
        return
    async for msg in channel.history(limit=30):
        if msg.author.id == bot.user.id and msg.id != keep_id:
            is_lineup = bool(msg.embeds)
            is_reminder = "Reminder: Guild War locks" in (msg.content or "")
            if is_lineup or is_reminder:
                try:
                    await msg.delete()
                except discord.HTTPException:
                    pass

class AssignmentView(discord.ui.View):
    def __init__(self, assigned_by: str = None):
        super().__init__(timeout=None)
        if assigned_by:
            btn = self.children[0]
            btn.disabled = True
            btn.label = f"Assigned by {assigned_by}"
            btn.style = discord.ButtonStyle.secondary

    @discord.ui.button(
        label="Mark as Assigned in Game",
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id="gw_bot:mark_assigned"
    )
    async def mark_assigned(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        if not user_is_captain(interaction):
            await interaction.response.send_message(
                f"❌ Only **{CAPTAIN_ROLE_NAME}** can mark this.",
                ephemeral=True
            )
            return

        button.disabled = True
        button.label = f"Assigned by {interaction.user.display_name}"
        button.style = discord.ButtonStyle.secondary

        embed = interaction.message.embeds[0]
        unix_now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        embed.description += (
            f"\n\n✅ **Assigned in-game by {interaction.user.display_name}** "
            f"(<t:{unix_now}:f>)"
        )
        embed.set_footer(text="Status: Completed")

        data = load_roster()
        data["pending_msg_id"] = None
        data["assigned_by"] = interaction.user.display_name
        data["assigned_at"] = unix_now
        save_roster(data)

        await interaction.response.edit_message(embed=embed, view=self)

class GWBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        self.add_view(AssignmentView())
        self.tree.clear_commands(guild=None)
        await self.tree.sync()
        synced = await self.tree.sync(guild=MY_GUILD)
        print(f"Synced {len(synced)} server commands: {[c.name for c in synced]}")
        self.weekly_rotation_task.start()
        self.captain_reminder_task.start()

    @tasks.loop(time=POST_TIME_UTC)
    async def weekly_rotation_task(self):
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        if now_utc.weekday() != TARGET_WEEKDAY:
            return

        data = load_roster()
        for key in FORTRESS_KEYS:
            total = len(data[key]["members"])
            if total:
                data[key]["index"] = (data[key]["index"] + 1) % total

        data["assigned_by"] = None
        data["assigned_at"] = None

        channel = self.get_channel(ANNOUNCEMENT_CHANNEL_ID)
        if channel:
            embed = build_lineup_embed(
                data,
                title="⚔️ New Weekly Guild War Rotation (Prep Open!)"
            )
            msg = await channel.send(embed=embed, view=AssignmentView())
            data["pending_msg_id"] = msg.id
            await cleanup_rotation_channel(channel, keep_id=msg.id)

        save_roster(data)

    @tasks.loop(time=REMINDER_TIME_UTC)
    async def captain_reminder_task(self):
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        if now_utc.weekday() != TARGET_WEEKDAY:
            return

        data = load_roster()
        if not data.get("pending_msg_id"):
            return

        channel = self.get_channel(ANNOUNCEMENT_CHANNEL_ID)
        if channel and isinstance(channel, discord.TextChannel):
            role = discord.utils.find(
                lambda r: r.name.lower() == CAPTAIN_ROLE_NAME.lower(),
                channel.guild.roles
            )
            mention = role.mention if role else f"**@{CAPTAIN_ROLE_NAME}**"
            await channel.send(
                f"⏰ {mention} Reminder: Guild War locks in **4 hours** "
                "(03:00 UTC) and this week's defenses haven't been marked "
                "assigned yet!"
            )

    @weekly_rotation_task.before_loop
    async def before_weekly_task(self):
        await self.wait_until_ready()

    @captain_reminder_task.before_loop
    async def before_reminder_task(self):
        await self.wait_until_ready()

bot = GWBot()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id}) — Ready!")

# ----------------- SLASH COMMANDS -----------------

@bot.tree.command(
    name="help",
    description="Show how the GW rotation bot works and list commands",
    guild=MY_GUILD
)
async def help_command(interaction: discord.Interaction):
    desc = (
        "Automatically rotates guild members every **Sunday at 03:05 UTC** "
        "(right when E7 GW prep unlocks) so everyone gets a fair turn at "
        "extra Mystics.\n\n"
        "**Cycle:** `Small Towers → Defense Towers (2 wks) → Stronghold (1 wk)`"
    )
    embed = discord.Embed(
        title="📖 GW Rotation Bot — Command Guide",
        description=desc,
        color=discord.Color.teal()
    )
    public_cmds = (
        "• `/lineup` — View this week's fortress lineup.\n"
        "• `/next` — Preview next week's lineup (read-only).\n"
        "• `/schedule` — Privately check your Stronghold & Tower dates.\n"
        "• `/link` — Link your Discord account to your E7 IGN.\n"
        "• `/about` — Bot & developer info.\n"
        "• `/help` — Show this guide."
    )
    captain_cmds = (
        "• `/rotate` — Manually advance the rotation by 1 week.\n"
        "• `/swap` — Trade two members' exact spots.\n"
        "• `/bench` / `/unbench` — Pause/resume a member on break.\n"
        "• `/add` / `/remove` / `/move` — Manage roster members.\n"
        "• `/rebalance` — Evenly balance member counts.\n"
        "• `/undo` — Revert the last roster change."
    )
    embed.add_field(
        name="👀 Public Commands (Everyone)",
        value=public_cmds,
        inline=False
    )
    if user_is_captain(interaction):
        embed.add_field(
            name="🛡️ Captain Commands (Captains & Admins)",
            value=captain_cmds,
            inline=False
        )
    embed.set_footer(
        text="Built by Hanro • Computer Engineering | Run /link once so /schedule knows your IGN!"
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(
    name="about",
    description="About this bot and its developer",
    guild=MY_GUILD
)
async def about_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="⚙️ About GW Rotation Bot",
        description=(
            "Custom-built automation bot for managing Epic Seven Guild War "
            "fortress rotations across Domino, Crown, and Log."
        ),
        color=discord.Color.blurple()
    )
    embed.add_field(
        name="👨‍💻 Developer",
        value="**Hanro** — Computer Engineering Student",
        inline=False
    )
    embed.add_field(
        name="🛠️ Tech Stack",
        value="Python (`discord.py`), JSON persistence, UTC cron scheduling",
        inline=False
    )
    embed.set_footer(text="Version 2.1.2 • Made for the guild")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(
    name="link",
    description="Link your Discord account to your Epic Seven in-game name",
    guild=MY_GUILD
)
@app_commands.describe(member="Select your Epic Seven IGN from the roster")
@app_commands.autocomplete(member=member_autocomplete)
async def link_ign(interaction: discord.Interaction, member: str):
    data = load_roster()
    exact_name = None
    for key in FORTRESS_KEYS:
        for m in data[key]["members"]:
            if m.lower() == member.lower():
                exact_name = m
                break
        if exact_name:
            break

    if not exact_name:
        await interaction.response.send_message(
            f"❌ Could not find **{member}** in the active roster.",
            ephemeral=True
        )
        return

    data["links"][str(interaction.user.id)] = exact_name
    save_roster(data)
    await interaction.response.send_message(
        f"🔗 Linked your Discord account to **{exact_name}**! "
        "You can now run `/schedule` without typing your name.",
        ephemeral=True
    )

@bot.tree.command(
    name="schedule",
    description="Check when a member gets Defense Towers and Stronghold",
    guild=MY_GUILD
)
@app_commands.describe(member="Select a guild member (leave blank for yourself)")
@app_commands.autocomplete(member=member_autocomplete)
async def schedule(interaction: discord.Interaction, member: str = None):
    data = load_roster()
    linked_name = data.get("links", {}).get(str(interaction.user.id))
    query_name = member or linked_name or interaction.user.display_name

    found = None
    for key in FORTRESS_KEYS:
        ordered = get_ordered_fortress(data, key)
        for pos, m in enumerate(ordered):
            if m.lower() == query_name.lower():
                found = (key, pos, len(ordered), m)
                break
        if found:
            break

    if not found:
        await interaction.response.send_message(
            f"❌ Could not find **{query_name}** in the roster. "
            "Use `/link` to connect your E7 name or pick from the dropdown!",
            ephemeral=True
        )
        return

    key, pos, total, exact_name = found
    next_sun = get_next_sunday_utc()

    if pos == 0:
        current_spot = "🏰 **Stronghold (T3)**"
    elif pos in (1, 2):
        current_spot = "🛡️ **Defense Tower (T2)**"
    else:
        current_spot = f"🏠 **Small Tower (T1)** (#{pos + 1} in queue)"

    # Queue moves 3 -> 2 -> 1 -> 0 (Defense Towers first, then Stronghold)
    t1_weeks = 0 if pos == 2 else (pos - 2) % total
    t2_weeks = 0 if pos == 1 else (pos - 1) % total
    sh_weeks = pos

    embed = discord.Embed(
        title=f"📅 Rotation Schedule — {exact_name}",
        description=f"**Assigned Fortress:** {FORTRESS_LABELS[key]} ({total} members)",
        color=discord.Color.green()
    )
    embed.add_field(
        name="📍 Current Assignment",
        value=current_spot,
        inline=False
    )
    embed.add_field(
        name="🛡️ Defense Towers (Tier 2 — 2 Weeks)",
        value=(
            f"• **Week 1:** {format_weeks_away(t1_weeks, next_sun)}\n"
            f"• **Week 2:** {format_weeks_away(t2_weeks, next_sun)}"
        ),
        inline=False
    )
    embed.add_field(
        name="🏰 Stronghold (Tier 3 — 1 Week)",
        value=format_weeks_away(sh_weeks, next_sun),
        inline=False
    )
    embed.set_footer(
        text="Dates shown in your local timezone (based on Sunday 03:05 UTC resets)."
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(
    name="lineup",
    description="View the current week's Guild War fortress lineup",
    guild=MY_GUILD
)
async def lineup(interaction: discord.Interaction):
    data = load_roster()
    embed = build_lineup_embed(data)
    view = AssignmentView(assigned_by=data.get("assigned_by"))
    await interaction.response.send_message(embed=embed, view=view)
    sent_msg = await interaction.original_response()
    await cleanup_rotation_channel(interaction.channel, keep_id=sent_msg.id)

@bot.tree.command(
    name="next",
    description="Preview next week's lineup without changing active rotation",
    guild=MY_GUILD
)
async def next_week(interaction: discord.Interaction):
    data = load_roster()
    embed = build_lineup_embed(
        data,
        title="🔮 Next Week's Guild War Preview (Read-Only)",
        offset=1,
        footer_note="Preview only — active roster has not been rotated yet."
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(
    name="rotate",
    description="Manually advance the rotation to next week's lineup",
    guild=MY_GUILD
)
@is_captain()
async def rotate(interaction: discord.Interaction):
    data = load_roster()
    for key in FORTRESS_KEYS:
        total = len(data[key]["members"])
        if total:
            data[key]["index"] = (data[key]["index"] + 1) % total

    data["assigned_by"] = None
    data["assigned_at"] = None

    note = (
        f"Manually rotated by {interaction.user.display_name} "
        "| Pending in-game assignment"
    )
    embed = build_lineup_embed(
        data,
        title="⚔️ Rotated Guild War Lineup",
        footer_note=note
    )
    await interaction.response.send_message(embed=embed, view=AssignmentView())
    sent_msg = await interaction.original_response()
    data["pending_msg_id"] = sent_msg.id
    save_roster(data)
    await cleanup_rotation_channel(interaction.channel, keep_id=sent_msg.id)

@bot.tree.command(
    name="bench",
    description="Temporarily sideline a member on break without losing their spot",
    guild=MY_GUILD
)
@app_commands.describe(name="Select the member going on break")
@app_commands.autocomplete(name=member_autocomplete)
@is_captain()
async def bench_member(interaction: discord.Interaction, name: str):
    data = load_roster()
    for key in FORTRESS_KEYS:
        ordered = get_ordered_fortress(data, key)
        for i, m in enumerate(ordered):
            if m.lower() == name.lower():
                ordered.pop(i)
                data[key]["members"] = ordered
                data[key]["index"] = 0
                data["benched"].append({
                    "name": m,
                    "fortress": key,
                    "pos": i
                })
                save_roster(data)
                await interaction.response.send_message(
                    f"💤 Benched **{m}** from **{FORTRESS_LABELS[key]}** "
                    f"(saved spot #{i + 1}). Use `/unbench` when they return!"
                )
                return

    await interaction.response.send_message(
        f"❌ Could not find **{name}** in any active fortress.",
        ephemeral=True
    )

@bot.tree.command(
    name="unbench",
    description="Return a benched member back into their saved fortress spot",
    guild=MY_GUILD
)
@app_commands.describe(name="Select the benched member returning")
@app_commands.autocomplete(name=benched_autocomplete)
@is_captain()
async def unbench_member(interaction: discord.Interaction, name: str):
    data = load_roster()
    benched = data.get("benched", [])

    for idx, entry in enumerate(benched):
        if entry["name"].lower() == name.lower():
            target = entry["fortress"]
            if len(data[target]["members"]) >= 10:
                await interaction.response.send_message(
                    f"❌ **{FORTRESS_LABELS[target]}** is currently full (10/10)!",
                    ephemeral=True
                )
                return

            ordered = get_ordered_fortress(data, target)
            insert_pos = min(entry.get("pos", len(ordered)), len(ordered))
            ordered.insert(insert_pos, entry["name"])
            data[target]["members"] = ordered
            data[target]["index"] = 0
            benched.pop(idx)
            save_roster(data)

            await interaction.response.send_message(
                f"⚔️ Returned **{entry['name']}** to **{FORTRESS_LABELS[target]}** "
                f"at spot #{insert_pos + 1}!"
            )
            return

    await interaction.response.send_message(
        f"❌ Could not find **{name}** on the bench.",
        ephemeral=True
    )

@bot.tree.command(
    name="swap",
    description="Swap two members' exact positions in the rotation",
    guild=MY_GUILD
)
@app_commands.describe(
    member1="First member to swap",
    member2="Second member to swap"
)
@app_commands.autocomplete(
    member1=member_autocomplete,
    member2=member_autocomplete
)
@is_captain()
async def swap_members(
    interaction: discord.Interaction,
    member1: str,
    member2: str
):
    if member1.lower() == member2.lower():
        await interaction.response.send_message(
            "⚠️ Pick two different members to swap!",
            ephemeral=True
        )
        return

    data = load_roster()
    loc1 = loc2 = None

    for key in FORTRESS_KEYS:
        for i, m in enumerate(data[key]["members"]):
            if m.lower() == member1.lower():
                loc1 = (key, i, m)
            if m.lower() == member2.lower():
                loc2 = (key, i, m)

    if not loc1 or not loc2:
        await interaction.response.send_message(
            "❌ Could not find one or both members in the roster.",
            ephemeral=True
        )
        return

    k1, i1, name1 = loc1
    k2, i2, name2 = loc2
    data[k1]["members"][i1] = name2
    data[k2]["members"][i2] = name1
    save_roster(data)

    await interaction.response.send_message(
        f"🔀 Swapped **{name1}** ({FORTRESS_LABELS[k1]}) and "
        f"**{name2}** ({FORTRESS_LABELS[k2]})! "
        f"(By {interaction.user.display_name})"
    )

@bot.tree.command(
    name="add",
    description="Add a new guild member to a fortress",
    guild=MY_GUILD
)
@app_commands.describe(
    name="In-game name of the member",
    fortress="Optional: choose domino, crown, or log"
)
@app_commands.choices(fortress=[
    app_commands.Choice(name="Domino (Left)", value="domino"),
    app_commands.Choice(name="Crown (Middle)", value="crown"),
    app_commands.Choice(name="Log (Right)", value="log")
])
@is_captain()
async def add_member(
    interaction: discord.Interaction,
    name: str,
    fortress: app_commands.Choice[str] = None
):
    data = load_roster()

    for key in FORTRESS_KEYS:
        if any(m.lower() == name.lower() for m in data[key]["members"]):
            await interaction.response.send_message(
                f"⚠️ **{name}** is already in **{FORTRESS_LABELS[key]}**!",
                ephemeral=True
            )
            return

    if fortress:
        target = fortress.value
    else:
        available = sorted(
            [k for k in FORTRESS_KEYS if len(data[k]["members"]) < 10],
            key=lambda k: len(data[k]["members"])
        )
        if not available:
            await interaction.response.send_message(
                "❌ All 3 fortresses are already full (30/30 members)!",
                ephemeral=True
            )
            return
        target = available[0]

    if len(data[target]["members"]) >= 10:
        await interaction.response.send_message(
            f"❌ **{FORTRESS_LABELS[target]}** is already full (10/10)!",
            ephemeral=True
        )
        return

    ordered = get_ordered_fortress(data, target)
    ordered.append(name)
    data[target]["members"] = ordered
    data[target]["index"] = 0

    save_roster(data)
    await interaction.response.send_message(
        f"✅ Added **{name}** to **{FORTRESS_LABELS[target]}** "
        f"at the back of the queue. (By {interaction.user.display_name})"
    )

@bot.tree.command(
    name="remove",
    description="Remove a member who left the guild",
    guild=MY_GUILD
)
@app_commands.describe(name="Select the member to remove")
@app_commands.autocomplete(name=member_autocomplete)
@is_captain()
async def remove_member(interaction: discord.Interaction, name: str):
    data = load_roster()

    for key in FORTRESS_KEYS:
        ordered = get_ordered_fortress(data, key)
        for i, m in enumerate(ordered):
            if m.lower() == name.lower():
                ordered.pop(i)
                data[key]["members"] = ordered
                data[key]["index"] = 0
                save_roster(data)
                await interaction.response.send_message(
                    f"🗑️ Removed **{m}** from **{FORTRESS_LABELS[key]}**. "
                    f"(By {interaction.user.display_name})"
                )
                return

    await interaction.response.send_message(
        f"❌ Could not find **{name}** in any fortress.",
        ephemeral=True
    )

@bot.tree.command(
    name="move",
    description="Move a member from their current fortress to another",
    guild=MY_GUILD
)
@app_commands.describe(
    name="Select the member to move",
    destination="Target fortress"
)
@app_commands.autocomplete(name=member_autocomplete)
@app_commands.choices(destination=[
    app_commands.Choice(name="Domino (Left)", value="domino"),
    app_commands.Choice(name="Crown (Middle)", value="crown"),
    app_commands.Choice(name="Log (Right)", value="log")
])
@is_captain()
async def move_member(
    interaction: discord.Interaction,
    name: str,
    destination: app_commands.Choice[str]
):
    data = load_roster()
    target = destination.value

    if len(data[target]["members"]) >= 10:
        await interaction.response.send_message(
            f"❌ **{FORTRESS_LABELS[target]}** is already full (10/10)!",
            ephemeral=True
        )
        return

    for key in FORTRESS_KEYS:
        ordered = get_ordered_fortress(data, key)
        for i, m in enumerate(ordered):
            if m.lower() == name.lower():
                if key == target:
                    await interaction.response.send_message(
                        f"⚠️ **{m}** is already in **{FORTRESS_LABELS[target]}**.",
                        ephemeral=True
                    )
                    return

                ordered.pop(i)
                data[key]["members"] = ordered
                data[key]["index"] = 0

                dest_ordered = get_ordered_fortress(data, target)
                dest_ordered.append(m)
                data[target]["members"] = dest_ordered
                data[target]["index"] = 0

                save_roster(data)
                await interaction.response.send_message(
                    f"🔄 Moved **{m}** from **{FORTRESS_LABELS[key]}** "
                    f"to **{FORTRESS_LABELS[target]}**. "
                    f"(By {interaction.user.display_name})"
                )
                return

    await interaction.response.send_message(
        f"❌ Could not find **{name}** in any fortress.",
        ephemeral=True
    )

@bot.tree.command(
    name="rebalance",
    description="Evenly distribute members across all 3 fortresses",
    guild=MY_GUILD
)
@is_captain()
async def rebalance(interaction: discord.Interaction):
    data = load_roster()
    queues = {k: get_ordered_fortress(data, k) for k in FORTRESS_KEYS}

    while True:
        largest = max(FORTRESS_KEYS, key=lambda k: len(queues[k]))
        smallest = min(FORTRESS_KEYS, key=lambda k: len(queues[k]))
        if len(queues[largest]) - len(queues[smallest]) <= 1:
            break
        moved_member = queues[largest].pop()
        queues[smallest].append(moved_member)

    for k in FORTRESS_KEYS:
        data[k]["members"] = queues[k]
        data[k]["index"] = 0

    save_roster(data)
    counts = " / ".join(
        f"{k.capitalize()}: {len(queues[k])}" for k in FORTRESS_KEYS
    )
    await interaction.response.send_message(
        f"⚖️ Rebalanced fortresses (**{counts}**)! "
        f"(By {interaction.user.display_name})"
    )

@bot.tree.command(
    name="undo",
    description="Revert the last change made to the roster",
    guild=MY_GUILD
)
@is_captain()
async def undo(interaction: discord.Interaction):
    if not os.path.exists(BACKUP_FILE):
        await interaction.response.send_message(
            "❌ No backup file found to restore from.",
            ephemeral=True
        )
        return

    shutil.copy2(BACKUP_FILE, ROSTER_FILE)
    await interaction.response.send_message(
        f"⏪ Reverted the roster back to its previous state! "
        f"(By {interaction.user.display_name})"
    )

bot.run(TOKEN)