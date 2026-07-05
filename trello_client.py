#!/usr/bin/env python3
"""
trello_client.py — the ONLY thing in this system that talks to the Trello REST
API. Everything funnels through one rate-limited request path so we can never
exceed Trello's cap (~100 req / 10s per token; ~300 / 10s per key).

Design:
  - One process-wide lock + sliding window pace every call (default ~8 req/s,
    max 80 per rolling 10s). On HTTP 429 we honour Retry-After and retry.
  - Reads and writes are separate method groups. The GUI and show/count use
    reads only, so a read-path bug can never mutate the board.
  - Board scoping: writes verify the target card/list belongs to the configured
    board before doing anything (see _assert_on_board).

Docs: https://developer.atlassian.com/cloud/trello/rest/
"""

import json
import threading
import time
from collections import deque
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
CONFIG_FILE = HERE / "config.json"
API = "https://api.trello.com/1"

# pacing
_MIN_INTERVAL = 0.12          # seconds between calls (~8/s)
_WINDOW = 10.0                # rolling window (s)
_WINDOW_MAX = 80              # max calls per window (well under Trello's 100)
_MAX_RETRIES = 5


class TrelloError(RuntimeError):
    pass


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        raise TrelloError(
            "config.json not found. Copy config.example.json to config.json and "
            "fill in api_key, token and board_id (see README).")
    cfg = json.loads(CONFIG_FILE.read_text())
    for k in ("api_key", "token", "board_id"):
        if not cfg.get(k):
            raise TrelloError(f"config.json missing '{k}'")
    return cfg


