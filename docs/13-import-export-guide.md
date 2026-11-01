# 13. Import and Export Guide

QA Dashboard can import test cases from spreadsheets and JSON, export data at
nine levels, and apply bulk updates to selected records.

> **Before any import, export or bulk operation:** back up the database and the
> filestore. Imports create records; bulk operations change many records at once.

## 13.1 Overview

| Tool | Purpose | Where |
|---|---|---|
| Import Test Cases | Create or update test cases from CSV, TSV, XLSX or JSON | Test Cases list → **Action → Import Test Cases** |
| Export Center | Export data as CSV, XLSX, JSON, PDF or ZIP backup | `Reports > Export Center` |
| Bulk Operation | Archive, activate, assign, prioritise or change state | Test Cases list → **Action → Bulk Operation** |
| Import History | Review past imports and download error reports | `Configuration > Import History` |

Access: QA Engineer, Automation Engineer, QA Team Lead and QA Administrator.
Viewers and Developers cannot use the wizards.

## 13.2 Import: preparation

### 13.2.1 Download the template

1. Open `Test Management > Test Cases`.
2. Open the list **Action** menu → **Import Test Cases**.
3. Click **Download CSV Template**.

The template contains the following columns and one example row:

```text
code,name,description,module,suite,test_type,priority,severity,preconditions,expected_result,test_data,steps,tags,automation_status,automation_framework
TC-001,Login with valid credentials,Verify a user can sign in.,Authentication,Authentication Suite,functional,high,major,A valid user account exists.,User lands on the dashboard.,user@example.com / secret,"Open the login page | | Login form is visible
Enter valid credentials | user@example.com | Password field accepts input
Click Sign in | | Dashboard is displayed",smoke;login,manual,none
```

### 13.2.2 Supported file formats

| Format | Detection | Notes |
|---|---|---|
| CSV | `.csv`, or auto-detected | Delimiter is auto-detected: tab if tabs outnumber commas, otherwise comma |
| TSV | Pasted data with tabs | Same parser as CSV |
| XLSX | `.xlsx` extension | Requires `openpyxl`; the first worksheet is read |
| JSON | `.json`, or pasted data starting with `[` or `{` | A list, or an object with a `cases` or `data` list |

### 13.2.3 Column mapping and synonyms

The importer maps headers automatically using synonyms. You can edit the mapping
JSON after parsing.

| Target field | Accepted header synonyms |
|---|---|
| code | code, reference, ref, case_id, test_case_id, id |
| name | name, title, test_case, summary, testcase |
| description | description, details, notes |
| module | module, module_name, functional_module, feature |
| suite | suite, suite_name, test_suite |
| website | website, website_name, application |
| test_type | test_type, type, case_type |
| priority | priority, prio |
| severity | severity |
| preconditions | preconditions, precondition, pre_conditions |
| expected_result | expected_result, expected, expected_results |
| test_data | test_data, data, testdata |
| steps | steps, test_steps, step, procedure |
| tags | tags, tag, labels |
| automation_status | automation_status, automation, automated |
| automation_framework | automation_framework, framework |
| engineer | engineer, assigned_engineer, owner, assignee |

**A name/title column is mandatory.** If the mapping does not find one, parsing
fails with *A "name" or "title" column is required. Edit the mapping JSON if
needed.*

### 13.2.4 Value mapping

| Field | Accepted values | Default when unrecognised |
|---|---|---|
| Priority | low/0, medium/1, high/2, critical/3, urgent | Medium |
| Test type | functional, ui, api, integration, regression, smoke, sanity, security, performance, accessibility, compatibility, exploratory | Functional |
| Severity | minor, major, critical, blocker | Major |
| Automation status | manual/no, ready, automated/yes, broken | Manual |

### 13.2.5 Steps syntax

Steps are written one per line in a single cell. Each line uses pipe-separated
parts:

```text
action | input | expected result | selector
```

Example:

```text
Open the login page | | Login form is visible | #login-form
Enter valid credentials | user@example.com | Password field accepts input | input[name=email]
Click Sign in | | Dashboard is displayed | button[type=submit]
```

- Only **action** is required.
- Each line becomes a step with sequence `10, 20, 30…`.
- `automation_action` is set to `custom` and `timeout` to `30` seconds for
  imported steps. Edit the steps after import if you need specific actions.

### 13.2.6 Tags

Tags are comma-separated in CSV and XLSX, or a JSON list. Missing tags are
created in the target project.

## 13.3 Import: step by step

> **Screenshot placeholder — `screenshots/13-01-import-upload.png`**
> Open Test Cases → **Action → Import Test Cases** in the Upload state. Capture
> the project, defaults, mode, file and paste fields. Caption: “Import wizard
> before parsing.”

