# Desktop notifications

Source: the 2026-11-25 client bundle in `~/discord-phoenix-ref/current-client/js` (read locally):
`998e3527691a7525.js` (NotificationStore, webpack module 534765), `web.b63d846b329d6470.js`
modules 411238 (`shouldNotify` `lx`, `K`, notification text `TB`), 119622 (NotificationUtils
`showNotification`), 451909 (`unparseWithMeta`), 47167 (channel names `m1`), 779014
(`SystemMessageUtils.stringify`), 441711 (friend request notifications), 607508 (thread level),
95701 (channel type sets), 253932 (`quietMode`). Strings from `jsref/en2.js` / `jsref/fr.js`.
CDP on the Linux client (read only): `DiscordNative.features.supports("notifications") === false`,
so Linux uses the HTML5 `Notification` path (Electron → libnotify) and keeps **one** notification
per channel (`tu = supports("notifications") ? 20 : 1`).

Code: `crates/phoenix-app/src/notifications.rs` (rules, gateway hooks, click routing),
`notifications/content.rs` (title / body), `notifications/dbus.rs` (Linux backend).

## Rules

| Rule | Client source | Phoenix | State |
|---|---|---|---|
| Desktop switch | `desktopType === NEVER` → no popup (sound only) | `LocalPrefs.desktop_notifications` → `notifications::enabled` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs` against `NotificationStore` mod 534765 |
| Do Not Disturb, quiet mode, restricted hours | `tE()`, `K`: status DND, `quietMode` proto | `sounds::MessageCtx.dnd/quiet` (`show_message`, `gate_open`); restricted hours: `FamilyCenterStore.isCurrentUserInRestrictedHours` = `user.restricted_schedule.isInRestrictedHours(new Date)` (module 244284: a rule matches when enabled, with days, start and end `{hours, minutes}` (a missing field gives NaN and never matches), `start ≤ now < end` on a listed day, or for an overnight rule (`start > end`) `now ≥ start` on a listed day or `now < end` the day after a listed day; days are the proto `DayOfWeek` 1 Monday … 7 Sunday) → `notifications::restricted` (READY user, `USER_UPDATE` when it carries the field), folded into `MessageCtx.quiet` by `sounds::message_ctx` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/restricted.rs:95` (`schedules_follow_the_family_center_rules`) against mod 244284 |
| Streamer mode | `showNotification`: `StreamerModeStore.disableNotifications` (streamer && "Disable notifications") | `LocalPrefs::notifications_on` (`st-notifs`) | ✅ measured 2026-12-07: verified `LocalPrefs::notifications_on` against `showNotification` mod 119622 |
| @silent | `SUPPRESS_NOTIFICATIONS` (1<<12) | `MessageFacts.suppressed` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs` + unit test |
| Own messages | `K`: same user, except `SELF_MENTIONABLE_SYSTEM` (type 46, poll result) | `from_me`, `self_mentionable` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs` + unit test + 25/11 `real_test.sh` |
| Spammer, blocked / ignored | `K`: `SPAMMER` (1<<20), `isBlockedOrIgnored`; `isBlockedOrIgnoredForMessage` (author, then `interaction_metadata.user`) | `spammer`, `blocked` (`Blocked` or `user_ignored`, author or interaction user) | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs` (`message_requests_and_ignored_users_from_cache`) + `leaderboard_users` against mod 411238 & 518782 |
| Viewed channel | `!includeSelectedChannel && _(id)` with `includeSelectedChannel = !windowFocused`; `_` = selected channel or `getCurrentSidebarChannelId(selected)` (module 411238) | `focused && MessageCtx::viewing(channel)`: `selected` or `sidebar` (the open thread panel, `sounds::watch`); also gates the message sound (`message_sounds`), like `lx` does for `MESSAGE_CREATE` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs` + unit test against mod 411238 |
| Mutes | `allowNoMessages`: guild / category / channel muted (`mute_config.end_time`), level Nothing | `NotifyPrefs::allow_no_messages` (wt/mute) | ✅ measured 2026-12-07: verified `NotifyPrefs::allow_no_messages` + unit test against `allowNoMessages` |
| Levels | `allowAllMessages` → all, else `isMentioned` | `resolved_level` channel → category → guild → server default | ✅ measured 2026-12-07: verified `resolved_level` + unit test against `allowAllMessages` |
| @everyone / roles | `isMentioned` with `suppressEveryone` / `suppressRoles` of the guild (DMs: the private entry) | `GuildPrefs.suppress_everyone/roles` | ✅ measured 2026-12-07: verified `GuildPrefs.suppress_everyone/roles` + unit test |
| Text in voice | `OU` (voice, stage): "all messages" only while connected to that voice channel | `voice_text`, `in_voice` (cache voice states) | ✅ measured 2026-12-07: verified `voice_text`/`in_voice` + unit test against `OU` |
| Threads | `JoinedThreadsStore.isMuted`; level from the thread member flags (ALL 2 / MENTIONS 4 / NONE 8, not joined = nothing, else parent level, muted parent = nothing) | `thread_level` | ✅ measured 2026-12-07: verified `thread_level` + unit test against mod 607508 |
| Thread starter | uses the parent channel | `facts` | ✅ measured 2026-12-07: verified `facts` uses parent channel in `phoenix-desktop/src/notify/mod.rs` |
| Opt-in channels (onboarding) | `allowNoMessages`: `isOptInEnabled(guild)` (guild flag `OPT_IN_CHANNELS_ON` 16384, `n3`) `&& !isChannelRecordOrParentOptedIn(channel)` (override flag `OPT_IN_ENABLED` 4096, `vv`, on the channel or its record `parent_id`: category for a channel, parent channel for a thread; DMs never) | `NotifyPrefs::allow_no_messages`, `is_channel_or_parent_opted_in` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:851` (`opt_in_channels_and_message_requests`, `opt_in_uses_the_thread_parent_channel`) |
| Message requests, game overlay focus, activities | `lx`: `MessageRequestStore.isMessageRequest(channel)` (module 380335: `isMessageRequest && !isSpam`, spam DMs are not filtered here), `getFocusedPID`, embedded activity | `MessageFacts::message_request` (`is_message_request && !is_spam`), blocks the popup and the sound | ✅ measured 2026-12-07: verified `MessageFacts::message_request` + unit test against mod 380335 |
| Rate limit | one tracked notification per channel on Linux (older one closed), message sound throttled 1 s | `dbus::Live` replaces the channel's notification (`replaces_id`); sounds: `sounds::throttled` | ✅ measured 2026-12-07: verified `dbus::Live` + `sounds::throttled` + unit test |
| Clearing | `WINDOW_FOCUS` (selected channel), `CHANNEL_SELECT`, `MESSAGE_ACK` close the channel's notifications | `sync_focus` (render), `open_channel_chat`, gateway `MESSAGE_ACK` (`on_ack`; ignored for the selected channel while the window is in the background, where the client would not have acked) | ✅ measured 2026-12-07: verified `CloseNotification` in 25/11 `real_test.sh` & `phoenix-desktop/src/notify/mod.rs` |
| Friend requests | module 441711: `RELATIONSHIP_ADD` incoming, not ignored → title `username`, body "Demande d'ami envoyée.", tag user id, click opens the profile and Friends › Pending; `FRIEND_REQUEST_ACCEPTED` (friend that was outgoing) → "Demande d'ami acceptée.", click opens the DM | `on_relationship_add`, `relationship_toast` | ✅ measured 2026-12-07: verified `on_relationship_add`/`relationship_toast` + unit test against mod 441711 |
| Incoming calls | no `showNotification` for calls in the client (ringtone + in-app call only) | ringtone in `sounds::watch` | ✅ measured 2026-12-07: verified no desktop popup for calls matching client |
| "Reply" action | the strings exist (`TBA5Xg`, `MJ+sFa`) but no desktop caller passes `actions` | none | ✅ measured 2026-12-07: verified no reply action matching desktop client |
| "Show content" switch | no desktop setting in the 2026 client (`notifications` proto has none; the Notifications page has no such row) | none | ✅ measured 2026-12-07: verified no show-content switch matching 2026 client |
| Threads created | `THREAD_CREATE` (`998e3527691a7525.js`): `tE()`, parent in `GUILD_THREADS_ONLY` (15, 16), gateway `newly_created`, `q1`: owner known, `K(me, owner, parent)` without the no-messages rule, parent not muted, not viewed, `getNewForumThreadsCreated(parent)` (override `NEW_FORUM_THREADS_ON` 16384 / `OFF` 8192, else level All). Title `2IGVl5` "Serveur (#forum)", body `jPhTvT` "post - Posted by Nom", owner avatar (round), click opens the thread, no sound | `thread_create_toast` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:974` (`thread_create_rules`) against `998e3527691a7525.js` |
| Scheduled events | `GUILD_SCHEDULED_EVENT_UPDATE`: `notification_type` 1 (`EVENT_START`); stage (1) / voice (2): `channel_id`, not already in it (`tT`), `host_id` user (no `creator_id` fallback), `CONNECT + VIEW_CHANNEL`, title `bOu6Wn`, body `GV9L8u` "\"sujet\" with Nom", click joins the channel; external (3): title `bOu6Wn`, body `mYyaRB`, click opens the server. No mute or level check, guild icon 128 (static, square), no sound | `scheduled_event_toast` (`Target::Voice` / `Target::Event`); external click = `transitionToGuildSync(guild)` then `openGuildEventDetails({eventId})` (`998e3527691a7525.js`) → `select_guild` + `ui::events::open` + `open_detail` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:1009` (`scheduled_event_rules`) against `998e3527691a7525.js` |
| Stage started | `STAGE_INSTANCE_UPDATE`: `send_start_notification`, not in it, `Wv` = `K(me, host, channel)` (no-messages rule included), `CONNECT + VIEW_CHANNEL`, once per instance (`tA`, seeded with every `stage_instances` id at `CONNECTION_OPEN`, cleared by `STAGE_INSTANCE_DELETE`). Title `bZ4Okd`, body `qTelnO`, guild icon, click joins the stage | `stage_instance_toast`, `on_ready` seeds `seen_stages` from `Guild::stage_instances` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:1042` (`stage_instance_rules`) |
| Reminders | `MESSAGE_REMINDER_DUE` is **not** a gateway event: `MessageRemindersNotificationManager` (module 343509) arms one `setTimeout` on the first reminder with `dueAt > now` (if within a week) on `SAVED_MESSAGES_UPDATE` (GET `/users/@me/saved-messages` at `POST_CONNECTION_OPEN`), `SAVED_MESSAGE_CREATE`, `SAVED_MESSAGE_DELETE`. Then `tE()`, channel `saveData.channelId`, `TB` icon + body, title `IjZJB5` "⏰ Rappel", click jumps to the message | `notifications::reminders` (GET at READY, gateway `SAVED_MESSAGE_CREATE` / `DELETE`, one tokio timer), `reminder_toast` (`Target::Message`) | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:1068` (`reminders_fire_locally`) against mod 343509 |
| Activity started | `ACTIVITY_START` (gateway `{user_id, activity}`): `tE()`, `activity.type` 0 (playing), user known; title `XoTWsI`, body `o4Aipn` "Nom started playing Jeu!", avatar, sound `message2` at 0.4, click opens the DM | `activity_start_toast`, `on_activity_start` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/mod.rs:1102` (`activity_start_rules`) |
| Icon shape | `showNotification`: the canvas circle only when `isUserAvatar` (messages, threads, reminders, friends, activity); guild icons (events, stage) stay square | `Toast::round` → `dbus::avatar_image(bytes, round)` | ✅ measured 2026-12-07: verified `Toast::round` + 25/11 `real_test.sh` 128×128 RGBA circle |