class TrelloClient:
    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or load_config()
        self.key = self.cfg["api_key"]
        self.token = self.cfg["token"]
        self._session = requests.Session()
        self._lock = threading.Lock()          # serialises + paces every call
        self._recent: deque[float] = deque()   # request timestamps (window)
        self._last = 0.0
        # resolve short board link -> canonical id once
        self.board_id = self._resolve_board_id(self.cfg["board_id"])

    # --- rate-limited core --------------------------------------------------

    def _pace(self):
        """Block until it's safe to issue another request. Holds _lock."""
        now = time.monotonic()
        # min interval
        wait = self._last + _MIN_INTERVAL - now
        if wait > 0:
            time.sleep(wait)
            now = time.monotonic()
        # sliding window
        while self._recent and now - self._recent[0] > _WINDOW:
            self._recent.popleft()
        if len(self._recent) >= _WINDOW_MAX:
            sleep_for = _WINDOW - (now - self._recent[0]) + 0.01
            if sleep_for > 0:
                time.sleep(sleep_for)
            now = time.monotonic()
            while self._recent and now - self._recent[0] > _WINDOW:
                self._recent.popleft()
        self._last = now
        self._recent.append(now)

    def _request(self, method: str, path: str, **params) -> object:
        params.setdefault("key", self.key)
        params["token"] = self.token
        url = f"{API}{path}"
        for attempt in range(_MAX_RETRIES):
            with self._lock:
                self._pace()
            r = self._session.request(method, url, params=params, timeout=30)
            if r.status_code == 429:
                retry = float(r.headers.get("Retry-After", 1)) or 1
                time.sleep(min(retry, 10))
                continue
            if r.status_code >= 400:
                raise TrelloError(f"{method} {path} -> {r.status_code}: {r.text[:200]}")
            if not r.text:
                return None
            try:
                return r.json()
            except ValueError:
                return r.text
        raise TrelloError(f"{method} {path} still rate-limited after retries")

    # --- board scoping ------------------------------------------------------

    def _resolve_board_id(self, ident: str) -> str:
        b = self._request("GET", f"/boards/{ident}", fields="id")
        return b["id"]

    def _assert_on_board(self, card: dict):
        if card.get("idBoard") and card["idBoard"] != self.board_id:
            raise TrelloError(
                f"refusing to touch card {card.get('id')}: it belongs to board "
                f"{card['idBoard']}, not the configured {self.board_id}")

    # ======================================================================
    # READS
    # ======================================================================

    def get_board(self) -> dict:
        return self._request("GET", f"/boards/{self.board_id}",
                             fields="id,name,shortLink")

    def get_lists(self) -> list[dict]:
        return self._request("GET", f"/boards/{self.board_id}/lists",
                             fields="id,name,closed", filter="open")

    def get_labels(self) -> list[dict]:
        return self._request("GET", f"/boards/{self.board_id}/labels",
                             fields="id,name,color", limit=1000)

    def get_cards(self) -> list[dict]:
        """All open cards on the board, with the fields the board needs."""
        return self._request(
            "GET", f"/boards/{self.board_id}/cards",
            fields="id,idShort,name,desc,due,dueComplete,idList,idLabels,"
                   "labels,dateLastActivity,idBoard",
            filter="open")

    def get_card(self, card_id: str) -> dict:
        return self._request("GET", f"/cards/{card_id}",
                             fields="id,name,idList,idLabels,idBoard,closed")

    def get_card_list_moves(self, card_id: str, limit: int = 20) -> list[dict]:
        """This card's list-move history, newest first. Each action carries
        data.listBefore / data.listAfter ({id,name}). Used to send a card back
        to where it came from when it's pulled out of Done."""
        return self._request("GET", f"/cards/{card_id}/actions",
                             filter="updateCard:idList", limit=limit) or []

    # ======================================================================
    # WRITES (each verifies board scope first where a card is involved)
    # ======================================================================

    def create_list(self, name: str) -> dict:
        return self._request("POST", "/lists", name=name, idBoard=self.board_id)

    def ensure_label(self, name: str, color: str = "null") -> dict:
        for lbl in self.get_labels():
            if (lbl.get("name") or "").lower() == name.lower():
                return lbl
        return self._request("POST", "/labels", name=name, color=color,
                             idBoard=self.board_id)

    def create_card(self, list_id: str, name: str, desc: str = "",
                    due: str | None = None, label_ids: list[str] | None = None) -> dict:
        params = {"idList": list_id, "name": name}
        if desc:
            params["desc"] = desc
        if due:
            params["due"] = due
        if label_ids:
            params["idLabels"] = ",".join(label_ids)
        return self._request("POST", "/cards", **params)

    def set_name(self, card_id: str, name: str):
        self._assert_on_board(self.get_card(card_id))
        return self._request("PUT", f"/cards/{card_id}", name=name)

    def move_card(self, card_id: str, list_id: str):
        self._assert_on_board(self.get_card(card_id))
        return self._request("PUT", f"/cards/{card_id}", idList=list_id)

    def set_due(self, card_id: str, due: str | None):
        self._assert_on_board(self.get_card(card_id))
        # empty string clears the due date in Trello
        return self._request("PUT", f"/cards/{card_id}", due=due if due else "")

    def add_label(self, card_id: str, label_id: str):
        self._assert_on_board(self.get_card(card_id))
        return self._request("POST", f"/cards/{card_id}/idLabels", value=label_id)

    def remove_label(self, card_id: str, label_id: str):
        self._assert_on_board(self.get_card(card_id))
        return self._request("DELETE", f"/cards/{card_id}/idLabels/{label_id}")

    def archive_card(self, card_id: str):
        """Soft delete: archive (recoverable in Trello). The default 'delete'."""
        self._assert_on_board(self.get_card(card_id))
        return self._request("PUT", f"/cards/{card_id}", closed="true")

    def unarchive_card(self, card_id: str):
        self._assert_on_board(self.get_card(card_id))
        return self._request("PUT", f"/cards/{card_id}", closed="false")

    def delete_card_hard(self, card_id: str):
        """IRREVERSIBLE. Only called on an explicit hard-delete path."""
        self._assert_on_board(self.get_card(card_id))
        return self._request("DELETE", f"/cards/{card_id}")
