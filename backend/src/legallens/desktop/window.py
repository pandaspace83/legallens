"""The Mac window (DEC-113). The only module that uses pywebview and AppKit; import it only to open the app.

The page gets nothing a browser tab wouldn't have: no bridge into Python, no downloads, no other addresses. A native
dialog is opened by a signed-in request to the server (`dialogs.py`), never by the page itself.
"""

import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import AppKit
import Foundation
import objc
import WebKit
import webview
from webview.platforms import cocoa

from legallens.desktop.checks import Problem
from legallens.desktop.run import Answer
from legallens.errors import ApiError

TITLE = "LegalLens"
CANCEL, ALLOW = 0, 1  # WKNavigationActionPolicy


def initWithFrame_configuration_(self: Any, frame: Any, config: Any) -> Any:
    """Keeps cookies, cache and page storage in memory. WebKit's normal store is on disk, unencrypted, and for a Python
    program it can be shared with other Python programs. pywebview sets the store after the view has copied its
    configuration, which is too late to matter, so it is set here."""
    config.setWebsiteDataStore_(WebKit.WKWebsiteDataStore.nonPersistentDataStore())
    if config.respondsToSelector_("setWritingToolsBehavior:"):
        # Apple's Writing Tools can send the selected text to Apple's servers (DEC-112).
        config.setWritingToolsBehavior_(AppKit.NSWritingToolsBehaviorNone)
    return objc.super(cocoa.BrowserView.WebKitHost, self).initWithFrame_configuration_(frame, config)


class _OwnPagesOnly(cocoa.BrowserView.BrowserDelegate):  # type: ignore[misc]
    """The window shows LegalLens and nothing else: any other address is refused, and no second window opens."""

    origin = ""

    def webView_decidePolicyForNavigationAction_decisionHandler_(self, view: Any, action: Any, handler: Any) -> None:
        url = str(action.request().URL().absoluteString())
        handler(ALLOW if url.startswith(f"{self.origin}/") else CANCEL)

    def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
        self, view: Any, config: Any, action: Any, features: Any
    ) -> None:
        return None


class MacWindow:
    """One window. `show` blocks the main thread until the app ends; everything else may be called from any thread."""

    def __init__(self, origin: str, on_close: Callable[[], None]) -> None:
        self._origin = origin
        self._on_close = on_close
        self._window: Any = None
        self._dialog = threading.Lock()

    def show(self) -> None:
        # Its own log handler prints tracebacks, whose messages could quote a page (DEC-68).
        logging.getLogger("pywebview").handlers.clear()
        logging.getLogger("pywebview").setLevel(logging.CRITICAL)
        _OwnPagesOnly.origin = self._origin
        # Added to pywebview's view class: that class names itself in its own calls, so a subclass can't replace it.
        objc.classAddMethods(cocoa.BrowserView.WebKitHost, [initWithFrame_configuration_])
        cocoa.BrowserView.BrowserDelegate = _OwnPagesOnly  # type: ignore[misc]
        webview.settings["ALLOW_FILE_URLS"] = False
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
        _use_our_name()
        self._window = webview.create_window(
            TITLE, f"{self._origin}/", width=1440, height=900, min_size=(900, 600), text_select=True, zoomable=True
        )
        self._window.events.closing += self._closing
        # Without this, macOS slows a hidden app down, and a long summary with it.
        awake = Foundation.NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
            Foundation.NSActivityUserInitiatedAllowingIdleSystemSleep, "Background jobs"
        )
        # private_mode would wipe the shared store on disk, which this window doesn't use.
        webview.start(private_mode=False)
        Foundation.NSProcessInfo.processInfo().endActivity_(awake)

    def save_as(self, name: str) -> Path | None:
        downloads = Path.home() / "Downloads"
        return self._ask_for_path(webview.FileDialog.SAVE, downloads, name)

    def choose_folder(self, start: Path) -> Path | None:
        return self._ask_for_path(webview.FileDialog.FOLDER, start, "")

    def _ask_for_path(self, kind: Any, start: Path, name: str) -> Path | None:
        if not self._dialog.acquire(blocking=False):
            raise ApiError(409, "dialog_open", "Another LegalLens dialog is already open.")
        try:
            answer = self._window.create_file_dialog(kind, directory=str(start), save_filename=name)
        finally:
            self._dialog.release()
        if not answer:
            return None
        return Path(str(answer if isinstance(answer, str) else answer[0]))

    def _closing(self) -> None:
        """Runs for the close button, for Quit and at log-out. Quit ends the process right after this returns, so the
        server is stopped here. The window goes first, because stopping can take some seconds."""
        self._window.native.orderOut_(None)
        self._on_close()

    def come_forward(self) -> None:
        if self._window is not None:
            self._window.restore()
            self._window.show()


class MacScreen:
    def tell(self, problem: Problem) -> None:
        _alert("LegalLens can’t open", [problem], ["Quit"])

    def ask(self, problems: list[Problem]) -> Answer:
        if any(p.blocks for p in problems):
            answers: list[tuple[str, Answer]] = [("Check Again", "again"), ("Quit", "quit")]
            title = "LegalLens can’t open yet"
        else:
            answers = [("Check Again", "again"), ("Open Anyway", "open"), ("Quit", "quit")]
            title = "LegalLens can open, but not everything will work"
        label = next((p.repair_label for p in problems if p.repair is not None), None)
        if label:  # the first button is the default one
            answers.insert(0, (label, "fix"))
        return answers[_alert(title, problems, [label for label, _ in answers])][1]

    def window(self, origin: str, on_close: Callable[[], None]) -> MacWindow:
        return MacWindow(origin, on_close)


def _alert(title: str, problems: list[Problem], buttons: list[str]) -> int:
    """The number of the button pressed. The text can be selected, so a command can be copied into Terminal."""
    _use_our_name()
    alert = AppKit.NSAlert.alloc().init()
    alert.setMessageText_(title)
    text = AppKit.NSTextField.wrappingLabelWithString_("\n\n".join(f"{p.title}\n{p.fix}" for p in problems))
    text.setFrameSize_(text.sizeThatFits_(AppKit.NSMakeSize(460, 10_000)))
    alert.setAccessoryView_(text)
    for label in buttons:
        alert.addButtonWithTitle_(label)
    AppKit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
    return int(alert.runModal() - AppKit.NSAlertFirstButtonReturn)


def _use_our_name() -> None:
    """Started from a terminal there is no app bundle, and the menus would say "python3"."""
    info = AppKit.NSBundle.mainBundle().infoDictionary()
    if info.get("CFBundleIdentifier") is None:
        info["CFBundleName"] = TITLE
