# 10. Record Management

This chapter explains how to create, edit, duplicate, archive, delete, search,
filter, group and discuss records across the module. It applies to every screen
unless a feature chapter says otherwise.

## 10.1 Standard record operations

| Operation | How | Notes |
|---|---|---|
| Create | **New** button on a list, or **New** in a many2one dropdown | Server checks ACL and required fields |
| Save | **Save** (disk icon) or **Ctrl/Cmd + S** | Required fields must be filled |
| Discard | **Discard** (arrow icon) | Reverts unsaved changes |
| Edit inline | Click a cell in a list view (if the view is editable) | Most QA lists are read-only and open a form |
| Open | Click a row | Opens the form view |
| Duplicate | **Duplicate** action in the form's Action menu, or the **Duplicate** button on test cases | Copies the record and its `copy=True` lines |
| Archive | **Action → Archive** | Sets `active = False`; the record is hidden by default |
| Unarchive | **Action → Unarchive** (with the Archived filter) | Restores visibility |
| Delete | **Action → Delete** | Permanently removes the record and cascaded children |

### Which records support archiving

The `active` flag exists on:

- Projects, websites, environments, modules, suites and memberships
- Test cases and test steps
- Bugs
- Reports
- Integrations, webhooks and AI providers
- Artifacts and execution logs

Records without an `active` field (for example results, reviews, audit logs and
requirement records) cannot be archived; they can only be deleted where the ACL
allows it.

### Deletion behaviour

Deletion cascades through the data model:

| Delete this | Also removed |
|---|---|
| Project | Websites, environments, modules, suites, cases, runs, results, bugs, requirements, reports (project-scoped) |
| Test case | Steps, test data records linked to the case, case versions |
| Test run | Results, step executions, logs, artifacts, reviews |
| Review | Review comments and review history |
| Bug | Bug comments and attachments |

Deletion is refused when the user's group has no delete ACL. A viewer, for
example, cannot delete anything.

> **Warning:** deleting a project removes the execution history that proves what
> was tested. Archive projects instead of deleting them.

## 10.2 Creating records correctly

Every create form follows the same Odoo pattern:

1. **Required fields** are marked with a red asterisk and block saving when empty.
2. **Many2one fields** can be typed to search, or created with **Create and
   edit…** if the user has rights on the target model.
3. **One2many tabs** (steps, members, comments) accept **Add a line**.
4. **Tags** can be created inline.
5. Validation errors appear as a red banner at the top of the form.

### Field dependencies that commonly block saving

| Record | Constraint |
|---|---|
| Website, environment, module, suite, case | The selected website/module/suite must belong to the selected project |
| Test case | Module, suite and website must match the case project |
| Bug | Website, module and test case must match the bug project |
| Test run | Selected worker must be active and support the framework |
| Environment | Website must belong to the same project |
| Requirement | Module must belong to the project |

## 10.3 Duplicating test cases

Test cases have a dedicated **Duplicate** button.

1. Open an approved or draft case.
2. Click **Duplicate**.
3. Odoo creates a copy with:
   - name suffixed with `(Copy)`;
   - code suffixed with `-COPY-<timestamp>`;
   - state reset to **Draft**;
   - version reset to 1;
   - no current version (a new version 1 is created on save);
   - change summary `Duplicated from <original code>`.
4. The new case opens directly.

Steps and test data are copied because those One2many fields declare
`copy = True`. Results, runs and versions are not copied.

For other records, use the standard **Duplicate** action. Note that records with
unique constraints (bug reference, worker code, idempotency key) reset or must be
changed before saving.

## 10.4 Searching

Every list view has the Odoo search bar.

| Search type | Example |
|---|---|
| Text | Type `checkout` to match names and references |
| Field-specific | `project: Aurora` |
| Filters | Use the **Filters** menu |
| Group by | Use the **Group By** menu |
| Favourites | Save a search for reuse |

### Available filters by screen

| Screen | Filters |
|---|---|
| Projects | Active, My Projects, Archived |
| Test Cases | Approved, Draft, Automated, Manual, Last Result Failed, Archived |
| Test Runs | Running, Queued, Failed, Pending Review, Automated |
| Bugs | Open, Critical, My Bugs, Resolved |
| Requirements | Uncovered, Failing |
| Reviews | Pending, Approved, Changes Requested (menu actions also filter) |

### Available group-by options

| Screen | Group by |
|---|---|
| Projects | Status, Owner, Company |
| Test Cases | Project, Module, Type, State |
| Test Runs | Project, Status, Run Type, Date |
| Bugs | Project, Status, Severity, Developer |
| Requirements | Project, State, Coverage |

## 10.5 Bulk operations

The **Bulk Operation** wizard updates many records at once.

1. Select records in a list view (checkboxes).
2. Open **Action → Bulk Operation**.
3. Choose the **Model**: Test Cases, Bugs or Test Runs.
4. Choose the **Operation**:
   - Archive
   - Activate
   - Assign Engineer
   - Assign Developer
   - Set Priority
   - Set State
5. Fill the value required by the operation.
6. Click **Apply**.

**Behaviour**

- A notification reports how many records were updated.
- An audit log entry records the operation.
- The record IDs are taken from the current selection.

