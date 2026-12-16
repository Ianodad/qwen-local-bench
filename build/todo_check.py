"""Hidden Playwright checks for the to-do app. Each check is independent (fresh page)."""
import json, os, sys
from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1])
results = []


def rec(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, "%s: %s" % (type(e).__name__, str(e).splitlines()[0][:160] if str(e) else "")
    results.append({"check": name, "pass": bool(ok), "detail": detail})


def items(page):
    return page.locator("#todo-list li")


def add(page, text):
    page.fill("#new-todo", text)
    page.click("#add-btn")


def texts(page):
    return [t.strip() for t in items(page).all_inner_texts()]


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    blocked = []

    def fresh():
        # a new browser context per check, so localStorage never leaks between checks
        ctx = browser.new_context()
        ctx.route("**/*", lambda route: (blocked.append(route.request.url), route.abort())
                  if route.request.url.startswith(("http://", "https://")) else route.continue_())
        p = ctx.new_page()
        p.set_default_timeout(5000)
        p.goto("file://" + HTML)
        return p

    def c_loads():
        p = fresh()
        ok = p.locator("#new-todo").count() == 1 and p.locator("#add-btn").count() == 1 and p.locator("#todo-list").count() == 1
        p.close()
        return ok, "required ids present=%s" % ok

    def c_add_one():
        p = fresh(); add(p, "Buy milk")
        t = texts(p); p.close()
        return len(t) == 1 and "Buy milk" in t[0], "items=%r" % t

    def c_add_three_order():
        p = fresh()
        for x in ["Buy milk", "Pay rent", "Call mum"]:
            add(p, x)
        t = texts(p); p.close()
        ok = len(t) == 3 and all(any(x in s for s in t) for x in ["Buy milk", "Pay rent", "Call mum"])  # any order
        return ok, "items=%r" % t

    def c_empty_ignored():
        p = fresh(); add(p, "   "); add(p, "")
        n = items(p).count(); p.close()
        return n == 0, "%d items" % n

    def c_input_cleared():
        p = fresh(); add(p, "Buy milk")
        v = p.input_value("#new-todo"); p.close()
        return v.strip() == "", "input=%r" % v

    def c_checkbox_completes():
        p = fresh(); add(p, "Buy milk")
        cb = items(p).first.locator("input[type=checkbox]")
        if cb.count() == 0:
            p.close(); return False, "no checkbox in item"
        cb.first.check()
        cls = items(p).first.get_attribute("class") or ""
        p.close()
        return "completed" in cls.split(), "class=%r" % cls

    def c_uncheck():
        p = fresh(); add(p, "Buy milk")
        cb = items(p).first.locator("input[type=checkbox]")
        if cb.count() == 0:
            p.close(); return False, "no checkbox in item"
        cb.first.check(); cb.first.uncheck()
        cls = items(p).first.get_attribute("class") or ""
        p.close()
        return "completed" not in cls.split(), "class=%r" % cls

    def delete_buttons(li):
        return li.locator("button", has_text="Delete")

    def c_delete():
        p = fresh()
        for x in ["Buy milk", "Pay rent", "Call mum"]:
            add(p, x)
        btn = delete_buttons(items(p).nth(1))
        if btn.count() == 0:
            p.close(); return False, "no Delete button in item"
        btn.first.click()
        t = texts(p); p.close()
        ok = len(t) == 2 and not any("Pay rent" in s for s in t) and any("Buy milk" in s for s in t) and any("Call mum" in s for s in t)
        return ok, "items=%r" % t

    def c_persist_reload():
        p = fresh()
        add(p, "Buy milk"); add(p, "Pay rent")
        p.reload()
        t = texts(p); p.close()
        ok = len(t) == 2 and any("Buy milk" in s for s in t) and any("Pay rent" in s for s in t)
        return ok, "after reload items=%r" % t

    def c_persist_completed():
        p = fresh()
        add(p, "Buy milk"); add(p, "Pay rent")
        cb = items(p).nth(1).locator("input[type=checkbox]")
        if cb.count() == 0:
            p.close(); return False, "no checkbox in item"
        cb.first.check()
        p.reload()
        cls = [items(p).nth(i).get_attribute("class") or "" for i in range(items(p).count())]
        checked = [items(p).nth(i).locator("input[type=checkbox]").first.is_checked() for i in range(items(p).count())
                   if items(p).nth(i).locator("input[type=checkbox]").count()]
        tx = texts(p)
        p.close()
        comp = ["completed" in c.split() for c in cls]
        names_ok = len(cls) == 2 and sum(comp) == 1 and "Pay rent" in tx[comp.index(True)]
        ok = names_ok and sorted(checked) == [False, True]
        return ok, "classes=%r checked=%r" % (cls, checked)

    def c_persist_delete():
        p = fresh()
        add(p, "Buy milk"); add(p, "Pay rent")
        btn = delete_buttons(items(p).first)
        if btn.count() == 0:
            p.close(); return False, "no Delete button in item"
        btn.first.click()
        p.reload()
        t = texts(p); p.close()
        return len(t) == 1 and "Pay rent" in t[0], "after reload items=%r" % t

    def c_localstorage_key():
        p = fresh(); add(p, "Buy milk")
        v = p.evaluate("() => localStorage.getItem('todos')")
        p.close()
        return v is not None, "localStorage['todos'] set=%s" % (v is not None)

    for name, fn in [("loads_with_required_ids", c_loads), ("add_one_item", c_add_one),
                     ("add_three_in_order", c_add_three_order), ("empty_task_ignored", c_empty_ignored),
                     ("input_cleared_after_add", c_input_cleared), ("checkbox_marks_completed", c_checkbox_completes),
                     ("uncheck_removes_completed", c_uncheck), ("delete_middle_item", c_delete),
                     ("list_persists_after_reload", c_persist_reload), ("completed_state_persists", c_persist_completed),
                     ("delete_persists_after_reload", c_persist_delete), ("uses_localstorage_key_todos", c_localstorage_key)]:
        if name == "input_cleared_after_add":
            continue  # not stated in the prompt (reviewer point 2), so not scored
        rec(name, fn)
    browser.close()

print(json.dumps({"results": results, "blocked_network_requests": blocked}))
