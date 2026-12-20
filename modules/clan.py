"""Clan actions (chat button -> Request Reinforcements). Every step checks the expected screen; any surprise -> to_home and report."""
from engine import nav
from vision import screens

CHAT_BTN, REQUEST_BTN, SEND_BTN = (105, 540), (654, 1025), (1170, 742)


def request_troops(dev, send=True):
    """Open the clan chat, open the Request Reinforcements dialog and press Send (the dialog's default message and the current
    Clan Castle recipe). send=False cancels instead. Returns {'ok', 'sent', 'why'?}; always ends back on `home` when it can."""
    def fail(why):
        nav.to_home(dev)
        return {"ok": False, "sent": False, "why": why}

    if screens.classify(dev.frame()) != "home":
        return {"ok": False, "sent": False, "why": "not home"}
    CHATLIKE = {"chat", "war_card"}  # during a clan war the war card pops over the chat every time; the chat controls below it still work
    if nav.go(dev, CHAT_BTN, CHATLIKE, src={"home"}) is None:
        return fail("chat did not open")
    s = nav.go(dev, REQUEST_BTN, {"request_dialog", "request_cooldown"}, timeout=4, src=CHATLIKE)
    if s == "request_cooldown":  # "Request Now!" wants gems to skip the wait: never; close with its X (to_home does)
        return fail("request cooldown (the skip costs gems, not touched)")
    if s != "request_dialog":
        return fail("no request dialog")
    if not send:
        return {"ok": nav.to_home(dev), "sent": False}
    if nav.go(dev, SEND_BTN, CHATLIKE, src={"request_dialog"}) is None:
        return fail("dialog did not close after Send")
    return {"ok": nav.to_home(dev), "sent": True}