> **Screenshot placeholder — `screenshots/13-02-import-preview.png`**
> After clicking **Step 1: Parse & Preview** on a file with at least one invalid
> and one duplicate row. Capture the counts and the colour-coded preview table.
> Caption: “Import preview with validation and duplicate detection.”

1. `Test Management > Test Cases`.
2. **Action → Import Test Cases**.
3. Select the target **Project** (required).
4. Optionally set defaults: **Default Module**, **Default Suite**, **Default
   Website**, **Default Engineer**.
5. Choose the **Mode**:

| Mode | Behaviour when a case with the same code exists |
|---|---|
| Create new only | Skipped and counted as duplicate/invalid in the preview |
| Create or update by reference | The existing case is updated; its steps are replaced |
| Skip duplicates | The row is skipped and counted |

6. Upload a file or paste data. Pasting is useful for data copied from a
   spreadsheet (tab-separated).
7. Choose the **File Format** or leave **Auto detect**.
8. Click **Step 1: Parse & Preview**.
9. Review:
   - total rows;
   - valid rows;
   - invalid rows (red);
   - duplicate references (amber);
   - the first 100 rows in the preview table.
10. If a column was not mapped, edit **Column mapping (JSON)**.
11. Click **Step 2: Import**.
12. The Import Result screen opens with created, updated, skipped and error
    counts.
13. If errors occurred, open **Configuration → Import History**, open the record
    and click **Download Errors** to get a CSV of failed rows.

### What the importer writes

For each valid row it creates or updates a test case with:

- code (or a generated code such as `LOGINWITHVAL-001`);
- name, description;
- module, suite, website resolved by name or code within the project;
- test type, priority, severity;
- preconditions, expected result, test data;
- automation status and framework;
- assigned engineer resolved by name or login;
- steps from the steps cell;
- tags;
- change summary `Bulk import`.

### Import history

Every import creates a `qa.import.history` record with:

| Field | Meaning |
|---|---|
| Name | `Import <file name>` |
| Project | Target project |
| File name / format | Source details |
| Mode | create, update, skip |
| Total rows | Rows in the source |
| Created / Updated / Skipped | Counts |
| Error count | Failed rows |
| Errors JSON | Structured error details |
| State | Completed, Partially Completed, Failed |
| Attachment | Error CSV |
| User | Who ran the import |
| Duration | Seconds |

An audit log entry with operation `import` is also written.

## 13.4 Import troubleshooting

| Symptom | Cause | Solution |
|---|---|---|
| *Select a target project.* | No project selected | Choose a project |
| *Upload a file or paste spreadsheet data.* | Empty source | Upload or paste data |
| *A "name" or "title" column is required.* | Header not recognised | Rename the column or edit the mapping JSON |
| *openpyxl is required to import XLSX files.* | Library missing | `pip install openpyxl` in the Odoo venv |
| *Invalid JSON: ...* | Malformed JSON | Validate the JSON |
| *JSON must contain a list of test cases or a "cases" list.* | Wrong JSON shape | Wrap the array under `cases` |
| Many invalid rows | Empty name cells | Fill the name column |
| Duplicates skipped | Codes already exist | Use update mode or change codes |
| Module/suite not applied | Name mismatch in the project | Create the module/suite first or use defaults |
| Steps missing | Steps cell empty or not mapped | Fill the steps column |
| Import is slow | Thousands of rows | Split the file or import per module |

## 13.5 Export Center

### 13.5.1 Export levels

| Level | Model exported | Scope fields used |
|---|---|---|
| Global backup | Multiple models in one ZIP | All companies accessible to the user |
| Project | `qa.test.case` | Project |
| Website | `qa.test.case` | Website |
| Module | `qa.test.case` | Module |
| Suite | `qa.test.case` | Suite |
| Test case | `qa.test.case` | Single case |
| Execution run | `qa.test.result` | Run, or project |
| Bug | `qa.bug` | Bug, or project |
| Review history | `qa.review` | Review, or project |

### 13.5.2 Formats

| Format | Use |
|---|---|
| CSV | Spreadsheet import, data pipelines |
| XLSX | Business analysis with formatting |
| JSON | API integration and archival |
| PDF | Human-readable snapshot |
| ZIP backup | All four formats plus a `metadata.json` |

### 13.5.3 Fields exported per level

**Test cases** (`qa.test.case`):

`code, name, project_id, module_id, suite_id, website_id, test_type, priority,
severity, state, automation_status, automation_framework, version, engineer_id,
estimated_duration, create_date, write_date`

**Execution results** (`qa.test.result`):

`run_id, case_id, case_version_id, status, duration, executed_by_id,
actual_result, comments, is_override, original_status, finished_at`