> **Important caveat:** the wizard writes states directly and does not re-check
> the approval workflow or the bug transition rules. An engineer could therefore
> set a case to **Approved** or move a bug to an arbitrary status through this
> tool. Restrict its use by process, or customise its security if that is not
> acceptable. See [Roles and Permissions](05-user-roles-and-permissions.md#bulk-operation-caveat).

## 10.6 Chatter and messages

Chatter appears at the bottom of these forms:

- Projects
- Websites
- Teams
- Test suites
- Test cases
- Test runs
- Test results
- Reviews
- Bugs
- Requirements
- Reports

### What chatter shows

| Section | Content |
|---|---|
| Messages | Status changes, summaries, review decisions, import/export notes |
| Activities | Planned activities (on models that support activities) |
| Followers | Users following the record |
| Attachments | Files attached to the record |

### Using chatter

1. Type a message in the composer and click **Send**.
2. Use **@** to mention a colleague (creates a notification).
3. Click **Attach files** to add evidence.
4. Click **Log note** to record an internal note without notifying followers.
5. Use **Follow** / **Unfollow** to control notifications.

### Automatic messages

| Event | Message |
|---|---|
| Test case submitted for review | Posted on the case |
| Test case approved | Posted on the case |
| Test case content changed while approved | Posted on the case |
| Manual run started | *Manual test execution started.* |
| Run queued | *Execution queued for an automation worker.* |
| Run completed | Summary line with counts and pass rate |
| Run cancelled | *Execution cancelled.* |
| Run submitted for review | *Execution submitted for review to \<name\>.* |
| Review approved | *Execution approved by \<name\>.* |
| Changes requested | *Changes requested by \<name\>: \<note\>* |
| Review escalated | *Review escalated by \<name\>.* |
| Review overridden | *Review outcome overridden to \<outcome\> by \<name\>. Reason: \<note\>* |
| Bug status change | Status transition message |
| Duplicate case | *Duplicated from \<code\>.* |

## 10.7 Activities

`mail.activity.mixin` is inherited by projects, test cases, test runs, reviews
and bugs. Where the view exposes it, users can schedule activities (call, email,
to-do) with a due date and assignee.

Activities are standard Odoo functionality: they appear in the chatter and in
the **Activities** menu of the systray. The module does not add custom activity
types or automation.

## 10.8 Attachments

Attachments can be added:

- in chatter;
- on the bug form (**Attachments**);
- on test steps (**Attachment** field);
- as execution artifacts (screenshots, videos, traces, logs, reports).

Artifact uploads through the worker API are limited to 100 MB and verified with
a SHA-256 checksum. Artifacts are stored in the Odoo filestore, so back up the
filestore together with the database.

## 10.9 Stat buttons (smart buttons)

Stat buttons open related records with a pre-filtered domain.

| Screen | Stat buttons |
|---|---|
| Project | Websites, Modules, Test Cases, Runs, Bugs |
| Test Case | Executions |
| Test Run | Results, Review |
| Requirement | Traceable Cases, Defects |
| Suite | Test Cases |
| Bug | Related records where defined |

If a stat button shows `0`, no related record exists yet.

## 10.10 Status bars and lifecycle buttons

Status bars appear on records with a workflow:

| Model | Status bar | Buttons |
|---|---|---|
| Test case | Draft → In Review → Approved | Submit for Review, Approve, Run Test, Duplicate, Deprecate |
| Test run | Draft → Queued → Running → Completed | Start Manual Run, Queue for Automation, Complete Run, Rerun Failed, Submit for Review, Cancel |
| Review | Pending → Approved / Changes Requested / Escalated / Overridden | Approve, Request Changes, Escalate, Override Outcome |
| Bug | New → Confirmed → Assigned → In Progress → Fixed → Ready for Retest → Verified → Closed | Confirm, Assign, Start Work, Mark Fixed, Ready for Retest, Verify, Close, Reopen, Won't Fix, Mark Duplicate |
| Requirement | Draft → Approved → Implemented → Verified → Obsolete | No transition buttons; state is a manual selection |

Buttons are hidden when their state condition is false, and the server
re-validates every transition.

## 10.11 Data quality rules

The module enforces the following automatically:

- Project code unique per company.
- Test case code unique per company.
- Bug reference unique per company.
- Worker code unique per company.
- Idempotency key unique per company.
- Requirement code unique per company.
- End date cannot precede start date.
- Test run parallelism 1–16, retries 0–10, timeout 10 s–86,400 s.
- Artifact size ≤ 100 MB.
- Version number unique per case.
- Case, suite, module, website and bug links must share the same project.

Conventions the module does **not** enforce:

- Tag naming consistency (`smoke` vs `Smoke`).
- Resolution text quality.
- Reviewer independence beyond the configured setting.

## 10.12 Undo and recovery

Odoo does not provide a general undo for saved records.

| Situation | Recovery |
|---|---|
| Wrong field value | Edit the field and save again; chatter/audit records the change |
| Wrong status | Use the reverse transition where allowed (for example Reopen) or a bulk operation with care |
| Deleted record | Restore from a database backup |
| Archived record | Use **Action → Unarchive** |
| Overridden result | The original status is stored in **Original Status**; ask a lead to correct it |
| Bad import | Import history records the run; delete the created cases or restore a backup |

Take a database and filestore backup before imports, bulk operations and
deletions.

## 10.13 Related chapters

- [Feature Documentation](08-feature-documentation.md)
- [Step-by-Step Workflows](09-step-by-step-workflows.md)
- [Import and Export Guide](13-import-export-guide.md)
- [Best Practices](18-best-practices.md)
