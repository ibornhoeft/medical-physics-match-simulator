"""
rol_list_widget.py

Reusable, instant-reordering Rank Order List (ROL) component with single-line tier pills,
compact buttons, 1-click rank jumping, Send-to-Top, Up/Down nudges, and Add/Remove controls.
"""

import streamlit as st
from src.data.program_loader import load_programs
from src.data.program_repository import get_program_name


def get_tier_label(rank_idx: int, t1: int, t2: int) -> str:
    return "Tier 1" if rank_idx <= t1 else ("Tier 2" if rank_idx <= t2 else "Safety")


def inject_compact_rol_css() -> None:
    st.markdown(
        """<style>
        div[data-testid="stHorizontalBlock"] button[kind="secondary"] {
            padding: 0.1rem 0.2rem !important;
            min-height: 1.75rem !important;
            font-size: 0.85rem !important;
        }
        .rol-tier-pill { white-space: nowrap; font-size: 0.85rem; }
        </style>""",
        unsafe_allow_html=True,
    )


def render_rol_column(
    *,
    key_prefix: str,
    ranking: list[int],
    t1: int,
    t2: int,
    outcomes: dict[int, str],
    allowed_ids: set[int] | None,
    on_update,
) -> None:
    match_2027 = load_programs(year=2027, match_only=True)
    avail = sorted(
        [p.program_id for p in match_2027.values() if p.program_id not in ranking and (allowed_ids is None or p.program_id in allowed_ids)],
        key=get_program_name,
    )
    a1, a2 = st.columns([3.4, 1.3])
    add_pid = a1.selectbox("Add Program", options=avail, format_func=get_program_name, label_visibility="collapsed", key=f"{key_prefix}_add_sel")
    if a2.button("+ Add", width="stretch", key=f"{key_prefix}_add_btn") and add_pid is not None:
        on_update(ranking + [int(add_pid)])

    if ranking:
        j1, j2, j3 = st.columns([2.8, 1.1, 1.1])
        move_pid = j1.selectbox("Jump Program", options=ranking, format_func=lambda p: f"#{ranking.index(p)+1} {get_program_name(p)}", label_visibility="collapsed", key=f"{key_prefix}_jmp_sel")
        target_pos = int(j2.number_input("To Rank", 1, len(ranking), 1, step=1, label_visibility="collapsed", key=f"{key_prefix}_jmp_pos"))
        if j3.button("Move", width="stretch", key=f"{key_prefix}_jmp_btn") and move_pid in ranking:
            new_list = [p for p in ranking if p != move_pid]
            new_list.insert(target_pos - 1, move_pid)
            on_update(new_list)

    for idx, pid in enumerate(ranking):
        tier = get_tier_label(idx + 1, t1, t2)
        status = outcomes.get(pid, "Pending")
        dot = "🟢" if status == "Invited" else ("🔴" if status in ("Rejected", "Rejected Outright", "Ghosted") else "")
        c_rk, c_nm, c_top, c_up, c_dn, c_rm = st.columns([1.65, 3.55, 0.7, 0.7, 0.7, 0.7])
        c_rk.markdown(f"<span class='rol-tier-pill'><b>{idx + 1}</b> <code>{tier}</code></span>", unsafe_allow_html=True)
        c_nm.write(f"{dot} {get_program_name(pid)}".strip())
        if c_top.button("⤒", key=f"{key_prefix}_top_{pid}", help="Move to #1", disabled=idx == 0, width="stretch"):
            on_update([pid] + [p for p in ranking if p != pid])
        if c_up.button("↑", key=f"{key_prefix}_up_{pid}", help="Move up", disabled=idx == 0, width="stretch"):
            nxt = list(ranking)
            nxt[idx - 1], nxt[idx] = nxt[idx], nxt[idx - 1]
            on_update(nxt)
        if c_dn.button("↓", key=f"{key_prefix}_dn_{pid}", help="Move down", disabled=idx == len(ranking) - 1, width="stretch"):
            nxt = list(ranking)
            nxt[idx], nxt[idx + 1] = nxt[idx + 1], nxt[idx]
            on_update(nxt)
        if c_rm.button("✕", key=f"{key_prefix}_rm_{pid}", help="Remove", width="stretch"):
            on_update([p for p in ranking if p != pid])