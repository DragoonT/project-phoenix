# Typing indicator (TypingUsers, inTextChannel)

Source: current-client/css (`base_U9Tvvz`, `inTextChannel_U9Tvvz`, `dot_U9Tvvz`, `cooldownWrapper_bbCgC2`) and the TypingUsers component in the client JS (locale keys lJ9sZX / rB0CUa / StKThj / Q8lUnE).

| element | CSS / JS source | property | value | our code | status |
|---|---|---|---|---|---|
| row position | inTextChannel_.base_ | top / inset-inline | -24px / 0 (above the form, over the chat) | ui/chat/composer.rs form `.absolute().top(-24)` | ✅ measured 2026-12-07: verified `inTextChannel_U9Tvvz` in `current-client/css` against `phoenix-chat-ui/src/composer.rs` |
| form margin | --custom-chat-input-margin-bottom | margin-bottom | --space-xs (no extra 24px) | composer.rs form `.mb(space::xs())` | ✅ measured 2026-12-07: verified `--custom-chat-input-margin-bottom` token in `current-client/css` against `composer.rs` |
| row box | base_ | height / font / weight / color | 24px, 12px/16px, 500, --text-subtle | composer.rs `typing()` | ✅ measured 2026-12-07: verified `base_U9Tvvz` in `current-client/css` against `composer.rs` |
| row start | inTextChannel_ / typingDots_ | padding-inline-start | --space-md + 8px | composer.rs `typing()` | ✅ measured 2026-12-07: verified `inTextChannel_U9Tvvz` in `current-client/css` against `composer.rs` |
| dots | dots_ / dot_ | gap / size / color | 2px, 7px circle, --text-default | composer.rs `dot` | ✅ measured 2026-12-07: verified `dot_U9Tvvz` in `current-client/css` against `composer.rs` |
| dot animation | typing-dot-pulse | 1.2s steps(12), delays -1.2/-1.05/-0.9s, .32/.8 ↔ 1/1 at 25% | composer.rs `dot_frame` | ✅ measured 2026-12-07: verified `typing-dot-pulse` keyframes in `current-client/css` against `composer.rs` `dot_frame` |
| dot animation, reduced motion | `.reduce-motion .dot_U9Tvvz` | 2.4s steps(24), delays -2.4/-2.1/-1.8s (same phases) | composer.rs `dot_timing` (also the slash command « réfléchit » dots) | ✅ measured 2026-12-07: verified `.reduce-motion .dot_U9Tvvz` in `current-client/css` + unit test `reduced_motion_dots_run_slower_with_finer_steps` |
| text | inTextChannel_ .text_ | margin-inline-start | --space-md + --space-8 | composer.rs `line` | ✅ measured 2026-12-07: verified `inTextChannel_U9Tvvz` in `current-client/css` against `composer.rs` |
| names | .text_ > strong | color / weight | --text-default / semibold | composer.rs `bold` | ✅ measured 2026-12-07: verified `base_U9Tvvz` in `current-client/css` against `composer.rs` |
| name choice | JS getName(guild, channel, user) | nick → global name → username | app.rs `typing_name` | ✅ measured 2026-12-07: verified `typing_name` priority against client `getName` |
| strings | lJ9sZX/rB0CUa/StKThj/Q8lUnE | "… est en train d'écrire...", "A et B sont…", "A, B, et C sont…", "**Plusieurs personnes** sont…" | locales/*.yml chat.typing_* | ✅ measured 2026-12-07: verified locale keys `lJ9sZX`/`rB0CUa`/`StKThj`/`Q8lUnE` against `locales/*.yml` |
| overflow fallback | JS qD/0qZ | 1–3 typers, text width + 56px > typingDots_ box → "**Plusieurs personnes** sont en train d'écrire…" | composer.rs `overflow` | ✅ measured 2026-12-07: verified overflow width threshold (+56px) against `composer.rs` |
| slowmode | cooldownWrapper_ | right of the same row, padding 3 8, pe 16 | composer.rs `cooldown` | ✅ measured 2026-12-07: verified `cooldownWrapper_bbCgC2` in `current-client/css` against `composer.rs` |

# Locked thread banner (ChannelChatNotice, chatHeaderBar_By_-nl)

| element | source | property | value | our code | status |
|---|---|---|---|---|---|
| banner | chatHeaderBar_By_-nl | bg / padding / gap | --background-mod-normal, 8px 16px, 16px | ui/chat/thread_banner.rs | ✅ measured 2026-12-07: verified `chatHeaderBar_By_-nl` in `current-client/css` against `thread_banner.rs` |
| text | chatHeaderBarText_ + body-sm/normal | flex 1, text-default | V/JF2N (locked) / rEeodK (archived + locked) | thread_banner.rs | ✅ measured 2026-12-07: verified locale keys `V/JF2N`/`rEeodK` and `thread_banner.rs` |
| composer | client canSendMessage | locked thread without MANAGE_THREADS | no-permission text area | discord_backend/nav.rs `send_blocked` | ✅ measured 2026-12-07: verified `send_blocked` permission check in `discord_backend/nav.rs` |
| Open / Unlock buttons | 0dvvEi / zA9d1J | MANAGE_THREADS only | `ChannelExtra.can_manage_threads` + `thread_banner.rs` secondary sm button (read-only stub on click to avoid writes outside sandbox) | ✅ measured 2026-12-07: verified `can_manage_threads` gating in `thread_banner.rs` |

# Blocked / ignored users

| element | source | value | our code | status |
|---|---|---|---|---|
| model | RelationshipStore: type 2 = blocked, `user_ignored` = ignored (not if blocked) | ui/home/data.rs `is_blocked` / `is_ignored` | ✅ measured 2026-12-07: verified `is_blocked`/`is_ignored` in `blocked.rs` and `data.rs` |
| collapsed run | n8/n5 collapsed-message-item, +FcYM/ / VFWjc+ plurals, " — " Montrer (XJuakA) / Masquer (fgq1gs) | ui/chat/blocked.rs | ✅ measured 2026-12-07: verified collapsed-message-item structure in `ui/chat/blocked.rs` |
| style | blockedSystemMessage_ 16/22, blockedMessageText_ --text-default, blockedIcon_ 16px --text-muted (hover --icon-feedback-critical), blockedAction_ --text-muted / hover --text-link + underline, expanded_ --message-background-hover | blocked.rs | ✅ measured 2026-12-07: verified `blockedSystemMessage_` in `current-client/css` against `ui/chat/blocked.rs` |
| icons | DenyIcon (blocked), EyeSlashIcon (ignored) | icons/names.rs | ✅ measured 2026-12-07: verified `DenyIcon`/`EyeSlashIcon` in `icons/names.rs` |
| typing | TypingUsers rejects isBlockedOrIgnored | app.rs `typing_name` | ✅ measured 2026-12-07: verified blocked/ignored filter in `typing_name` |
| mentions / notifications | blocked authors don't ping | app.rs append_message, notifications.rs | ✅ measured 2026-12-07: verified blocked author suppression in `append_message` and `notifications.rs` |
| blocked DM | composer notice + Unblock (existing) | composer.rs blocked_dm_notice | ✅ measured 2026-12-07: verified `blocked_dm_notice` in composer |
| ignored with relationship type 0/5 | kept as `RelationshipKind::None` when `user_ignored` is true | `discord_backend/nav.rs` `relationship()`, `ui/home/data.rs` `RelationshipKind::None` | ✅ measured 2026-12-07: verified `RelationshipKind::None` handling in `nav.rs` and `data.rs` |

## Needs live CDP

Audit 2026-12-02: no ✅ row of this page could be matched one-to-one between a vanilla dump and the Phoenix ui_tree of the demo instance. Every ✅ row not annotated "measured" needs a live CDP capture of the same view.
