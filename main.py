"""Courier Tracking System - terminal version. Run: python main.py"""
import os
import sys
import time

import courier as c

os.system("")  # enables ANSI colours on Windows
for stream in (sys.stdout,):
    stream.reconfigure(encoding="utf-8", errors="replace")

RESET, BOLD = "\033[0m", "\033[1m"
CYAN, PINK, GREEN, YELLOW, RED = (f"\033[9{n}m" for n in (6, 5, 2, 3, 1))
COLORS = {"Booked": YELLOW, "In Transit": CYAN, "Delivered": GREEN}


def say(text, color=""):
    print(f"{color}{text}{RESET}")


def loading():
    for i in range(21):
        print(f"\r{PINK}Loading [{'#' * i:<20}] {i * 5}%{RESET}", end="", flush=True)
        time.sleep(0.04)
    print()


def show(parcels):
    if not parcels:
        say("No parcels to show.", YELLOW)
        return
    line = "-" * 78
    say(line)
    say(f"{'ID':<14}{'Receiver':<14}{'Destination':<14}{'Kg':>6}{'Charge':>10}  {'Status':<12}", BOLD)
    say(line)
    for p in parcels:
        print(f"{p['id']:<14}{p['receiver'][:12]:<14}{p['destination'][:12]:<14}"
              f"{p['weight']:>6g}{p['charge']:>10.2f}  {COLORS[p['status']]}{p['status']}{RESET}")
    say(line)


def ask_number(prompt, default=None):
    while True:
        text = input(prompt).strip()
        if not text and default is not None:
            return default
        try:
            value = float(text)
            if 0 < value < float("inf"):
                return value
        except ValueError:
            pass
        say("Enter a number greater than zero.", RED)


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        say("This cannot be empty.", RED)


def book():
    sender = ask_text("Sender name      : ")
    receiver = ask_text("Receiver name    : ")
    destination = ask_text("Destination city : ")
    weight = ask_number("Weight (kg)      : ")
    suggested = c.suggested_charge(weight)
    charge = ask_number(f"Charge (Rs) [Enter = {suggested}] : ", suggested)
    pid = c.book(sender, receiver, destination, weight, charge)
    say(f"Parcel booked. Tracking ID: {pid}", GREEN)


def update():
    pending = c.not_delivered()
    show(pending)
    if not pending:
        return
    p = c.track(input("Enter parcel ID to update: "))
    if not p:
        say("Parcel not found.", RED)
        return
    new = c.next_status(p["status"])
    if not new:
        say("Parcel is already delivered.", YELLOW)
    elif input(f"Change '{p['status']}' to '{new}'? (y/n): ").strip().lower() == "y":
        c.advance(p["id"])
        say(f"{p['id']} is now {new}.", GREEN)
    else:
        say("No change made.", YELLOW)


def track():
    p = c.track(input("Enter parcel ID: "))
    if not p:
        say("Parcel not found.", RED)
        return
    say(f"\nParcel {p['id']}", BOLD)
    print(f"From        : {p['sender']}\nTo          : {p['receiver']}, {p['destination']}")
    print(f"Weight      : {p['weight']:g} kg\nCharge      : Rs {p['charge']:.2f}")
    say(f"Status      : {p['status']}", COLORS[p["status"]])
    print(f"Booked      : {c.fmt(p['booked_at'])}\nIn Transit  : {c.fmt(p['transit_at'])}")
    print(f"Delivered   : {c.fmt(p['delivered_at'])}")
    print(f"{'Delivery time' if p['delivered_at'] else 'Time elapsed'} : {c.duration(p)}")


def pending():
    show(c.not_delivered())


def delivery_times():
    parcels = c.all_parcels()
    if not parcels:
        say("No parcels to show.", YELLOW)
    for p in parcels:
        took = c.duration(p) if p["delivered_at"] else f"Pending ({c.duration(p)} so far)"
        say(f"\n{p['id']}  [{p['status']}]", COLORS[p["status"]])
        print(f"  Booked        : {c.fmt(p['booked_at'])}")
        print(f"  Delivered     : {c.fmt(p['delivered_at'])}")
        print(f"  Delivery time : {took}")


MENU = [("Book a parcel", book), ("Update status", update), ("Track a parcel", track),
        ("List undelivered parcels", pending), ("Show delivery times", delivery_times)]


def main():
    loading()
    while True:
        say("\n" + "=" * 40, CYAN)
        say("        COURIER TRACKING SYSTEM", BOLD + PINK)
        say("=" * 40, CYAN)
        for n, (name, _) in enumerate(MENU, 1):
            print(f"  {n}. {name}")
        print("  0. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "0":
            break
        if choice in [str(n) for n in range(1, len(MENU) + 1)]:
            print()
            MENU[int(choice) - 1][1]()
        else:
            say("Invalid option.", RED)
    say("Goodbye!", GREEN)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        say("\nGoodbye!", GREEN)
