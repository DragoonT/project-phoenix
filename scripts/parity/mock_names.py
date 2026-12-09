#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

DUMPS = Path("/mnt/windata/project-phoenix/dumps")
OUT = Path("/mnt/windata/project-phoenix/compare/parity-mock.json")
SHOP_MOCK = Path("/mnt/windata/project-phoenix/compare/shop-mock")
ADMINISTRATOR = 8


def nodes(name):
    p = DUMPS / name
    return json.loads(p.read_text())["nodes"] if p.exists() else []


def texts(ns, pred):
    return [n["text"].strip() for n in ns if n.get("text") and n["box"][2] > 2 and pred(n)]


def unique(xs):
    seen, out = set(), []
    for x in xs:
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def within(ns, cls):
    root = next((n for n in ns if cls in (n.get("cls") or "")), None)
    return within_node(ns, root) if root else []


def under(ns, cls):
    return texts(within(ns, cls), lambda n: True)


def feed(ns, users):
    cards, by = [], {n["i"]: n for n in ns}
    for n in ns:
        if n.get("tag") != "h3" or "lineClamp1_" not in (n.get("cls") or ""):
            continue
        card = by.get(n["p"])
        while card and "Il y a" not in " ".join(t for t in texts(within_node(ns, card), lambda m: True)):
            card = by.get(card["p"])
        if not card:
            continue
        inner = within_node(ns, card)
        name = next(iter(texts(inner, lambda m: "name_Wo4EpK" in (m.get("cls") or ""))), None)
        days = next((int(m.group(1)) for t in texts(inner, lambda m: True) if (m := re.match(r"^Il y a (\d+)j$", t))), None)
        labels = texts(inner, lambda m: "badgeLabel_" in (m.get("cls") or ""))
        if name in users and days is not None:
            cards.append({"user": users.index(name) + 2, "game": n["text"].strip(), "days": days, "first_time": "Nouveau joueur" in labels, "resurrected": "Résurrection" in labels})
    return cards


def within_node(ns, root):
    by = {n["i"]: n for n in ns}

    def inside(n):
        while n:
            if n is root:
                return True
            n = by.get(n["p"])
        return False

    return [n for n in ns if inside(n)]


def main():
    ap = argparse.ArgumentParser(description="Build the PHX_MOCK_PARITY file (visible names of the reference dumps) outside git")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    roles_dump = nodes("vanilla-menu-member-roles.json")
    roles = unique(t for t in under(roles_dump, "submenu_M3qk4j") if t != "*")
    peer = None
    for t in texts(nodes("vanilla-menu-dm.json"), lambda n: True):
        m = re.match(r"^@(.+)$", t)
        if m:
            peer = m.group(1)
            break
    members = unique(texts(roles_dump, lambda n: "name_Wo4EpK" in (n.get("cls") or "")))
    users = ([peer] if peer else []) + [m for m in members if m != peer]
    channel = None
    for f in sorted(DUMPS.glob("vanilla-*.json")):
        for t in texts(nodes(f.name), lambda n: "placeholder_" in (n.get("cls") or "")):
            m = re.match(r"^Envoyer un message dans #(.+)$", t)
            if m and "honeypot" not in m.group(1):
                channel = m.group(1)
                break
        if channel:
            break
    guild = next(iter(texts(nodes("vanilla-guild-text.json"), lambda n: n.get("tag") == "h2" or "name_f37cb1" in (n.get("cls") or ""))), None)
    other_menu = under(nodes("vanilla-menu-guild-other.json"), "menu_M3qk4j")
    admin_guilds = [101] if "Paramètres du serveur" in other_menu else []
    not_owned_guilds = [101] if "Quitter le serveur" in other_menu else []
    bio = " ".join(under(nodes("vanilla-profile-popout.json"), "bioText_qjJ3Wv")) or None
    data = {
        "guilds": [guild] if guild else [],
        "channels": {"general": channel} if channel else {},
        "users": [{"display": u} for u in users],
        "roles": roles,
        "permissions": ADMINISTRATOR,
        "admin_guilds": admin_guilds,
        "not_owned_guilds": not_owned_guilds,
        "developer_mode": True,
        "unread": [1006],
    }
    profile = {"bio": bio} if bio else {}
    row = within(nodes("vanilla-profile-modal-tab1.json"), "usernameAndPronounsRow_C2XpHA")
    tag = next(iter(texts(row, lambda n: "tagText_" in (n.get("cls") or ""))), None)
    if row:
        profile["pronouns"] = " ".join(texts(row, lambda n: "pronouns_" in (n.get("cls") or "")))
    if tag:
        profile["tag"] = tag
    popout = nodes("vanilla-profile-popout.json")
    status = next(iter(texts(popout, lambda n: "statusText_" in (n.get("cls") or ""))), None)
    if status:
        profile["status"] = status
    username = next(iter(texts(popout, lambda n: "userTagUsername_" in (n.get("cls") or ""))), None)
    if username:
        profile["username"] = username
    profile["badges"] = sum("badge_IqWmhA" in (n.get("cls") or "") for n in popout)
    more = next((int(m.group(1)) for n in popout if (m := re.match(r"^Voir (\d+) de plus$", n.get("aria") or ""))), 0)
    profile["roles"] = sum("roleTag_" in (n.get("cls") or "") for n in popout) + more
    if profile:
        data["profile"] = profile
    cards = feed(nodes("vanilla-members.json"), users)
    if cards:
        data["feed"] = cards
    account = {}
    acct = nodes("vanilla-account-status-sub.json")
    acct_bio = " ".join(under(acct, "bioText_qjJ3Wv"))
    if acct_bio:
        account["bio"] = acct_bio
    card = within(acct, "card_M2WrKU")
    name = next(iter(texts(card, lambda n: "body-xs/medium_" in (n.get("cls") or ""))), None)
    title = next(iter(texts(card, lambda n: "heading-xs/semibold_" in (n.get("cls") or ""))), None)
    if name and title:
        account["widget"] = {"name": name, "title": title}
    if account:
        data["account"] = account
    call = next(iter(under(nodes("vanilla-quests-home.json"), "channel_9U6LUN")), None)
    if call:
        data["call"] = {"recipients": call.split(", ", 2)}
    shop = {p.stem: str(p) for p in sorted(SHOP_MOCK.glob("*.json"))}
    if shop:
        data["shop"] = shop
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"{a.out}: {len(users)} users, {len(roles)} roles, guild {guild!r}, channel {channel!r}")


if __name__ == "__main__":
    main()