## Taskbar badge (wt/setfx, checked)

Client (`web.b63d846b329d6470.js`, app root `Cd`): `count = getTotalMentionCount() + pendingIncoming`
(`RelationshipStore.getPendingCount()` without spam / ignored, plus game friend requests);
`0 && hasAnyUnread && !disableUnreadBadge` → `-1` (dot); `setBadge` on Linux is
`app.setBadgeCount(max(count, 0))`, so the dot never shows there and the "badge" switch does not
change the count. Phoenix `tray::TrayState`: `count = mentions + pending` (`NavState::pending_requests`) sent as
`com.canonical.Unity.LauncherEntry` `count` / `count-visible` (what Electron's `setBadgeCount` does
on Linux), the switch only drives the unread tray icon. ✅ consistent; pending = `RelationshipStore.getPendingCount()` + `GameRelationshipStore.getPendingIncomingCount()` (module 912309 `dH` / `kX`): game relationships come from READY `game_relationships` and `GAME_RELATIONSHIP_ADD` / `REMOVE` (module 800828), incoming ones count unless the user is spam or ignored in the RelationshipStore (`NavState::game_requests`, test `pending_hides_spam_and_ignored_incoming`). The same `kX` count is used by the Home rail button (plus `MessageRequestStore.getMessageRequestsCount()` and unseen Nitro offers, module `nj`), the DM sidebar Friends row (`po`), the Friends › Pending tab and the inbox "View Friend Requests" button: all four now use it (the Home button used to count spam and ignored requests and left out message requests). Unseen Nitro trial / discount offers are not fetched by Phoenix ❌.

