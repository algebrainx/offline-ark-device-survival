"""Battery and solar budget for an off-grid device."""


def estimate(battery_wh, load_w, panel_w=0.0, sun_hours=0.0, usable=0.8, panel_eff=0.7, duty=1.0):
    """Return a dict with runtime on battery and the daily energy balance.

    battery_wh : nominal battery capacity in Wh (3.7 V * Ah)
    load_w     : average power draw while running, in W
    panel_w    : solar panel peak power in W
    sun_hours  : full-sun hours per day (about 1 in German winter, 4-5 in summer)
    usable     : usable fraction of the battery (reserve for safe shutdown)
    panel_eff  : real-world panel efficiency (angle, charge controller, cables)
    duty       : fraction of the day the device is active (1.0 = always on)
    """
    if min(battery_wh, load_w) <= 0:
        raise ValueError("battery_wh and load_w must be positive")
    if not 0 < usable <= 1 or not 0 < duty <= 1:
        raise ValueError("usable and duty must be in (0, 1]")
    avg_w = load_w * duty
    usable_wh = battery_wh * usable
    hours_battery = usable_wh / avg_w
    day_use = avg_w * 24
    day_solar = max(panel_w, 0) * max(sun_hours, 0) * panel_eff
    balance = day_solar - day_use
    if balance >= 0:
        autonomy_days = None  # sustainable
    else:
        autonomy_days = usable_wh / -balance
    return {
        "usable_wh": round(usable_wh, 1),
        "hours_on_battery": round(hours_battery, 1),
        "day_use_wh": round(day_use, 1),
        "day_solar_wh": round(day_solar, 1),
        "day_balance_wh": round(balance, 1),
        "sustainable": balance >= 0,
        "autonomy_days": None if autonomy_days is None else round(autonomy_days, 1),
    }
