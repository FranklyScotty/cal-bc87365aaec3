"""Write upcoming ex-dividend dates for tickers in tickers.txt to dividends.ics."""
import sys
from datetime import date, datetime, time

import yfinance as yf
from ics import Calendar, Event


def next_ex_div(ticker):
    t = yf.Ticker(ticker)
    d = (t.calendar or {}).get("Ex-Dividend Date")
    if not d or d < date.today():
        return None
    amount = t.info.get("lastDividendValue")
    return d, amount


def main():
    with open("tickers.txt") as f:
        tickers = [l.strip().upper() for l in f if l.strip() and not l.startswith("#")]
    cal = Calendar()
    for tk in tickers:
        try:
            res = next_ex_div(tk)
        except Exception as e:  # one bad ticker shouldn't kill the run
            print(f"{tk}: error {e}", file=sys.stderr)
            continue
        if not res:
            print(f"{tk}: no upcoming ex-dividend date")
            continue
        d, amount = res
        amt = f"${amount:.4f}".rstrip("0").rstrip(".") if amount else "amount unknown"
        ev = Event(name=f"{tk} ex-dividend ({amt})", begin=datetime.combine(d, time()))
        ev.make_all_day()
        ev.uid = f"{tk}-{d.isoformat()}@dividends"  # stable so calendar apps don't duplicate
        ev.description = f"{tk} ex-dividend date. Last dividend per share: {amt}."
        cal.events.add(ev)
        print(f"{tk}: {d} {amt}")
    with open("dividends.ics", "w") as f:
        f.writelines(cal.serialize_iter())


if __name__ == "__main__":
    main()
