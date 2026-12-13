# plotshare

Allotment bookkeeping for the Elm Lane community garden: plots, members, the waiting
list and the yearly plot bill. Standard library only, Python 3.11 or later.

## Data

`plotshare --data DIR` reads three CSV files from DIR (default `data/`):

- `plots.csv`: `code,area_m2,raised,tap`. `raised` and `tap` are yes or no.
- `members.csv`: `number,name,plot,concession`. `plot` is the code of the plot the
  member holds, empty when they hold none.
- `waitlist.csv`: `member,applied,wants_raised`.

All dates in the CSV files and on the command line are written DD/MM/YYYY, the way the
committee writes them: 14/03/2025 is 14 March 2025.

A bad row stops loading with a ValueError that names the file and the line.

## The plot bill

Each member who holds a plot gets one bill per season. Its lines come in this order:

1. Rent: 0.85 per square metre.
2. Raised bed: 15.00 for a plot with raised beds.
3. Water: 24.00 for a plot with its own tap.
4. Concession: members with a concession card get 50 percent off the whole bill.
5. Anything to do with payment comes last: a bill paid more than 30 days after its due
   date gets a late fee of 10 percent of what it comes to.

Percentages round half up to whole cents, like everywhere else in plotshare
(`plotshare.money.percent_of`).

A bill is due on 1 March of its season. `annual_bill(plot, member, season, paid_on=None)`
records the payment date when it is known, and the printed bill shows it.

## The waiting list

People wait for a plot in order of application: whoever applied first is offered the
next free plot. An applicant who asked for raised beds is only offered a plot with raised
beds; anyone else can take any plot.

## Command line

    python3 -m plotshare [--data DIR] bill MEMBER --season YEAR [--paid DD/MM/YYYY]
    python3 -m plotshare [--data DIR] waitlist
    python3 -m plotshare [--data DIR] offer PLOT

`bill` prints a member's bill, `waitlist` prints the list in order with a position
number, and `offer` names who should be offered a free plot.

## Tests

    python3 -m pytest
