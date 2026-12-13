# Basemate compatibility fixtures

Small `.accdb` and `.mdb` databases with invented data, the rows and query results they should give, and a script that checks them with a reader that is not Basemate. [Basemate](https://dilshad.digital/basemate) is a Mac app by Dilshad Ahmed for databases in the Microsoft Access formats. It is not affiliated with Microsoft.

Every file here was written by Basemate 1.1's own code, on a Mac. **None of them has been opened in Microsoft Access yet.** The checklist below is for that.

## Check them

```sh
python3 check.py                                                        # with mdbtools
JACKCESS_DIR=/path/to/jackcess python3 check.py --reader jackcess       # with Jackcess, Java 17
```

Python 3 only, no packages. `mdb-export` must be on the PATH (macOS: `brew install mdbtools`; Debian: `apt install mdbtools`), or `JACKCESS_DIR` must be a source checkout of [Jackcess](https://github.com/jahlborn/jackcess). The Jackcess run also checks relationships, the SQL of saved queries, and attachments. Both work out the expected query results again in SQLite, from the expected rows. The exit status is 1 if anything differs.

## Files

| File | Format | What is in it |
|---|---|---|
| `fixtures/traders.accdb` | Access 2016 | 4 tables (65 rows), 3 enforced relationships, 9 saved queries, a form, a report, a macro |
| `fixtures/traders-2003.mdb` | Access 2002-2003 | the same, saved as `.mdb` |
| `fixtures/traders-after-edits.accdb`, `traders-2003-after-edits.mdb` | as above | the two files after records were added, changed and deleted, a table and a relationship added, and Compact & Repair |
| `fixtures/attachments.accdb` | Access 2016 | an attachment field with three files, and an empty multiple-value field |
| `fixtures/traders-password.accdb` | Access 2016, encrypted | the same data. Password: `basemate-test`. `check.py` skips it |
| `fixtures/designs-for-access/` | text | the form, report and macro as Basemate exports them for Access |
| `expected/` | CSV, text, PDF | rows, relationships, query SQL, query results, the report |

The action queries (update, append, delete, make-table) are in the files but have not been run in them.

## What was tested

14 December 2026, MacBook Pro (Mac17,6, Apple M5 Max), macOS 27.0.1 (26A434), Basemate 1.1 built from its source (commit e1f158a6), not the copy from the App Store. The app's commands and windows were driven by a test program.

- `check.py --reader jackcess`: everything matches (Jackcess 5.0.1-SNAPSHOT, commit be0a213, Java 17).
- `check.py` with mdbtools: **not run yet.**
- `traders-password.accdb`: opened with jackcess-encrypt and the right password, refused with a wrong one.

## Known limits and failures

- Basemate can't set the values of a multiple-value field. `UPDATE Documents SET Tags='urgent' WHERE DocumentID=1` reports one changed record and stores nothing.
- Forms, reports and macros made in Basemate are stored in Basemate's own hidden table. Access doesn't list them until they are exported and loaded with the module in `designs-for-access`.
- The report wizard clips long names: "Single-Origin Coffee Beans" prints as "Single-Origin Coffee". See `expected/rptStockByCategory.pdf`. The time printed at its foot is UTC, because the test program sets no time zone.
- Basemate can't write Visual Basic modules, so no file here has one.
- There is no Access 97 file: Basemate doesn't write that format.

## Round trip through Access on Windows (about 10 minutes)

Needs Windows with Access 2016 or later. Work on a copy of this folder.

1. Note the Windows version and the Access version (File ▸ Account ▸ About Access).
2. Open `traders-after-edits.accdb`. Write down any repair or error message word for word. If there is one, stop here.
3. Open each table and compare the number of records: Customers 9, Products 10, Orders 16, OrderDetails 30, Visits 1. Customer 9 must read `Çarşî Market — دهۆک`.
4. Database Tools ▸ Relationships: four lines, all enforced. In Orders, try to add a record with CustomerID 999. Access must refuse it.
5. Table Design of Customers: CustomerID is AutoNumber and the primary key, CompanyName is Short Text 60 and required.
6. Run `qselOrderTotals`, `qxtbUnitsByCountry`, and `qprmProductsOver` with 7. Order 1 totals 4.5, order 17 totals 18; the last query lists products 2, 7 and 8.
7. Add a customer named `Added in Access`, then File ▸ Info ▸ Compact & Repair Database. Close Access.
8. Press Alt+F11 in a new copy of `traders.accdb`, choose File ▸ Import File…, pick `designs-for-access/ImportIntoAccess.bas`, type `ImportIntoAccess` in the Immediate window and choose that folder. Note how many designs load. Open `frmCustomers`, then `rptStockByCategory`: the totals must be 75, 184, 26, 102, 78 and 465.
9. Open `traders-2003-after-edits.mdb`, `attachments.accdb` and `traders-password.accdb`. Note any message. Open one attachment.
10. Copy the file from step 7 back to the Mac and open it in Basemate: 10 customers, and everything in step 3 unchanged.

## Licence

The data, the expected results and the script are under the MIT licence (`LICENSE`). The `.accdb` and `.mdb` files started from the empty templates of Jackcess, copyright James Ahlborn and the Jackcess contributors, Apache License 2.0 (`LICENSE-APACHE-2.0.txt`, `NOTICE-jackcess.txt`). The names and records are invented. Microsoft, Access, Visual Basic and Windows are trademarks of the Microsoft group of companies.
