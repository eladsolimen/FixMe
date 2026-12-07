"""Tests for fixme.pyw. Run from the repo root:  python -m unittest discover tests"""

import importlib.machinery
import importlib.util
import hashlib
import io
import json
import os
import queue
import struct
import tempfile
import threading
import types
import unittest
import zipfile
from unittest import mock

_PATH = os.path.join(os.path.dirname(__file__), os.pardir, "fixme.pyw")
_loader = importlib.machinery.SourceFileLoader("fixme", _PATH)
_spec = importlib.util.spec_from_loader("fixme", _loader)
fixme = importlib.util.module_from_spec(_spec)
_loader.exec_module(fixme)


class LayoutHintsTests(unittest.TestCase):
    def test_hebrew_gibberish_is_retyped_as_english(self):
        self.assertEqual(fixme.layout_hints("ךםהק"), [("ךםהק", "love")])

    def test_latin_gibberish_is_retyped_as_hebrew(self):
        self.assertEqual(fixme.layout_hints("akuo"), [("akuo", "שלום")])

    def test_normal_english_sentence_gets_no_hints(self):
        self.assertEqual(fixme.layout_hints("i realy wnat this tool"), [])

    def test_latin_words_are_suspect_in_mixed_text(self):
        hints = dict(fixme.layout_hints("שלום akuo"))
        self.assertEqual(hints["akuo"], "שלום")
        self.assertIn("שלום", hints)


class BuildPromptTests(unittest.TestCase):
    def test_text_is_wrapped_last(self):
        prompt = fixme.build_prompt("this is helo wrold", "fix")
        self.assertTrue(prompt.startswith(fixme.PROMPTS["fix"]))
        self.assertTrue(prompt.endswith("<text>\nthis is helo wrold\n</text>"))
        self.assertNotIn("<retyped>", prompt)

    def test_layout_hints_include_whole_retyped_text(self):
        prompt = fixme.build_prompt("ךםהק טםו", "polish")
        self.assertIn("ךםהק -> love", prompt)
        self.assertIn("(whole text re-typed: love you)", prompt)

    def test_translate_style_is_not_told_to_keep_the_language(self):
        self.assertIn("NEVER translate", fixme.build_prompt("ךםהק טםו", "fix"))
        self.assertNotIn("NEVER translate", fixme.build_prompt("ךםהק טםו", "english"))


class CustomStylesTests(unittest.TestCase):
    def tearDown(self):
        fixme.set_custom_styles([])

    def test_parse_skips_bad_and_duplicate_lines(self):
        styles = fixme.parse_custom_styles(
            "Hebrew: translate it into Hebrew\n\nno colon here\n: no name\nEmpty:\n"
            "hebrew: a duplicate name\nTime: keep 10:30 as is\n")
        self.assertEqual(styles, [("Hebrew", "translate it into Hebrew"), ("Time", "keep 10:30 as is")])

    def test_custom_style_gets_a_prompt_and_built_ins_stay_first(self):
        fixme.set_custom_styles([("Pirate", "make it sound like a pirate.")])
        self.assertEqual(list(fixme.STYLE_NAMES)[:len(fixme.BUILTIN_STYLES)], list(fixme.BUILTIN_STYLES))
        self.assertEqual(fixme.STYLE_NAMES["custom:Pirate"], "Pirate")
        prompt = fixme.build_prompt("helo", "custom:Pirate")
        self.assertIn("make it sound like a pirate. Unless", prompt)
        self.assertTrue(prompt.endswith("<text>\nhelo\n</text>"))
        fixme.set_custom_styles([])
        self.assertNotIn("custom:Pirate", fixme.STYLE_NAMES)
        self.assertTrue(fixme.build_prompt("helo", "custom:Pirate").startswith(fixme.PROMPTS["polish"]))

    def test_load_custom_styles_ignores_broken_config(self):
        self.assertEqual(fixme.load_custom_styles([["A", "do x"], ["B", ""]]), [("A", "do x")])
        self.assertEqual(fixme.load_custom_styles("oops"), [])
        self.assertEqual(fixme.load_custom_styles(None), [])

    def test_hotkeys_from_old_and_new_config(self):
        ids = ["polish", "fix", "shorter", "custom:A"]
        old = {"hotkey_mods": 3, "hotkey_vk": 0x48, "fix_hotkey_vk": 0}  # from FixMe 1.2
        self.assertEqual(fixme.load_hotkeys(old, ids),
                         {"polish": (3, 0x48), "fix": (3, 0), "shorter": (0, 0), "custom:A": (0, 0)})
        new = {"hotkeys": {"polish": [2, 0x4A], "custom:A": [6, 0x4B], "shorter": "bad"}, "hotkey_vk": 0x48}
        self.assertEqual(fixme.load_hotkeys(new, ids),
                         {"polish": (2, 0x4A), "fix": fixme.DEFAULT_HOTKEYS["fix"], "shorter": (0, 0),
                          "custom:A": (6, 0x4B)})


