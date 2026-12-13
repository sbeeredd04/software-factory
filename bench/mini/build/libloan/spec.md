# Shelfmark: loans for a small community library

We run a volunteer library out of a village hall. Today the loans live in a paper ledger and
nobody can tell who has what or who owes what. We want a small command line tool, called
libloan, that a volunteer at the desk can use. All data lives in one file on the desk laptop.

Build the features below. Each one names the features it needs ("Needs"). Build them so that
an earlier feature keeps working exactly as described after the later ones land.

## Features

### F1. Add books to the catalogue
A volunteer adds a book by its ISBN and title, with the number of copies we own (one if not
said). The tool confirms with "added <isbn>". The same ISBN cannot be added twice, a book
needs a non-blank ISBN and title, and we must own at least one copy. Everything is kept in
the data file, so it is still there the next time the tool runs.

### F2. Register members
A volunteer registers a member with a member id and a name; the tool confirms with
"registered <member id>". Ids are unique and neither id nor name may be blank. The volunteer
can list all members, ordered by member id.

### F3. Browse the catalogue
Anyone can list the catalogue: every book with how many copies are on the shelf right now
and how many we own. The list is ordered by title, ignoring upper and lower case; books with
the same title are ordered by ISBN.
Needs: F1.

### F4. Borrow a book
A member borrows a book on a given day. A loan lasts 14 days, and the tool prints the due
date. A member cannot borrow when no copy is on the shelf, and cannot hold two copies of the
same book at once.
Needs: F1, F2.

### F5. Return a book
A member returns a book they have on loan on a given day, and that copy goes back on the
shelf. Returning a book the member does not have on loan is refused.
Needs: F4.

### F6. Loan limit
A member may have at most 3 books on loan at the same time. A returned book no longer
counts.
Needs: F4, F5.

### F7. Late fees
A book returned after its due date costs 0.25 for each day late, at most 10.00 for one loan.
Returning on the due date is free. The fee is added to the member's balance, and the return
message shows the fee. Anyone can look up a member's balance.
Needs: F5.

### F8. Fees block borrowing, and paying them off
A member who owes 5.00 or more cannot borrow anything until they pay some of it off. A
member can pay any positive amount up to what they owe; the tool shows the new balance.
Needs: F4, F7.

### F9. Holds
When every copy of a book is out, a member can place a hold on it and is told their place in
the queue. When a copy comes back, it is kept for the first member in the queue, and the
return message says who it is held for. While a copy is held, nobody else can borrow it; the
member it is held for can, and their hold ends when they borrow it. A copy kept for a hold
still counts as on the shelf in the catalogue (F3). Holds are refused when a copy is free to borrow, when the member
already has the book, or when they already hold it.
Needs: F4, F5.

### F10. Overdue report
The desk can print every loan that is past its due date on a given day, with how many days
late it is, most overdue first. Returned books are not listed; a book due today is not late.
Needs: F4, F5.

## How the desk uses it (the contract our QA tests rely on)

The tool is a Python package named "libloan". Its entry point is the function
"libloan.cli.main(argv)", which takes the argument list (without the program name), prints
its output to standard output and returns the exit code as an int. It must never call
sys.exit itself; usage mistakes return 2. "python -m libloan ..." runs the same thing.

The data file is chosen with "--db PATH", given before the command; it is created when first
written. A command that fails leaves the file untouched. Days are written YYYY-MM-DD and are
given with "--on DAY" after the command (default: today). Money is printed with two decimals,
for example "0.75" or "12.00".

| Command | Feature | Success output (one line each) |
|---|---|---|
| add-book ISBN TITLE [--copies N] | F1 | added ISBN |
| add-member ID NAME | F2 | registered ID |
| members | F2 | "ID \| NAME" per member, by id; "no members" when there are none |
| books | F3 | "ISBN \| TITLE \| ON_SHELF/OWNED" per book; "no books" when empty |
| borrow ID ISBN [--on DAY] | F4 | due DUE_DAY |
| return ID ISBN [--on DAY] | F5, F7, F9 | "returned", or "returned, fee 0.75" when a fee applies; then a second line "held for ID" when the copy is kept for a hold |
| balance ID | F7 | the balance, for example 3.25 |
| pay ID AMOUNT | F8 | balance NEW_BALANCE |
| hold ID ISBN | F9 | hold placed, position N |
| overdue [--on DAY] | F10 | "ID \| ISBN \| N days late" per loan (always "days"), most days late first, then by member id, then ISBN; "no overdue loans" when none |

The separators are a space, a vertical bar and a space. AMOUNT is a positive number with at
most two decimals, such as 2 or 2.50.

Exit codes. On success the code is 0. On failure nothing goes to standard output, a short
message goes to standard error, and the code is:
- 2: bad input. Unknown member or book, a duplicate id, a blank field, too few copies, a bad
  day or amount, a return of a book not on loan to that member, borrowing a book the member
  already has, a refused hold, paying more than is owed.
- 3: no copy is free for this member (all out, or the free ones are held for others).
- 4: the member already has 3 books on loan.
- 5: the member owes 5.00 or more.

When a borrow breaks more than one rule, the code reported is the first that applies in this
order: unknown member or book (2), already has the book (2), fees (5), loan limit (4), no free
copy (3).
