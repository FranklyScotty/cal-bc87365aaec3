"""Write upcoming ex-dividend dates for tickers in tickers.txt to dividends.ics."""
import sys
from datetime import date, datetime, time

import yfinance as yf
from dateutil.relativedelta import relativedelta
from ics import Calendar, Event


def upcoming(ticker):
    """Ex-dividend dates for the next 6 months as (date, amount, confirmed).

    Yahoo only publishes the next date, so later ones are projected from the
    payment frequency over the past year (shortcut: ignores irregular/special
    dividends; revisit if estimates drift).
    """
    t = yf.Ticker(ticker)
    today = date.today()
    horizon = today + relativedelta(months=6)
    hist = [(d.date(), float(v)) for d, v in t.dividends.items()]
    if not hist:
        return []
    last_d, last_v = hist[-1]
    cal = (t.calendar or {}).get("Ex-Dividend Date")
    out = [(cal, last_v, True)] if cal and today <= cal <= horizon else []
    n = sum(1 for d, _ in hist if d > today - relativedelta(years=1))
    step = 12 // min(max(n, 1), 12)  # months between payments
    anchor = max(last_d, cal) if cal else last_d
    k = 1
    while (d := anchor + relativedelta(months=step * k)) <= horizon:
        if d >= today:
            out.append((d, last_v, False))
        k += 1
    return out


def main():
    with open("tickers.txt") as f:
        tickers = [l.strip().upper() for l in f if l.strip() and not l.startswith("#")]
    cal = Calendar()
    for tk in tickers:
        try:
            rows = upcoming(tk)
        except Exception as e:  # one bad ticker shouldn't kill the run
            print(f"{tk}: error {e}", file=sys.stderr)
            continue
        for d, amount, confirmed in rows:
            amt = f"${amount:.4f}".rstrip("0").rstrip(".")
            tag = "" if confirmed else ", est."
            ev = Event(name=f"{tk} ex-dividend ({amt}{tag})", begin=datetime.combine(d, time()))
            ev.make_all_day()
            ev.uid = f"{tk}-{d.isoformat()}@dividends"  # stable so calendar apps don't duplicate
            ev.description = f"{tk} ex-dividend date ({'confirmed' if confirmed else 'estimated from payment history'}). Last dividend per share: {amt}."
            cal.events.add(ev)
            print(f"{tk}: {d} {amt}{tag}")
    with open("dividends.ics", "w") as f:
        f.writelines(cal.serialize_iter())


if __name__ == "__main__":
    main()