class CleanOutputTests(unittest.TestCase):
    def test_strips_code_fence_and_text_tags(self):
        self.assertEqual(fixme.clean_output("```\nHello.\n```", "helo"), "Hello.")
        self.assertEqual(fixme.clean_output("<text>\nHello.\n</text>", "helo"), "Hello.")

    def test_strips_added_quotes_but_keeps_original_ones(self):
        self.assertEqual(fixme.clean_output('"Hello."', "helo"), "Hello.")
        self.assertEqual(fixme.clean_output("\u201cHello.\u201d", "helo"), "Hello.")
        self.assertEqual(fixme.clean_output('"Hello."', '"helo"'), '"Hello."')

    def test_keeps_surrounding_whitespace_and_crlf(self):
        self.assertEqual(fixme.clean_output("A.\nB.", "  a\r\nb \r\n"), "  A.\r\nB. \r\n")


class ErrorHandlingTests(unittest.TestCase):
    def test_friendly_error(self):
        self.assertIn("copilot login", fixme.friendly_error("Error: not logged in"))
        self.assertIn("winget install", fixme.friendly_error("'copilot' not found on PATH"))
        self.assertEqual(fixme.friendly_error("something else"), "something else")

    def test_model_unavailable_switches_to_auto_once(self):
        with mock.patch.object(fixme, "MODEL", "some-model"):
            self.assertFalse(fixme.model_unavailable("network error"))
            self.assertEqual(fixme.MODEL, "some-model")
            self.assertTrue(fixme.model_unavailable("Model some-model is not available"))
            self.assertEqual(fixme.MODEL, "auto")
            self.assertFalse(fixme.model_unavailable("Model auto is not available"))

    def test_model_switch_is_reported_so_it_can_be_saved(self):
        calls = []
        with mock.patch.object(fixme, "MODEL", "some-model"), mock.patch.object(fixme, "ON_MODEL_SWITCH", [lambda: calls.append(1)]):
            fixme.model_unavailable("Model some-model is not enabled")
        self.assertEqual(calls, [1])

    def test_falsy_config_values_are_kept(self):
        with mock.patch.dict(os.environ, {"FIXME_EFFORT": ""}), tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cfg.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"effort": "", "model": None}, f)
            with mock.patch.object(fixme, "CONFIG_PATH", path):
                self.assertEqual(fixme._cfg_value("effort", "FIXME_EFFORT", "low"), "")
                self.assertEqual(fixme._cfg_value("model", "FIXME_MODEL", "m"), "m")
                self.assertEqual(fixme._cfg_value("missing", "FIXME_MISSING", "d"), "d")


