from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo
from typing import Optional, Dict, Any, List

DAY_KEYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def _parse_time_str(t_str: str) -> Optional[dtime]:
    """Parse time string like '09:00', '9:00', '19:30', '14:00' to dtime."""
    if not t_str or not isinstance(t_str, str):
        return None
    try:
        parts = t_str.strip().split(":")
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        return dtime(h, m)
    except Exception:
        return None

def _fmt_time(t: dtime) -> str:
    """Format dtime to natural string like 9 AM, 2:30 PM, 7 PM."""
    h = t.hour % 12 or 12
    ampm = "AM" if t.hour < 12 else "PM"
    if t.minute == 0:
        return f"{h} {ampm}"
    return f"{h}:{t.minute:02d} {ampm}"

def compute_live_clinic_state_from_settings(
    settings: Dict[str, Any],
    now: Optional[datetime] = None
) -> str:
    if now is None:
        now = datetime.now(ZoneInfo("Asia/Kolkata"))

    current_day_idx = now.weekday()
    current_day_name = DAY_NAMES[current_day_idx]
    current_date_str = now.strftime("%B %d, %Y")
    current_time_str = now.strftime("%I:%M %p")
    now_time = now.time()

    doctor_name = settings.get("doctor_name", "Doctor Anand").strip()
    # Extract short surname or title if needed
    doc_display = "Doctor Anand" if "Anand" in doctor_name else doctor_name

    branches = settings.get("branches", [])
    appt_cfg = settings.get("appointment_config", {})
    schedules = appt_cfg.get("schedule", {}) if isinstance(appt_cfg, dict) else {}

    # Parse branch schedules into {branch_name: {day_idx: [(start_dt, end_dt)]}}
    parsed_schedules = {}
    for b in branches:
        b_id = b.get("id")
        b_name = b.get("name", "Clinic").strip()
        b_sched = schedules.get(b_id, {})
        day_map = {}
        for idx, day_k in enumerate(DAY_KEYS):
            slots = b_sched.get(day_k, [])
            valid_slots = []
            if isinstance(slots, list):
                for s in slots:
                    if isinstance(s, dict):
                        st = _parse_time_str(s.get("start", ""))
                        et = _parse_time_str(s.get("end", ""))
                        if st and et and st < et:
                            valid_slots.append((st, et))
            day_map[idx] = valid_slots
        parsed_schedules[b_name] = day_map

    # 1. Check open status right now across all branches
    open_now_branches = []
    upcoming_today_branches = []
    closed_today_branches = []

    for b_name, day_map in parsed_schedules.items():
        slots = day_map.get(current_day_idx, [])
        for start, end in slots:
            if start <= now_time < end:
                open_now_branches.append((b_name, start, end))
            elif now_time < start:
                upcoming_today_branches.append((b_name, start, end))
            else:
                closed_today_branches.append((b_name, start, end))

    # 2. Determine current status & default direct answer
    if open_now_branches:
        status_line = "OPEN NOW (" + "; ".join(f"{b} until {_fmt_time(end)}" for b, _, end in open_now_branches) + ")"
        b_name, _, end_t = open_now_branches[0]
        immediate_answer = f"{doc_display} is available right now today at {b_name} until {_fmt_time(end_t)}."
    elif upcoming_today_branches:
        b_name, start_t, end_t = upcoming_today_branches[0]
        status_line = f"OPENS TODAY at {_fmt_time(start_t)} ({b_name})"
        immediate_answer = f"{doc_display} will be available today at {b_name} from {_fmt_time(start_t)} to {_fmt_time(end_t)}."
    else:
        # Find next open slot across all future days
        next_slot_info = None
        for days_ahead in range(1, 8):
            next_day_idx = (current_day_idx + days_ahead) % 7
            next_day_name = DAY_NAMES[next_day_idx]
            for b_name, day_map in parsed_schedules.items():
                slots = day_map.get(next_day_idx, [])
                if slots:
                    start_t, end_t = slots[0]
                    next_slot_info = (next_day_name, days_ahead, b_name, start_t, end_t)
                    break
            if next_slot_info:
                break

        if closed_today_branches:
            latest_end = max(end for _, _, end in closed_today_branches)
            status_line = f"CLOSED FOR TODAY (Closed at {_fmt_time(latest_end)})"
        else:
            status_line = f"CLOSED TODAY ({current_day_name})"

        if next_slot_info:
            n_day, days_ahead, n_branch, n_start, n_end = next_slot_info
            day_ref = "tomorrow" if days_ahead == 1 else f"this coming {n_day}"
            immediate_answer = f"The clinic is currently closed. {doc_display} will next be available {day_ref} ({n_day}) from {_fmt_time(n_start)} to {_fmt_time(n_end)} at {n_branch}."
        else:
            immediate_answer = "The clinic is currently closed. Please contact our reception desk."

    # 3. Tomorrow calculation
    tomorrow_idx = (current_day_idx + 1) % 7
    tomorrow_name = DAY_NAMES[tomorrow_idx]
    tomorrow_open = []
    for b_name, day_map in parsed_schedules.items():
        slots = day_map.get(tomorrow_idx, [])
        if slots:
            slot_str = " & ".join(f"{_fmt_time(s)} to {_fmt_time(e)}" for s, e in slots)
            tomorrow_open.append(f"{b_name}: {slot_str}")
    tomorrow_summary = "; ".join(tomorrow_open) if tomorrow_open else "Closed all day"

    # 4. Day-specific schedule list
    day_ref_lines = []
    for d_idx, d_name in enumerate(DAY_NAMES):
        day_branch_parts = []
        for b_name, day_map in parsed_schedules.items():
            slots = day_map.get(d_idx, [])
            if slots:
                slot_str = " & ".join(f"{_fmt_time(s)} to {_fmt_time(e)}" for s, e in slots)
                day_branch_parts.append(f"{b_name} ({slot_str})")
        if day_branch_parts:
            day_ref_lines.append(f"  * {d_name}: " + " & ".join(day_branch_parts))
        else:
            day_ref_lines.append(f"  * {d_name}: Closed all day")

    day_ref_str = "\n".join(day_ref_lines)

    return f"""## LIVE CLINIC STATUS & DOCTOR AVAILABILITY (IST)
- Live Timestamp: {current_day_name}, {current_date_str} at {current_time_str} IST
- Current Operating Status: {status_line}
- DIRECT SPOKEN ANSWER FOR AVAILABILITY / APPOINTMENT QUERIES: "{immediate_answer}"
- Tomorrow's Availability ({tomorrow_name}): {tomorrow_summary}
- Day-Specific Reference (Use ONLY when caller explicitly asks about a specific day or branch):
{day_ref_str}"""