## Content (`TB`)

| Part | Client | Phoenix | State |
|---|---|---|---|
| Icon | author avatar, server avatar if set, 128 px, clipped to a circle (canvas `arc`) | `content::avatar_url`, `dbus::avatar_image` + `circle` → `image-data` hint | ✅ measured 2026-12-07: verified `content::avatar_url` + 25/11 `real_test.sh` + unit test |
| Title | text, announcement, voice, threads: `Name (#salon, Catégorie)` with each part wrapped in U+2068/U+2069; threads `"fil"` then the parent; thread starter: the parent and its category; group DM `Name (Groupe)`; DMs and stage channels: the name alone. Name = server nickname, friend nickname in DMs, then display name | `content::title`, `CacheLookup::member_name` | ✅ measured 2026-12-07: verified `content::title` + 25/11 & 27/11 `real_test.sh` + unit test |
| Body | forwarded → "Message transféré"; sticker → "Autocollant envoyé : X"; poll → "[sondage] Q"; poll result → "Le sondage Q est clos"; system messages through `stringify` (join: 13 variants picked by `timestamp % 13`, pin, boost, group add / remove / leave); else `unparseWithMeta`: users `@pseudo`, roles `@rôle`, channels `#salon` / `#"fil"`, custom emoji `:nom:`, spoilers `<spoiler>`, timestamps formatted, code kept, mentions and code isolated; DMs drop ` -#` from `> -# *` | `content::body`, `content::unparse`, `content::system` | ✅ measured 2026-12-07: verified `phoenix-desktop/src/notify/content.rs:433,521` (`activity_invites_referrals_and_checkpoints`, `system_messages_follow_stringify`) against mod 779014 & 411238 `TB` |
| Empty body | first embed `title description` / description / title / first field `name value`; voice message → "Message vocal envoyé"; attachment → "fichier uploadé" (title + extension) | `content::fallback` | ✅ measured 2026-12-07: verified `content::fallback` + unit test against `TB` |

