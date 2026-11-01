# 11. Approval Workflow

The module has **two independent approval mechanisms**:

1. **Test case approval** — controls whether a documented test asset is
   officially approved.
2. **Execution review** — controls whether the results of a finished run are
   accepted.

Both are separate from Odoo's standard record approval. This chapter explains
each one, the exact permissions, the audit trail, and the settings that change
behaviour.

## 11.1 Test case approval

### Purpose

A test case is a controlled asset. Approval confirms that the documented steps
and expected results are correct and can be used as evidence in a release
decision.

### States

| State | Meaning |
|---|---|
| Draft | Being written; not approved |
| In Review | Submitted; awaiting a QA lead |
| Approved | Approved for use |
| Deprecated | Retired; kept for history |

### Who can do what

| Action | Allowed for |
|---|---|
| Create/edit a case | QA Engineer, Automation Engineer, QA Team Lead, QA Administrator |
| Submit for Review | Any user who can write the case |
| Approve | QA Team Lead, QA Administrator |
| Deprecate | Any user who can write the case |
| Read | All QA users in member projects |

### Flow

```mermaid
stateDiagram-v2
    [*] --> Draft: New test case
    Draft --> InReview: Submit for Review
    InReview --> Approved: Approve (QA Lead/Admin)
    InReview --> InReview: Submit again
    Approved --> InReview: Content change with Test Case Review on
    Draft --> Deprecated: Deprecate
    InReview --> Deprecated: Deprecate
    Approved --> Deprecated: Deprecate
    Deprecated --> [*]
```

### Step-by-step

**Submit**

1. Open a Draft or In Review case.
2. Click **Submit for Review**.
3. The state becomes **In Review** and the chatter records *Test case submitted
   for approval.*

**Approve**

1. A QA Team Lead or QA Administrator opens the case.
2. Click **Approve**.
3. The module calls `_sync_current_version()` before writing the approved state,
   so the stored version matches the approved content.
4. The state becomes **Approved** and the chatter records *Test case approved.*

**Deprecate**

1. Open the case and click **Deprecate**.
2. The state becomes **Deprecated**.
3. Deprecated cases remain readable but should not be selected for new runs.

### Enforced rules

| Rule | Enforcement |
|---|---|
| Only draft/in-review cases can be submitted | `action_submit_review` raises *Only draft test cases can be submitted for review.* |
| Only QA Lead/Admin can approve | Group check in `action_approve` raises *Only QA Leads and QA Administrators can approve test cases.* |
| Approval stores the current version | `_sync_current_version()` runs before the write |
| Button visibility | **Approve** is hidden outside the group and outside Draft/In Review |

### Versioning interaction

Test cases are versioned.

- On create, version 1 is stored.
- When content changes and the current version has **not** been used in a
  result, the current version is updated in place.
- When content changes and the current version **has** been used in a result, a
  new version is created and becomes current.
- If the case was **Approved** and `qa_dashboard.require_review_on_change` is
  `True` (default), the case returns to **In Review**.
- If the setting is `False`, the case stays **Approved** after the change.

