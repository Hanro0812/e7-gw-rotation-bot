# Privacy Policy — GW Rotation Bot

**Last Updated:** November 29, 2026

This Privacy Policy explains what data **GW Rotation Bot** ("the Bot") collects, how it is used, and how server administrators or users can request its removal.

## 1. Data We Collect
To provide Guild War rotation tracking, the Bot stores only the minimum configuration and roster data required to function, isolated per Discord server (`data/{guild_id}.json`):
- **Server & Channel Configuration:** Discord Server (Guild) ID, designated announcement Channel ID, and Captain Role ID/name set via `/setup`.
- **Guild Roster Data:** User-submitted Epic Seven in-game names (IGNs), fortress assignments, rotation index positions, and vacation bench statuses entered by guild captains/admins.
- **Account Links:** Discord User IDs paired with their chosen Epic Seven IGN when a user voluntarily runs `/link`.
- **Message Metadata:** The Discord Message ID of the active weekly lineup post (used to track assignment status and clean up outdated bot messages) and the display name/timestamp of the captain who marked defenses assigned.

## 2. Data We Do NOT Collect
- The Bot does **not** read, log, or store regular user chat messages, private direct messages, voice activity, passwords, or email addresses.
- We do **not** sell, rent, trade, or share any stored data with third parties.

## 3. How Data Is Used & Stored
- Stored data is used strictly to generate weekly Guild War lineups, display personal `/schedule` dates, and send captain reminders in your configured channel.
- All data is stored securely in server-isolated JSON files on the Bot's hosting container.

## 4. Data Retention & Deletion
- **Roster Entries:** Captains and administrators can remove individual members at any time using `/remove`.
- **Account Links:** Users can overwrite their linked IGN anytime using `/link`, or ask a server admin to remove them from the roster.
- **Full Server Data Removal:** Server administrators may kick the Bot from their server to stop all data processing and may request complete deletion of their server's JSON file by opening a removal request on the [GitHub Repository](https://github.com/Hanro0812/e7-gw-rotation-bot) with their Server ID.

## 5. Contact
For privacy inquiries or data deletion requests, please contact the developer via the [GitHub Repository](https://github.com/Hanro0812/e7-gw-rotation-bot).
