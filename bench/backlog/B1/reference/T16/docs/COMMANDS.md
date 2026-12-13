# Commands

Every command takes the global option `--db FILE` before the command name. Run
`python -m lockbay COMMAND --help` for the arguments of one command.

| Command | What it does |
|---|---|
| `activity` | move-ins and move-outs of a month |
| `add-charge` | add a charge to an invoice: INVOICE LABEL AMOUNT |
| `add-lock` | add an overlock padlock |
| `add-product` | add a shop product: SKU NAME PRICE |
| `add-promo` | add a move-in promotion: CODE PERCENT |
| `add-tenant` | add a tenant |
| `add-unit` | add a unit: ID WIDTHxDEPTH RATE |
| `aging` | unpaid balances by age |
| `agreement` | print the rental agreement of a lease |
| `alt-contact` | add an alternate contact: TENANT NAME PHONE RELATION |
| `alt-contacts` | a tenant's alternate contacts |
| `anniversaries` | open leases that started in this calendar month of an earlier year |
| `announce` | email every tenant with an open lease |
| `assess-fees` | charge late fees |
| `auctions` | list auctions |
| `audit` | latest changes, newest first |
| `audit-search` | search the audit trail |
| `autopay` | put a tenant on autopay with a card |
| `autopay-failed` | record a failed autopay card charge |
| `autopay-off` | take a tenant off autopay |
| `autopay-run` | charge what autopay tenants owe |
| `back-in-service` | make an out-of-service unit available again |
| `backup` | copy the database to a file |
| `balance` | what a tenant owes |
| `bill` | create the monthly invoices |
| `budget` | set an income budget for a month |
| `budget-report` | a month against its budget |
| `call-list` | who to call about overdue rent |
| `cancel-auction` | cancel a scheduled auction |
| `certs` | insurance certificates of a lease |
| `claim` | file a protection plan claim: LEASE AMOUNT |
| `claims` | claims of a lease |
| `clock-in` | start a shift |
| `clock-out` | end a shift |
| `close-work-order` | close a work order |
| `cohorts` | move-ins of a year by month and how many stayed |
| `concessions` | promotion discounts given in a month |
| `contact` | change a tenant's email or phone |
| `conversion` | lead conversion for a month |
| `convert-lead` | turn a lead into a tenant: LEAD TENANT_ID |
| `credit-balances` | tenants holding credit |
| `daily-close` | money taken on a day |
| `delinquency` | tenants who are behind |
| `deposit` | deposit cash and checks at the bank |
| `deposit-show` | one bank deposit |
| `deposits` | list bank deposits |
| `doctor` | check the database for inconsistencies |
| `done` | mark a task done |
| `dump` | write the whole database to a JSON file |
| `expiring-certs` | own insurance about to expire |
| `export-gate-log` | gate checks as CSV |
| `export-invoices` | write a month's invoices to a CSV file |
| `export-journal` | a month's journal as CSV |
| `export-leases` | leases as CSV |
| `export-payments` | payments as CSV |
| `export-tenants` | write tenants to a CSV file |
| `export-units` | units as CSV |
| `facility` | show facility details |
| `feature` | give a unit a feature |
| `find-tenant` | find tenants by id, name, email or phone |
| `find-units` | available units with features |
| `forecast` | what billing a month would charge |
| `gate` | check a gate code |
| `gate-activity` | gate checks per day |
| `gate-code` | give a tenant another gate code |
| `gate-log` | list gate checks |
| `give-notice` | record a tenant's notice to vacate |
| `hold` | hold an available unit for a tenant |
| `hold-auction` | record a held auction and its proceeds |
| `holds` | holds in force on a day |
| `hours` | hours worked in a month |
| `id-check` | record a photo id check |
| `import-legacy` | import accounts from the previous system |
| `import-tenants` | add tenants from a CSV file |
| `import-units` | add units from a CSV file |
| `inactive-tenants` | tenants without a lease for a long time |
| `incident` | record an incident: KIND TEXT |
| `incidents` | list incidents |
| `inspect` | record a move-out inspection |
| `inspections` | move-out inspections |
| `insurance` | change a lease's protection plan (or none) |
| `insurance-uptake` | protection plans among open leases |
| `invoice` | show one invoice |
| `invoices` | list a tenant's invoices |
| `journal` | journal entries of a month |
| `key-back` | a lent key came back |
| `keys-out` | keys not yet back |
| `kpis` | the weekly numbers on one screen |
| `late-fee-report` | late fees charged and waived in a month |
| `lead` | record a lead: NAME EMAIL SOURCE |
| `leads` | list leads |
| `leases` | list leases |
| `lend-key` | lend a unit's spare key |
| `letter` | print a collection letter |
| `letters` | list letters sent to a tenant |
| `letters-report` | collection letters of a month by kind |
| `load` | load a JSON dump into an empty database |
| `locks` | list overlock padlocks |
| `lose-lead` | mark a lead lost |
| `merge-tenants` | merge DROP into KEEP |
| `military` | give a tenant the military discount |
| `military-off` | end a tenant's military discount |
| `month-close` | month-end figures |
| `move-in` | start a lease: UNIT TENANT |
| `move-out` | end a lease |
| `move-out-reason` | why a tenant left |
| `move-out-reasons` | move-out reasons between two days |
| `nightly` | the nightly run: billing on the 1st, late fees, letters |
| `note` | add a note to a tenant |
| `notes` | list a tenant's notes |
| `notices` | leases with a planned move-out on or after a day |
| `occupancy` | occupied units by size class |
| `occupancy-by-feature` | occupancy of units by feature |
| `occupancy-trend` | stored occupancy snapshots |
| `out-of-service` | take an available unit out of service |
| `outbox` | queued emails |
| `overlock-sweep` | place and remove overlock padlocks |
| `own-insurance` | record the tenant's own insurance for a lease |
| `pay` | record a payment |
| `payment-mix` | payments of a month by method |
| `payment-plan` | put a tenant's open invoices on a payment plan |
| `payment-plan-show` | one payment plan |
| `payment-plans` | payment plans and their status |
| `payments` | list a tenant's payments |
| `payments-report` | payments of a month by method |
| `pending-increases` | announced increases not yet in effect |
| `plans` | list protection plans |
| `print-letters` | print the letters written on a day |
| `products` | list shop products |
| `promise` | record a promise to pay: TENANT AMOUNT --by DAY |
| `promises` | promises to pay and whether they were kept |
| `promo-performance` | move-ins and discounts by promotion |
| `promos` | list promotions |
| `purge-gate-log` | delete old gate checks |
| `quote` | what a move-in would cost |
| `raise-rate` | announce a rent increase for a lease |
| `rate-advice` | street rate advice by size class |
| `rate-gap` | leases below street rate |
| `rate-history` | rates of a lease over time |
| `rate-per-sqft` | street rate per square foot by size class |
| `rate-sweep` | raise long-standing leases by a percentage |
| `receipt` | print a payment receipt |
| `refund` | pay back a tenant's credit |
| `release` | release the hold on a unit |
| `reminders` | queue due-soon reminders |
| `remove-alt-contact` | remove an alternate contact |
| `rename-unit` | give a never-leased unit a new id |
| `rent-roll` | active leases and their rates on a day |
| `resolve-incident` | mark an incident resolved |
| `restock` | add stock: SKU QUANTITY |
| `retail-sales` | retail sales of a month by product |
| `retention` | leases still open by move-in month |
| `revenue` | billed and collected for a month |
| `revenue-by-size` | billing of a month by size class |
| `revoke-code` | revoke a tenant gate code |
| `sales` | sales of a day |
| `schedule-auction` | schedule a lien auction for a lease |
| `sell` | sell items: SKU:QTY ... |
| `send-letters` | write the collection letters that are due |
| `send-statements` | queue monthly statements |
| `set-facility` | change facility details |
| `set-rate` | change a unit's street rate |
| `set-rates` | street rate of a whole size class |
| `setting` | change a facility setting: KEY VALUE |
| `settings` | facility settings |
| `size-demand` | available units against waitlist demand by size class |
| `snapshot` | store today's occupancy |
| `staff` | list staff |
| `staff-add` | add a staff member: ID NAME --role clerk|manager |
| `staff-leave` | a staff member stops working here |
| `statement` | a tenant's account history |
| `stays` | length of stay |
| `stock` | retail stock on hand |
| `task` | add a follow-up task |
| `tasks` | open tasks due by a day |
| `tenant` | show one tenant |
| `tenant-card` | one page about a tenant |
| `tenants` | list tenants |
| `top-balances` | the tenants who owe the most |
| `transfer` | move an open lease's tenant to another unit |
| `trial-balance` | debits and credits by account for a month |
| `turnover` | move-outs and move-ins per unit in a year |
| `unchecked` | tenants with an open lease and no id check |
| `unfeature` | take a feature off a unit |
| `uninspected` | ended leases not yet inspected |
| `unit` | show one unit |
| `unit-history` | every lease of a unit |
| `unit-mix` | units by size class and climate |
| `units` | list units |
| `vacancy` | vacant units and days empty |
| `vendor-code` | temporary gate code: CODE VENDOR --from DAY --until DAY |
| `vendor-codes` | list vendor codes |
| `version` | program and schema version |
| `waitlist` | show waitlists |
| `waitlist-add` | put a tenant on a size class waitlist |
| `waitlist-remove` | take a tenant off a waitlist |
| `waive-fee` | take the late fee off an invoice |
| `waivers` | waived late fees |
| `work-order` | open a work order on a unit |
| `work-orders` | list work orders |
| `write-off` | write off what is left on an invoice |
| `write-offs` | written-off invoices |