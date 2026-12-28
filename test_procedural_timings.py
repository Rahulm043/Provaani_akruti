from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo
from typing import Optional, Dict, Any, List

CLINIC_SCHEDULES = {
    "Durgapur Clinic": {
        0: [(dtime(9, 0), dtime(19, 0))],   # Mon: 9 AM - 7 PM
        1: [(dtime(9, 0), dtime(19, 0))],   # Tue: 9 AM - 7 PM
        2: [(dtime(9, 0), dtime(19, 0))],   # Wed: 9 AM - 7 PM
        3: [(dtime(9, 0), dtime(19, 0))],   # Thu: 9 AM - 7 PM
        4: [(dtime(9, 0), dtime(19, 0))],   # Fri: 9 AM - 7 PM
        5: [],                               # Sat: Closed
        6: [],                               # Sun: Closed
    },
    "Burdwan Clinic": {
        0: [],                               # Mon: Closed
        1: [],                               # Tue: Closed
        2: [],                               # Wed: Closed
        3: [(dtime(14, 0), dtime(18, 0))],  # Thu: 2 PM - 6 PM
        4: [(dtime(9, 0), dtime(19, 0))],   # Fri: 9 AM - 7 PM
        5: [(dtime(11, 0), dtime(15, 0))],  # Sat: 11 AM - 3 PM
        6: [],                               # Sun: Closed
    }
}

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def _fmt_time(t: dtime) -> str:
    h = t.hour % 12 or 12
    ampm = "AM" if t.hour < 12 else "PM"
    if t.minute == 0:
        return f"{h} {ampm}"
    return f"{h}:{t.minute:02d} {ampm}"

def compute_live_clinic_state_block(now: Optional[datetime] = None) -> str:
    if now is None:
        now = datetime.now(ZoneInfo("Asia/Kolkata"))

    current_day_idx = now.weekday()
    current_day_name = DAY_NAMES[current_day_idx]
    current_date_str = now.strftime("%B %d, %Y")
    current_time_str = now.strftime("%I:%M %p")
    now_time = now.time()

    # 1. Check open status right now across branches
    open_now_branches = []
    upcoming_today_branches = []
    closed_today_branches = []

    for branch, sched in CLINIC_SCHEDULES.items():
        slots = sched.get(current_day_idx, [])
        if not slots:
            continue
        for start, end in slots:
            if start <= now_time < end:
                open_now_branches.append((branch, start, end))
            elif now_time < start:
                upcoming_today_branches.append((branch, start, end))
            else:
                closed_today_branches.append((branch, start, end))

    # 2. Determine current status & default answer
    if open_now_branches:
        status_line = "OPEN NOW (" + "; ".join(f"{b} until {_fmt_time(end)}" for b, _, end in open_now_branches) + ")"
        b_name, _, end_t = open_now_branches[0]
        immediate_answer = f"Doctor Anand is available right now today at {b_name} until {_fmt_time(end_t)}."
    elif upcoming_today_branches:
        b_name, start_t, end_t = upcoming_today_branches[0]
        status_line = f"OPENS TODAY at {_fmt_time(start_t)} ({b_name})"
        immediate_answer = f"Doctor Anand will be available today at {b_name} from {_fmt_time(start_t)} to {_fmt_time(end_t)}."
    else:
        # Find next open slot across all future days
        next_slot_info = None
        for days_ahead in range(1, 8):
            next_day_idx = (current_day_idx + days_ahead) % 7
            next_day_name = DAY_NAMES[next_day_idx]
            for branch, sched in CLINIC_SCHEDULES.items():
                slots = sched.get(next_day_idx, [])
                if slots:
                    start_t, end_t = slots[0]
                    next_slot_info = (next_day_name, days_ahead, branch, start_t, end_t)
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
            immediate_answer = f"The clinic is currently closed. Doctor Anand will next be available {day_ref} ({n_day}) from {_fmt_time(n_start)} to {_fmt_time(n_end)} at {n_branch}."
        else:
            immediate_answer = "The clinic is currently closed. Please call our reception during regular hours."

    # 3. Compute tomorrow's hours
    tomorrow_idx = (current_day_idx + 1) % 7
    tomorrow_name = DAY_NAMES[tomorrow_idx]
    tomorrow_open = []
    for branch, sched in CLINIC_SCHEDULES.items():
        slots = sched.get(tomorrow_idx, [])
        if slots:
            slot_str = " & ".join(f"{_fmt_time(s)} to {_fmt_time(e)}" for s, e in slots)
            tomorrow_open.append(f"{branch}: {slot_str}")
    tomorrow_summary = "; ".join(tomorrow_open) if tomorrow_open else "Closed all day"

    # 4. Build clean markdown block
    block = f"""## LIVE CLINIC STATUS & DOCTOR AVAILABILITY (IST)
- Live Timestamp: {current_day_name}, {current_date_str} at {current_time_str} IST
- Current Operating Status: {status_line}
- DIRECT ANSWER FOR GENERAL AVAILABILITY / APPOINTMENT QUERIES:
  "{immediate_answer}"
- Tomorrow's Availability ({tomorrow_name}): {tomorrow_summary}
- Day-Specific Reference (Use ONLY when caller asks about a specific day or branch):
  • Monday to Wednesday: Durgapur Clinic (9 AM to 7 PM)
  • Thursday: Durgapur Clinic (9 AM to 7 PM) & Burdwan Clinic (2 PM to 6 PM)
  • Friday: Durgapur Clinic (9 AM to 7 PM) & Burdwan Clinic (9 AM to 7 PM)
  • Saturday: Burdwan Clinic (11 AM to 3 PM | Durgapur Closed)
  • Sunday: Closed all day"""

    return block

if __name__ == "__main__":
    tz = ZoneInfo("Asia/Kolkata")
    # Test cases:
    # 1. Monday 2:00 PM (Open)
    dt1 = datetime(2026, 10, 5, 14, 0, tzinfo=tz) # Monday
    print("=== TEST 1: Monday 2 PM ===")
    print(compute_live_clinic_state_block(dt1))
    print("\n")

    # 2. Monday 8:00 PM (After hours)
    dt2 = datetime(2026, 10, 5, 20, 0, tzinfo=tz) # Monday
    print("=== TEST 2: Monday 8 PM ===")
    print(compute_live_clinic_state_block(dt2))
    print("\n")

    # 3. Thursday 3:00 PM (Both open)
    dt3 = datetime(2026, 10, 8, 15, 0, tzinfo=tz) # Thursday
    print("=== TEST 3: Thursday 3 PM ===")
    print(compute_live_clinic_state_block(dt3))
    print("\n")

    # 4. Saturday 12:00 PM (Burdwan open, Durgapur closed)
    dt4 = datetime(2026, 10, 10, 12, 0, tzinfo=tz) # Saturday
    print("=== TEST 4: Saturday 12 PM ===")
    print(compute_live_clinic_state_block(dt4))
    print("\n")

    # 5. Sunday 11:00 AM (Closed)
    dt5 = datetime(2026, 10, 11, 11, 0, tzinfo=tz) # Sunday
    print("=== TEST 5: Sunday 11 AM ===")
    print(compute_live_clinic_state_block(dt5))