This is the single most important governance setting in the module. See
[Initial Configuration](04-initial-configuration.md#421-test-case-review).

### What approval does not do

- It does not lock the case from editing.
- It does not prevent a run from including a Draft case (the run selection
  filters only on `active`).
- It does not notify anyone automatically by email. Approval posts a chatter
  message; email templates exist but no verified code sends them.

## 11.2 Execution review

### Purpose

A finished run is submitted for review. A QA lead decides whether the execution
is acceptable. The decision is recorded in a review with a history trail and can
force the run outcome when justified.

### States

| State | Meaning |
|---|---|
| Pending Review | Waiting for the reviewer |
| Approved | Execution accepted |
| Changes Requested | Execution rejected pending correction |
| Escalated | Raised to a higher authority |
| Overridden | Outcome forced with justification |

### Who can do what

| Action | Allowed for |
|---|---|
| Submit a run | Any user who can write the run |
| Read reviews | All QA users |
| Add comments | Any user with access to the review |
| Decide (approve/request changes/escalate/override) | QA Team Lead, QA Administrator |
| Decide a review assigned to someone else | QA Administrator only |
| Override a single result | QA Team Lead, QA Administrator |

### Flow

```mermaid
stateDiagram-v2
    [*] --> Pending: Run submitted
    Pending --> Approved: Approve
    Pending --> ChangesRequested: Request Changes
    Pending --> Escalated: Escalate
    Pending --> Overridden: Override Outcome
    Escalated --> Overridden: Override Outcome
    Approved --> [*]
    ChangesRequested --> [*]
    Overridden --> [*]
```

### Submitting a run for review

1. Finish the run: status must be **Completed** or **Failed**.
2. Click **Submit for Review**.
3. Reviewer selection:
   - The project's **QA Lead** is selected.
   - If `qa_dashboard.require_independent_review` is `True` and the selected
     reviewer is the user who triggered the run, the module searches for another
     user in the **QA Team Lead** group.
   - If no alternative exists, submission fails with *No independent reviewer is
     available. Configure a QA Lead.*
4. A pending review is created with:
   - name `REV/YYYY/NNNNN`;
   - original pass rate and original run status snapshots;
   - state **Pending Review**.
5. The run chatter records the reviewer name.

**Rules**

- Only finished runs can be submitted.
- A run can have only one pending review at a time.
- The submitter can be the reviewer only if independent review is disabled or
  the submitter is not the run trigger user.

### Review comments

Comments are the mechanism for blocking or non-blocking feedback.

1. Open the review and click **Add Comment**.
2. Select the affected **Result** or **Step Execution** (optional).
3. Write the comment.
4. Tick **Blocking** if approval must wait.
5. Save.

Every comment posts a message on the review chatter. The review shows
**Comment count** and **Blocking comment count**.

**Approval is refused while any blocking comment exists.**

### Decisions

#### Approve

- Requires: pending state, no blocking comments, reviewer rights.
- Effect: state **Approved**, `reviewed_at` set, history entry, chatter message
  to the requester.

#### Request Changes

- Requires: pending state, a **Decision note**, reviewer rights.
- Effect: state **Changes Requested**, `reviewed_at` set, history entry, chatter
  with the note.

#### Escalate

- Requires: pending state, a **Decision note**, reviewer rights.
- Effect: state **Escalated**, `reviewed_at` set, history entry.

#### Override Outcome

- Requires: a **Decision note**, an **Override Outcome** (Passed or Failed),
  reviewer rights, and a state other than Approved or Changes Requested.
- Effect:
  - review state **Overridden**;
  - original run status and pass rate stored on the review;
  - the run's status is forced to **Completed** (outcome Passed) or **Failed**
    (outcome Failed);
  - a `qa.audit.log` entry with operation `override` records the old and new
    values and the reason;
  - a chatter message records the override and reason.

### Review history

Every decision writes a `qa.review.history` record:

| Field | Content |
|---|---|
| Action | `approve`, `request_changes`, `escalate`, `override` |
| From state | Previous state |
| To state | New state |
| User | Decision maker |
| Note | Decision note or override reason |

History is read-only and is reached from `QA Reviews > Review History`.

### Enforced rules summary

| Rule | Message |
|---|---|
| Non-lead tries to decide | *Only QA Leads and QA Administrators can decide reviews.* |
| Lead decides another lead's review | *Only the assigned reviewer can decide this review.* |
| Approve with blocking comments | *Resolve all blocking comments before approving.* |
| Approve a non-pending review | *Only pending reviews can be approved.* |
| Request changes without note | *Describe the requested changes in the decision note.* |
| Escalate without note | *Describe the escalation reason in the decision note.* |
| Override without note | *An override justification is mandatory.* |
| Override without outcome | *Select the override outcome.* |
| Override an approved review | *This review has already been decided.* |
| Submit a draft run | *Only finished runs can be submitted for review.* |
| Submit twice | *This run already has a pending review.* |

## 11.3 Result override (separate from review)

Individual results can be overridden by a QA lead without a formal review.

1. Open the result.
2. Fill **Override Reason**.
3. Click **Apply Override**.
4. The result stores:
   - `is_override = True`;
   - `original_status` (the status before the override);
   - `override_by_id` and `override_date`;
   - the reason;
   - an audit log entry with operation `override`.

This is used when a tester recorded the wrong status. It is not a substitute for
a review decision.

## 11.4 Audit trail

Approval-related actions create audit entries through the audit mixin and
explicit calls.

| Action | Audit record |
|---|---|
| Test case state change | `status_change` on `qa.test.case` |
| Review decision | Review history row (all decisions) |
| Review override | `override` on `qa.review` with old/new JSON |
| Result override | `override` on `qa.test.result` |
| Bug status change | `status_change` on `qa.bug` |

Audit logs are readable by QA Team Leads and QA Administrators only, and cannot
be created, edited or deleted through the interface.

## 11.5 Recommended configuration

| Setting | Recommendation | Why |
|---|---|---|
| Test Case Review | On | Prevents silent changes to approved assets |
| Independent Review | On | Prevents self-review of a release |
| At least two QA Leads | Required when independent review is on | Otherwise submission is blocked |
| Blocking comments | Use for must-fix issues only | Blocking comments stop approval entirely |
| Overrides | Require a written reason and review them weekly | Overrides are the highest-risk operation |

## 11.6 Common approval mistakes

| Mistake | Result | Fix |
|---|---|---|
| Approving a case without steps | The approved asset cannot be executed meaningfully | Require steps in your process |
| Editing an approved case and forgetting to re-approve | Case returns to In Review automatically (default) | Check the state after editing |
| Setting no QA lead | Review submission fails | Set the project QA lead |
| One QA lead and independent review on | Self-review blocked | Add a second lead |
| Using a blocking comment casually | Approval blocked | Use non-blocking comments for advice |
| Overriding a result instead of requesting changes | Bypasses the review trail | Use Request Changes for process issues |
| Assuming approval sends an email | No automatic email is sent | Use chatter or manual email |

## 11.7 Related chapters

- [Feature F7 — Test Cases](08-feature-documentation.md#f7-test-cases)
- [Feature F13 — Execution Reviews](08-feature-documentation.md#f13-execution-reviews)
- [Workflows](09-step-by-step-workflows.md)
- [Roles and Permissions](05-user-roles-and-permissions.md)
- [Reports and Analytics](12-reports-and-analytics.md)
