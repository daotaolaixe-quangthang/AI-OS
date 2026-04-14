#!/usr/bin/env python3
"""
_yaml_shared.py -- Shared minimal YAML parser for AI-OS tooling.

ZERO external dependencies (no PyYAML, no PyPI packages).

Handles the subset of YAML used in AI-OS manifest.yaml files:
  - Top-level scalar key: value
  - Block scalars:   description: > ... (collects next indented lines)
  - Inline lists:    tags: [a, b, c]
  - Block lists:     - item  (including block list items with sub-keys)
  - Sub-mappings:    metadata:\n  author: x
  - 3-level nesting: dependencies:\n  external:\n    - url: x\n      name: y

Import in other tools:
    from _yaml_shared import parse_yaml_minimal

This module intentionally has NO __main__ block -- it is a library only.
"""

from __future__ import annotations

import re


# --------------------------------------------------------------------------- #
# Helpers                                                                      #
# --------------------------------------------------------------------------- #

def _chomp(s: str) -> str:
    """Strip trailing whitespace / comment."""
    s = s.strip()
    return None if s in ("~", "null", "Null", "NULL") else s   # type: ignore[return-value]


def _parse_inline_list(raw: str) -> list[str]:
    """Parse  [a, b, c]  → ['a', 'b', 'c']."""
    inner = raw.strip().lstrip("[").rstrip("]")
    return [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]


# --------------------------------------------------------------------------- #
# Core parser                                                                  #
# --------------------------------------------------------------------------- #

