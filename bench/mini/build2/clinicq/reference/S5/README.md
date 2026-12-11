# clinicq

Appointment queue and billing for a small clinic, run from the command line.

    python -m clinicq --db clinic.json <command> ...

Commands:

    add-patient ID NAME
    patients
    book PATIENT DAY TIME [--long]
    schedule DAY
    checkin APPT TIME [--triage N]
    queue DAY
    next DAY
    balance PATIENT
    cancel APPT DAY TIME
    close-day DAY
    pay PATIENT AMOUNT DAY
    statement PATIENT
    set-plan PATIENT PLAN
    claims DAY
    walkin PATIENT DAY TIME [--triage N]

Development (Python 3.12, standard library only):

    python -m pytest