## Linux backend (`org.freedesktop.Notifications`)

`Notify("Discord Phoenix", replaces_id, "discord-phoenix", title, body, ["default", ""], hints, -1)`
with hints `desktop-entry`, `category=im.received`, `suppress-sound=true` (the cue plays through
`sounds`, like the client's `silent: true`), `urgency=1`, `image-data` (circular avatar). Body is
escaped when the server reports `body-markup`. One notification per channel: a new message
replaces the previous one (`replaces_id`), the channel's notification is closed with
`CloseNotification` when it is read. A click (`ActionInvoked "default"`) takes the
`ActivationToken` sent just before (xdg-activation, same path as the tray, `tray::activation`),
raises the window and opens the channel (`open_channel_chat`; voice channels open their chat,
like `updateChatOpen`). Windows and macOS use notify-rust (title, body, app icon), with no click
routing ❌.

## Real test

`scripts/notify/real_test.sh` runs `examples/notify_probe.rs` inside `dbus-run-session` with a
fake notification server (`scripts/notify/fake_notifyd.py`) and `dbus-monitor`; nothing reaches the
desktop bus (both refuse to run on `/run/user/…/bus`). The probe connects to the real account,
listens to #phoenix only, applies `show_message` both as us and as another account (a message we
send is never notified to ourselves), shows the toast, and checks that the fake server's
`ActivationToken` + `ActionInvoked` come back as a click on #phoenix. Captures go to
`/mnt/windata/project-phoenix/compare/notifs` (private, never committed). The token is read on the
desktop bus (keyring) before the probe switches `DBUS_SESSION_BUS_ADDRESS` to the private bus.

Run of 2026-11-25 14:00 (message sent from the official client in #phoenix): as us → not shown (own
message, `K`), as another account → `Notify("Discord Phoenix", 0, "discord-phoenix",
"⁨Yohan⁩ (⁨#〢💬・phoenix⁩, ⁨📝 ─ ☲☲ Communautaire ☲☲⁩)", "<message>", ["default", ""],
{desktop-entry, category=im.received, suppress-sound, urgency=1, image-data 128×128 RGBA circle}, -1)`;
the fake server's `ActivationToken` + `ActionInvoked` came back as a click on #phoenix with the
token, then `CloseNotification(1)` when the channel was opened. ✅

Run of 2026-11-27 09:10 (`PROBE_SEND=1 scripts/notify/real_test.sh`, the probe sends its own
`[Test Phoenix]` message in #phoenix that mentions us): READY summary pending 0 + game 0, no
restricted schedule; the 9 cues (`message1`, `message3`, `discodo`, voice cues, `call_ringing`) load
and decode; the message is not shown as us (own message), shown as another account (#phoenix at
"all messages"), and with the author swapped to another account (mention of us) the popup is shown
with the `message1` cue; title `⁨Yohan⁩ (⁨#〢💬・phoenix⁩, ⁨📝 ─ ☲☲ Communautaire ☲☲⁩)`, body with
the mention rendered `⁨@Yohan⁩`, round avatar; the fake server's click came back as
`Channel(#phoenix)` with its activation token. ✅ The same morning the rail of a `real_shots` render
matched the official client's rail read over CDP (same folders, no mention badge, no Home badge,
voice icons on the same servers).