if __name__ == "__main__":
    sample_ui_payload = {
        "clinic_name": "Aakruti Aesthetics & Plastic Surgery Clinic",
        "doctor_name": "Doctor Kaushal Priya Anand",
        "branches": [
            {"id": "durgapur", "name": "Durgapur Clinic", "address": "City Centre, Durgapur"},
            {"id": "burdwan", "name": "Burdwan Clinic", "address": "Power House Para, Burdwan"}
        ],
        "appointment_config": {
            "enabled": True,
            "allow_booking": False,
            "schedule": {
                "durgapur": {
                    "monday": [{"start": "09:00", "end": "19:00"}],
                    "tuesday": [{"start": "09:00", "end": "19:00"}],
                    "wednesday": [{"start": "09:00", "end": "19:00"}],
                    "thursday": [{"start": "09:00", "end": "19:00"}],
                    "friday": [{"start": "09:00", "end": "19:00"}],
                    "saturday": [],
                    "sunday": []
                },
                "burdwan": {
                    "monday": [],
                    "tuesday": [],
                    "wednesday": [],
                    "thursday": [{"start": "14:00", "end": "18:00"}],
                    "friday": [{"start": "09:00", "end": "19:00"}],
                    "saturday": [{"start": "11:00", "end": "15:00"}],
                    "sunday": []
                }
            }
        }
    }
    tz = ZoneInfo("Asia/Kolkata")
    # Test Thursday 3 PM
    res = compute_live_clinic_state_from_settings(sample_ui_payload, datetime(2026, 10, 8, 15, 0, tzinfo=tz))
    print("=== DYNAMIC BLOCK FROM UI PAYLOAD (Thursday 3 PM) ===")
    print(res)
