# clinicq

Appointment queue and billing for a small clinic, run from the command line.

    python -m clinicq --db clinic.json <command> ...

Commands:

    add-patient ID NAME
    patients
    book PATIENT DAY TIME
    schedule DAY
    checkin APPT TIME
    queue DAY
    next DAY
    balance PATIENT

Development (Python 3.12, standard library only):

    python -m pytest