class CopilotPrivacyTests(unittest.TestCase):
    def test_tools_are_really_turned_off(self):
        args = fixme.copilot_args()
        self.assertIn("--available-tools=", args)  # a bare --available-tools leaves every tool on
        self.assertNotIn("--available-tools", args)

    def test_cli_notice_chunk_is_not_part_of_the_answer(self):
        agent = fixme.CopilotAgent()
        def update(text):
            return json.dumps({"method": "session/update", "params": {"sessionId": "s", "update": {
                "sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": text}}}}) + "\n"
        agent.proc = types.SimpleNamespace(stdout=[
            update("Info: Disabled tools: create, edit, powershell, write_agent"), update("The dog "), update("is happy")])
        agent._reader(agent.proc)
        self.assertEqual("".join(agent.chunks["s"]), "The dog is happy")

    def test_login_fallback_uses_the_default_copilot_home(self):
        with mock.patch.object(fixme, "_private_home", True):
            self.assertEqual(fixme.copilot_env()["COPILOT_HOME"], fixme.PRIVATE_COPILOT_HOME)
            self.assertFalse(fixme.login_fallback("network error"))
            self.assertTrue(fixme.login_fallback("Error: not logged in"))
            self.assertEqual(fixme.copilot_env().get("COPILOT_HOME"), os.environ.get("COPILOT_HOME"))
            self.assertFalse(fixme.login_fallback("Error: not logged in"))

    def test_history_is_wiped_but_settings_are_kept(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(fixme, "PRIVATE_COPILOT_HOME", home), \
                mock.patch.object(fixme, "_private_home", True):
            for p in ("session-state/a/events.jsonl", "session-state/b/events.jsonl", "logs/x.log",
                      "session-store.db", "session-store.db-wal", "config.json"):
                os.makedirs(os.path.dirname(os.path.join(home, p)), exist_ok=True)
                open(os.path.join(home, p), "w").close()
            fixme.clear_private_history("a")
            self.assertEqual(os.listdir(os.path.join(home, "session-state")), ["b"])
            fixme.clear_private_history()
            self.assertEqual(os.listdir(home), ["config.json"])

    def test_nothing_is_deleted_from_the_users_own_copilot_home(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(fixme, "PRIVATE_COPILOT_HOME", home), \
                mock.patch.object(fixme, "_private_home", False):
            open(os.path.join(home, "session-store.db"), "w").close()
            fixme.clear_private_history()
            self.assertEqual(os.listdir(home), ["session-store.db"])


class ClipboardSnapshotTests(unittest.TestCase):
    """Uses the real Windows clipboard; whatever was on it is put back afterwards."""

    def setUp(self):
        self.saved = fixme.clipboard_snapshot()
        if self.saved is None:
            self.skipTest("clipboard not available")

    def tearDown(self):
        fixme.clipboard_restore(self.saved)

    def put(self, items):
        self.assertTrue(fixme._open_clipboard())
        try:
            fixme.user32.EmptyClipboard()
            for fmt, blob in items.items():
                fixme.user32.SetClipboardData(fmt, fixme._alloc(blob))
        finally:
            fixme.user32.CloseClipboard()

    def test_non_text_formats_survive_a_round_trip(self):
        html = fixme.user32.RegisterClipboardFormatW("HTML Format")
        dib = 8  # CF_DIB: what an image copied from Paint or a browser carries
        # 2x2 32-bit BITMAPINFOHEADER + pixels
        image = struct.pack("<IiiHHIIiiII", 40, 2, 2, 1, 32, 0, 16, 0, 0, 0, 0) + bytes(range(16))
        self.put({html: b"<b>bold</b>\0", dib: image})
        snap = fixme.clipboard_snapshot()
        fixme.clipboard_set("temporary text")
        self.assertTrue(fixme.clipboard_restore(snap))
        after = fixme.clipboard_snapshot()
        self.assertEqual(after[html][:12], b"<b>bold</b>\0")
        self.assertEqual(after[dib][:len(image)], image)
        self.assertIsNone(fixme.clipboard_get())

    def test_windows_conversions_are_not_saved(self):
        self.put({13: "hi\0".encode("utf-16-le")})  # CF_UNICODETEXT; Windows offers CF_TEXT/OEMTEXT too
        self.assertEqual([f for f in fixme.clipboard_snapshot() if f in (1, 7, 13)], [13])

    def test_empty_clipboard_stays_empty(self):
        self.put({})
        snap = fixme.clipboard_snapshot()
        fixme.clipboard_set("temporary text")
        fixme.clipboard_restore(snap)
        self.assertIsNone(fixme.clipboard_get())


class FakeDesktop:
    """Stands in for the focused text box, the clipboard and the keyboard."""

    def __init__(self, field_text, selection=""):
        self.field, self.selection, self.clip = field_text, selection, "user's clipboard"
        self.window, self.keys = 100, []

    def tap(self, *vks):
        self.keys.append(vks)
        if vks == (fixme.VK_CONTROL, ord("A")):
            self.selection = self.field
        elif vks == (fixme.VK_CONTROL, ord("V")):
            self.field, self.selection = self.clip, ""

    def copy_and_wait(self):
        if self.selection:
            self.clip = self.selection
            return True
        return False

    def collapse_selection(self):
        self.keys.append("collapse")
        self.selection = ""

    def clipboard_set(self, text):
        self.clip = text

    def clipboard_snapshot(self):
        return {"snapshot": self.clip}

    def clipboard_restore(self, snap):
        self.clip = snap["snapshot"]

    def run(self, ask_copilot, switch_window=False, excluded=None, preview=None):
        user32 = mock.Mock()
        user32.GetForegroundWindow.side_effect = lambda: self.window

        def ask(text, mode):
            if switch_window:
                self.window = 200
            return ask_copilot(text, mode)

        app = types.SimpleNamespace(events=queue.Queue(), last_external=None, busy=True,
                                    excluded_app=lambda hwnd: excluded, _preview=preview is not None,
                                    _confirm=lambda *a: preview == "replace")
        with mock.patch.multiple(
                fixme, user32=user32, window_pid=lambda h: 1, wait_modifiers_released=lambda: None,
                tap=self.tap, copy_and_wait=self.copy_and_wait, collapse_selection=self.collapse_selection,
                clipboard_get=lambda: self.clip, clipboard_set=self.clipboard_set, ask_copilot=ask,
                clipboard_snapshot=self.clipboard_snapshot, clipboard_restore=self.clipboard_restore):
            fixme.FixMe._work(app, "fix")
        events = []
        while not app.events.empty():
            events.append(app.events.get())
        return events


def fail_copilot(text, mode):
    raise RuntimeError("Copilot error")


class SelectionAfterFixTests(unittest.TestCase):
    """When FixMe selects the whole field itself, it must not leave it selected without pasting."""

    def test_text_too_long_is_deselected(self):
        desk = FakeDesktop("x" * (fixme.MAX_CHARS + 1))
        events = desk.run(fail_copilot)
        self.assertEqual(desk.selection, "")
        self.assertTrue(any("characters" in e[1] for e in events if e[0] == "toast"))
        self.assertEqual(desk.clip, "user's clipboard")

    def test_copilot_error_after_select_all_is_deselected(self):
        desk = FakeDesktop("helo")
        desk.run(fail_copilot)
        self.assertEqual(desk.selection, "")
        self.assertEqual(desk.field, "helo")

    def test_already_correct_text_is_deselected(self):
        desk = FakeDesktop("Hello.")
        desk.run(lambda text, mode: text)
        self.assertEqual(desk.selection, "")

    def test_successful_fix_pastes_without_extra_keys(self):
        desk = FakeDesktop("helo")
        desk.run(lambda text, mode: "Hello.")
        self.assertEqual(desk.field, "Hello.")
        self.assertNotIn("collapse", desk.keys)
        self.assertEqual(desk.clip, "user's clipboard")

    def test_users_own_selection_is_left_alone(self):
        desk = FakeDesktop("helo world", selection="helo")
        desk.run(fail_copilot)
        self.assertEqual(desk.selection, "helo")
        self.assertNotIn("collapse", desk.keys)

    def test_no_keys_sent_after_user_switches_windows(self):
        desk = FakeDesktop("helo")
        desk.run(lambda text, mode: "Hello.", switch_window=True)
        self.assertNotIn("collapse", desk.keys)
        self.assertEqual(desk.clip, "Hello.")

    def test_no_keys_sent_after_a_slow_failure(self):
        desk = FakeDesktop("helo")
        with mock.patch.object(fixme, "DESELECT_WITHIN", 0):
            desk.run(fail_copilot)
        self.assertNotIn("collapse", desk.keys)


class PreviewTests(unittest.TestCase):
    def test_diff_groups_changed_words(self):
        segs = fixme.diff_segments("teh meeting is tomorow", "The meeting is tomorrow.")
        self.assertEqual(segs, [("del", "teh"), ("add", "The"), ("same", " meeting is "),
                                ("del", "tomorow"), ("add", "tomorrow.")])
        self.assertEqual(fixme.diff_segments("this is helo wrold", "this is hello world")[1:],
                         [("del", "helo wrold"), ("add", "hello world")])

    def test_accepted_preview_pastes(self):
        desk = FakeDesktop("helo")
        desk.run(lambda text, mode: "Hello.", preview="replace")
        self.assertEqual(desk.field, "Hello.")

    def test_rejected_preview_keeps_text_and_deselects(self):
        desk = FakeDesktop("helo")
        desk.run(lambda text, mode: "Hello.", preview="keep")
        self.assertEqual((desk.field, desk.selection), ("helo", ""))
        self.assertEqual(desk.clip, "user's clipboard")

    def confirm_with_keys(self, *keys):
        app = types.SimpleNamespace(events=queue.Queue(), double_tab=types.SimpleNamespace(key_filter=None))
        result, swallowed = [], []
        worker = threading.Thread(target=lambda: result.append(fixme.FixMe._confirm(app, "a", "b", 1, "fix")))
        worker.start()
        app.events.get(timeout=2)  # the popup request
        for vk, down in keys:
            swallowed.append(app.double_tab.key_filter(vk, down))
        worker.join(2)
        self.assertIsNone(app.double_tab.key_filter)
        return result[0], swallowed

    def test_enter_replaces_and_is_swallowed(self):
        self.assertEqual(self.confirm_with_keys((fixme.VK_RETURN, True)), (True, [True]))

    def test_any_other_key_keeps_text_and_cannot_type_over_it(self):
        self.assertEqual(self.confirm_with_keys((fixme.VK_SHIFT, True), (ord("X"), True)), (False, [False, True]))

    @staticmethod
    def drawn(lines):
        return [(rtl, "".join(t for _, t in line)) for rtl, line in lines]

    def test_layout_wraps_between_words(self):
        segs = fixme.diff_segments("teh meeting is tomorow", "The meeting is tomorrow.")
        self.assertEqual(self.drawn(fixme.layout_diff(segs, len, 16)),
                         [(False, "teh The meeting"), (False, "is tomorow"), (False, "tomorrow.")])

    def test_layout_puts_right_to_left_lines_in_drawing_order(self):
        # Tk draws words left to right, so a Hebrew line is reversed - but "v1.3" keeps its order
        segs = fixme.diff_segments("שלום עולם v1.3\nתודה", "שלום עולם v1.3\nתודה!")
        self.assertEqual(self.drawn(fixme.layout_diff(segs, len, 100)),
                         [(True, "v1.3 עולם שלום"), (True, "!תודה")])


class ExcludedAppsTests(unittest.TestCase):
    def test_fix_does_nothing_in_an_excluded_app(self):
        desk = FakeDesktop("git status")
        events = desk.run(lambda text, mode: "Git status.", excluded="WindowsTerminal.exe")
        self.assertEqual(desk.keys, [])  # no Ctrl+C: that would stop the running command
        self.assertEqual(desk.field, "git status")
        self.assertTrue(any("WindowsTerminal.exe" in e[1] for e in events if e[0] == "toast"))

    def tab(self, allowed):
        hook = fixme.DoubleTab(lambda: None, allowed=lambda: allowed)
        key = types.SimpleNamespace(vkCode=fixme.VK_TAB, scanCode=15, flags=0)
        with mock.patch.object(fixme, "modifiers_down", lambda: False):
            swallowed = hook._handle(key, True)
        if hook.pending:
            hook.pending.cancel()
        return swallowed

    def test_tab_passes_straight_through_where_tab_tab_is_off(self):
        self.assertFalse(self.tab(allowed=False))

    def test_tab_is_held_back_elsewhere(self):
        self.assertTrue(self.tab(allowed=True))

    def test_full_screen_means_captionless_and_covering_the_monitor(self):
        mon = (0, 0, 1920, 1080)
        caption, popup = 0x00C00000, 0x80000000
        self.assertTrue(fixme.covers_monitor(mon, mon, popup))  # a game
        self.assertFalse(fixme.covers_monitor((-8, -8, 1928, 1088), mon, caption))  # maximized, hidden taskbar
        self.assertFalse(fixme.covers_monitor((0, 0, 1920, 1040), mon, popup))  # doesn't cover the taskbar


def _release(tag, files=("FixMe-{v}-win-x64.zip",), **extra):
    v = tag.lstrip("v")
    assets = [{"name": f.format(v=v), "size": 3, "digest": "sha256:ABC",
               "browser_download_url": f"https://example.test/{f.format(v=v)}"} for f in files]
    return {"tag_name": tag, "assets": assets, "html_url": f"https://example.test/{tag}", **extra}


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _zip(names):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in names:
            z.writestr(name, "x")
    return buf.getvalue()


class UpdateTests(unittest.TestCase):
    def test_versions_compare_as_numbers(self):
        self.assertGreater(fixme.version_tuple("1.10.0"), fixme.version_tuple("v1.9.9"))
        self.assertEqual(fixme.version_tuple("v1.3.0-beta"), (1, 3, 0))

    def test_newer_release_with_its_zip_is_offered(self):
        up = fixme.newer_release(_release("v1.3.0"), current="1.2.0")
        self.assertEqual((up["version"], up["url"], up["sha256"]),
                         ("1.3.0", "https://example.test/FixMe-1.3.0-win-x64.zip", "abc"))

    def test_nothing_offered_unless_newer_finished_and_stable(self):
        for release in (_release("v1.2.0"), _release("v1.1.0"), _release("v1.3.0", files=("notes.txt",)),
                        _release("v1.3.0", prerelease=True), _release("v1.3.0", draft=True), {}):
            self.assertIsNone(fixme.newer_release(release, current="1.2.0"), release)

    def _download(self, data, **update):
        update = {"version": "1.3.0", "url": "https://example.test/z", "size": len(data), **update}
        folder = tempfile.mkdtemp()
        self.addCleanup(fixme.shutil.rmtree, folder, True)
        return folder, fixme.download_update(update, os.path.join(folder, "up"),
                                             opener=lambda req, timeout: _Response(data))

    def test_download_unpacks_the_release_and_returns_its_installer(self):
        data = _zip(["install.ps1", "FixMe/FixMe.exe"])
        folder, script = self._download(data, sha256=hashlib.sha256(data).hexdigest())
        self.assertEqual(script, os.path.join(folder, "up", "files", "install.ps1"))
        self.assertTrue(os.path.isfile(os.path.join(folder, "up", "files", "FixMe", "FixMe.exe")))

    def test_damaged_or_wrong_downloads_are_refused(self):
        good = _zip(["install.ps1", "FixMe/FixMe.exe"])
        with self.assertRaisesRegex(RuntimeError, "damaged"):
            self._download(good, sha256="0" * 64)
        with self.assertRaisesRegex(RuntimeError, "damaged"):
            self._download(good, size=len(good) + 1)
        with self.assertRaisesRegex(RuntimeError, "doesn't look like"):
            self._download(_zip(["install.ps1"]))

    def _app(self):
        app = types.SimpleNamespace(update=None, update_status="checking", update_checked=False, cfg={},
                                    toasts=[], menus=0)
        app.toast = lambda text, kind="info": app.toasts.append((text, kind))
        app._build_menu = lambda: setattr(app, "menus", app.menus + 1)
        app._save_cfg = lambda: None
        return app

    def test_new_version_is_announced_once(self):
        app, up = self._app(), fixme.newer_release(_release("v9.0.0"))
        fixme.FixMe._on_update(app, up, None, False)
        fixme.FixMe._on_update(app, up, None, False)
        self.assertEqual((app.update, app.menus, len(app.toasts)), (up, 1, 1))
        self.assertIn("9.0.0", app.toasts[0][0])

    def test_offline_check_is_quiet_unless_asked(self):
        app = self._app()
        with mock.patch("builtins.print"):
            fixme.FixMe._on_update(app, None, OSError("offline"), False)
            self.assertEqual((app.update_status, app.toasts), ("error", []))
            fixme.FixMe._on_update(app, None, OSError("offline"), True)
        self.assertEqual(app.toasts[0][1], "err")

    def test_settings_row_reflects_the_update_state(self):
        up = {"version": "1.3.0"}
        self.assertEqual(fixme.update_view(None, "", checked=True)[1], "FixMe is up to date")
        self.assertFalse(fixme.update_view(None, "checking")[3])
        self.assertTrue(fixme.update_view(up, "")[3])
        self.assertIn("40%", fixme.update_view(up, "downloading", 0.4)[1])
        self.assertFalse(fixme.update_view(up, "installing")[3])


if __name__ == "__main__":
    unittest.main()