**Bugs** (`qa.bug`):

`reference, name, project_id, website_id, environment_id, module_id, severity,
priority, status, developer_id, reporter_id, jira_id, reproduction_steps,
expected_result, actual_result, resolution, create_date, resolved_date`

**Reviews** (`qa.review`):

`name, run_id, project_id, reviewer_id, requested_by_id, state,
original_pass_rate, decision_note, reviewed_at, create_date`

**Requirements** (`qa.requirement`, used by global backup):

`code, name, project_id, module_id, priority, state, coverage_state,
coverage_percentage, case_count, defect_count`

### 13.5.4 Export step by step

> **Screenshot placeholder — `screenshots/13-04-export-wizard.png`**
> Open `Reports > Export Center`. Capture the level, scope fields, format, date
> range, include-archived and filename. Caption: “Export Center with level and
> format selection.”

1. `Reports > Export Center`.
2. Choose the **Export level**.
3. Select the scope record (project, website, module, suite, case, run, bug or
   review) as required by the level.
4. Choose the **Export format**.
5. Set **Date from** and **Date to**. The range filters on `create_date`.
6. Tick **Include archived** to include inactive records.
7. Optionally change the **Filename** (default `qa_export`).
8. Click **Export**.
9. The file downloads immediately.

An audit log entry with operation `export` records the level, format and record
count.

### 13.5.5 ZIP backup contents

For a ZIP export the module builds:

- `<filename>.csv`
- `<filename>.xlsx`
- `<filename>.json`
- `<filename>.pdf`
- `metadata.json` with model, export level, record count, generation time and
  the list of files.

### 13.5.6 Global backup

The **Global backup** level exports multiple QA models into a single archive. It
is intended for migration and archival, not for round-trip re-import (the module
has no matching restore tool).

## 13.6 Export troubleshooting

| Symptom | Cause | Solution |
|---|---|---|
| Empty file | Date range or scope excludes everything | Widen the range or clear the scope |
| XLSX fails | `openpyxl` missing | Install it |
| PDF fails | `reportlab` missing | Install it |
| Export is slow | Large date range | Narrow the range or use CSV |
| Archived records missing | `active` filter applied | Tick **Include archived** |
| Download does not start | Browser blocked a new window | Allow pop-ups for Odoo |

## 13.7 Bulk operations

### Supported models and operations

| Model | Operations |
|---|---|
| Test Cases | Archive, Activate, Assign Engineer, Set Priority, Set State |
| Bugs | Archive, Activate, Assign Developer, Set Priority, Set State |
| Test Runs | Archive, Activate, Assign Engineer, Set Priority, Set State |

### Step by step

1. Open the list (for example Test Cases).
2. Select records with the row checkboxes.
3. **Action → Bulk Operation**.
4. Choose the **Model** and **Operation**.
5. Fill the value:
   - **Engineer** for assign engineer;
   - **Developer** for assign developer;
   - **Priority** for set priority;
   - **Case state** or **Bug state** for set state.
6. Click **Apply**.

### Result

- A notification reports how many records were updated.
- An audit log entry records the bulk operation.
- The list refreshes.

### Important warning

The wizard writes the target state directly. It does **not** run the approval
checks (`action_approve`) or the bug transition validation. Consequences:

- An engineer can set a case to **Approved** without a QA lead.
- A bug can be moved to a state that the normal buttons would refuse.
- Overrides and review decisions are not created.

Treat bulk state changes as an administrative tool. If that is not acceptable,
restrict the wizard to QA Leads/Administrators in a custom module, or instruct
users not to use **Set State**.

## 13.8 Import history management

`QA Dashboard > Configuration > Import History`

| Field / button | Purpose |
|---|---|
| Name, file name, format | Source identification |
| Mode | create, update, skip |
| Total / created / updated / skipped / errors | Counts |
| State | Completed, Partially Completed, Failed |
| Errors JSON | Detailed errors |
| **Download Errors** | Downloads the error CSV |
| Duration, user | Operational metadata |

Delete old import history records to control database growth (QA Lead and QA
Administrator only).

## 13.9 Data migration recommendations

1. Export the current data as a **Global backup** before importing.
2. Import in small batches (one module at a time).
3. Use **Create or update by reference** only when codes are stable.
4. Verify a sample of imported cases, especially steps and tags.
5. Run a test execution on imported cases before relying on them.
6. Approve imported cases through the normal workflow.

## 13.10 Related chapters

- [Feature F23 — Import, Export and Bulk](08-feature-documentation.md#f23-import-export-and-bulk-operations)
- [Workflows](09-step-by-step-workflows.md)
- [Reports and Analytics](12-reports-and-analytics.md)
- [Record Management](10-record-management.md)