def parse_yaml_minimal(raw: str) -> dict:
    """
    Parse a YAML string into a plain Python dict.

    Supports:
      - Scalar values (strings, numbers)
      - Inline lists:   key: [a, b, c]
      - Block scalars:  key: >\\n  continued...
      - Block lists:    key:\\n  - item\\n  - item
      - Block list items with sub-keys (depth-2 dicts):
            - url: https://...
              name: something
      - Sub-mappings (depth-1 dicts):
            metadata:\\n  author: x
      - 3-level deep sub-mappings with block list items:
            dependencies:\\n  external:\\n    - url: x\\n      name: y

    Does NOT support:
      - Anchors / aliases
      - Multi-document streams
      - Quoted multiline strings
    """
    lines = raw.splitlines()
    result: dict = {}
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip blank lines and comments
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        # Only process top-level keys (indent == 0)
        indent = len(line) - len(line.lstrip())
        if indent != 0:
            i += 1
            continue

        # Match   key: value
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)', stripped)
        if not m:
            i += 1
            continue

        key = m.group(1)
        val = m.group(2).strip()
        i += 1

        # ── Inline list: key: [a, b, c] ───────────────────────────────────
        if val.startswith("["):
            result[key] = _parse_inline_list(val)
            continue

        # ── Block scalar / folded: key: > or key: | ──────────────────────────
        if val in (">", "|", ">-", "|-"):
            # Collect all indented text lines and join with spaces (folded style)
            base_indent = None
            block_lines = []
            while i < len(lines):
                bl = lines[i]
                bl_stripped = bl.strip()
                if not bl_stripped:
                    i += 1
                    continue
                bl_indent = len(bl) - len(bl.lstrip())
                if base_indent is None:
                    base_indent = bl_indent
                if bl_indent < base_indent:
                    break
                block_lines.append(bl_stripped)
                i += 1
            result[key] = " ".join(block_lines)
            continue

        # ── Sub-mapping or block list: key: (empty value) ─────────────────
        if val == "":
            base_indent = None
            block_lines = []  # unused here but keeps linter happy

            while i < len(lines):
                bl = lines[i]
                bl_stripped = bl.strip()
                if not bl_stripped:
                    i += 1
                    continue
                bl_indent = len(bl) - len(bl.lstrip())
                if base_indent is None:
                    base_indent = bl_indent
                if bl_indent < base_indent:
                    break  # back to parent level — stop

                # ── Sub-mapping (depth-1): key: value ─────────────────────
                nm = re.match(r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)', bl_stripped)
                if nm and not bl_stripped.startswith("- "):
                    # Parse this depth-1 sub-block
                    sub: dict = {}
                    sub_key = nm.group(1)
                    sub_val = nm.group(2).strip()
                    i += 1

                    if sub_val.startswith("["):
                        sub[sub_key] = _parse_inline_list(sub_val)
                    elif sub_val in (">", "|", ">-", "|-", ""):
                        # Depth-2: may be a block list or another sub-mapping
                        sub2: list[dict | str] | dict = []
                        sub2_dict: dict = {}
                        is_list = False
                        current_item: dict = {}

                        while i < len(lines):
                            l2 = lines[i]
                            l2s = l2.strip()
                            if not l2s:
                                i += 1
                                continue
                            l2_indent = len(l2) - len(l2.lstrip())
                            if l2_indent <= bl_indent:
                                break

                            if l2s.startswith("- "):
                                is_list = True
                                if current_item:
                                    sub2.append(current_item)        # type: ignore[arg-type]
                                    current_item = {}
                                rest = l2s[2:].strip()
                                mm = re.match(r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)', rest)
                                if mm:
                                    current_item[mm.group(1)] = _chomp(mm.group(2))
                                else:
                                    sub2.append(rest)                # type: ignore[arg-type]
                            else:
                                mm = re.match(
                                    r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)', l2s
                                )
                                if mm:
                                    if is_list and current_item is not None:
                                        # continuation key of the current list item
                                        current_item[mm.group(1)] = _chomp(mm.group(2))
                                    else:
                                        sub2_dict[mm.group(1)] = _chomp(mm.group(2))
                            i += 1

                        if current_item:
                            sub2.append(current_item)                # type: ignore[arg-type]

                        sub[sub_key] = sub2 if is_list else (sub2_dict or sub_val)
                    else:
                        sub[sub_key] = _chomp(sub_val)

                    # Merge into the parent sub dict
                    if key not in result:
                        result[key] = {}
                    if isinstance(result[key], dict):
                        result[key].update(sub)
                    continue

                # ── Block list item (depth-1): - value ────────────────────
                if bl_stripped.startswith("- "):
                    # Start collecting a block list under this key
                    lst: list = []
                    while i < len(lines):
                        item_line = lines[i]
                        item_stripped = item_line.strip()
                        if not item_stripped:
                            i += 1
                            continue
                        item_indent = len(item_line) - len(item_line.lstrip())
                        if item_indent < base_indent:
                            break
                        if not item_stripped.startswith("- "):
                            i += 1
                            continue

                        item_text = item_stripped[2:].strip()

                        # List item with sub-keys: - key: val\n  key2: val2
                        sm = re.match(r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)', item_text)
                        if sm:
                            item_dict: dict = {sm.group(1): _chomp(sm.group(2))}
                            i += 1
                            while i < len(lines):
                                nxt = lines[i]
                                nxt_stripped = nxt.strip()
                                if not nxt_stripped:
                                    i += 1
                                    continue
                                nxt_indent = len(nxt) - len(nxt.lstrip())
                                if nxt_indent <= item_indent:
                                    break
                                nm2 = re.match(
                                    r'^([A-Za-z_][A-Za-z0-9_\-]*):\s*(.*)',
                                    nxt_stripped,
                                )
                                if nm2:
                                    item_dict[nm2.group(1)] = _chomp(nm2.group(2))
                                i += 1
                            lst.append(item_dict)
                        else:
                            # Simple string list item
                            lst.append(item_text)
                            i += 1

                    result[key] = lst
                    break  # finished the block list — move to next top-level key
                else:
                    # Unexpected line inside empty-value block — skip
                    i += 1
            continue

        # ── Scalar value ──────────────────────────────────────────────────
        result[key] = _chomp(val)

    return result
