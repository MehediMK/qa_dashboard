# 5. User Roles and Permissions

QA Dashboard uses six Odoo groups under the **Quality Assurance** category. This
chapter explains what each role is for, what it can do, and which record rules
limit what it can see.

## 5.1 The six groups

| Group | Technical ID | Purpose | Implies |
|---|---|---|---|
| Product Manager / Viewer | `group_qa_viewer` | Read-only access to projects the user belongs to | — |
| QA Engineer | `group_qa_engineer` | Create and execute tests for assigned projects | Viewer |
| QA Team Lead | `group_qa_lead` | Review executions, approve test cases, override results | QA Engineer |
| Automation Engineer | `group_qa_automation` | Manage automation runs, workers and generated scripts | QA Engineer |
| Developer | `group_qa_developer` | Read QA data and work on assigned defects | Viewer |
| QA Administrator | `group_qa_admin` | Full QA configuration, integrations and security administration | QA Team Lead + Automation Engineer |

Because groups imply other groups, a **QA Administrator** effectively has the
union of all permissions. A **QA Team Lead** has all QA Engineer permissions. An
**Automation Engineer** has all QA Engineer permissions.

### How to assign a role

1. Open **Settings → Users & Companies → Users**.
2. Open the user.
3. In the **Quality Assurance** section (or under **Other** depending on your
   form layout), select the group.
4. Save.

A user can have several QA groups. The effective permission is the union, but
record rules still restrict which projects are visible.

> **Screenshot placeholder — `screenshots/05-01-role-matrix.png`**
> Render the role matrix from section 5.3 as an image if a visual is required.
> Capture it from the documentation itself or from a permissions workshop
> whiteboard; do not mock an Odoo screen. Caption: “QA role matrix.”

## 5.2 Role descriptions

### Product Manager / Viewer

**Purpose:** follow quality without changing test assets.

**Can:**

- Open the QA Dashboard menu.
- Read projects, websites, environments, modules, suites, test cases, runs,
  results, reviews, bugs, requirements, reports, tags and test data for projects
  where they are a member, owner or QA lead.
- Open the dashboard and all report screens.
- Read chatter messages.

**Cannot:**

- Create or edit test cases, runs, results or bugs.
- Approve test cases or decide reviews.
- Configure settings, integrations or workers.
- Read audit logs.
- Read automation worker records (no ACL entry).

**Typical menu:** everything except Configuration, Audit Logs, Jira, Slack,
GitHub, GitLab, Webhooks, AI Providers and Framework Configuration.

> Menu visibility is not a permission. The **New Test Run** menu is visible to a
> viewer, but creating a run will be refused by the server because the viewer
> has read-only access. This is standard Odoo behaviour and is documented here
> to avoid confusion.

---

### QA Engineer

**Purpose:** write and execute tests.

**Can:**

- Everything a viewer can do.
- Create, edit and delete test suites, test cases, steps, test data, tags and
  case versions.
- Create, edit and delete test runs, results, step executions, logs and
  artifacts.
- Create and edit reviews and review comments (but **cannot decide** them).
- Create and edit bugs and bug comments (including changing bug status through
  the lifecycle buttons).
- Create and edit reports, import history and script generations.
- Use the import, export and bulk wizards.
- Submit a test case for review and submit a run for review.

**Cannot:**

- Approve a test case (button is hidden and the server checks the group).
- Approve, reject, escalate or override a review.
- Override a test result.
- Read worker records or integrations.
- Configure settings.
- Read audit logs.
- Delete reports, import history or script generations (no delete ACL; lead and
  admin can).

---

### QA Team Lead

**Purpose:** own quality decisions for a project.

**Can:**

- Everything a QA Engineer can do.
- Approve test cases.
- Decide reviews: **Approve**, **Request Changes**, **Escalate**, **Override
  Outcome**.
- Override test results with a mandatory reason.
- Create Jira issues from bugs.
- Read automation workers, integrations, webhooks and AI configuration.
- Read audit logs.
- Read all records in the allowed companies, not only member projects.
- Create, edit and delete reports, import history and scripts.

**Cannot:**

- Edit integrations, webhooks or AI providers (read-only ACL; only QA
  Administrators can edit).
- Generate worker tokens.
- Change QA settings.

**Note:** "Read all records in the allowed companies" is granted by the
`QA Project: lead and admin access` style record rules (`[(1, '=', 1)]`) on each
project-scoped model.

---

### Automation Engineer

**Purpose:** maintain automated test execution.

**Can:**

- Everything a QA Engineer can do.
- Read automation worker records.
- Create, edit and delete script generations.
- Queue runs for automation (the action is available to engineers too; the
  worker executes them).
- Read the Automation menu, including workers and jobs.

**Cannot:**

- Approve test cases or decide reviews.
- Override results.
- Edit integrations, webhooks or settings.
- Generate worker tokens (administrator only).

---

### Developer

**Purpose:** fix defects.

**Can:**

- Everything a viewer can do.
- Create bugs and bug comments.
- Edit bugs (including status transitions through the buttons).
- Read test evidence, results and reports for member projects.

**Cannot:**

- Delete bugs (no delete ACL).
- Create or edit test cases, runs or results.
- Approve or review.
- Configure anything.

**Important:** bug transition buttons are not restricted by group in the view or
the model. A developer with write access can therefore move a bug through
**Verify** and **Close**. If your process requires only QA to verify fixes,
enforce it by process or by customising the security rules (outside this
documentation).

---

### QA Administrator

**Purpose:** run the application.

**Can:**

- Everything.
- Open **Configuration** and **Settings**.
- Create, edit and delete integrations, webhooks and AI providers.
- Generate worker tokens.
- Manage all QA records in all allowed companies.
- Read audit logs.

**Cannot (by design):**

- Bypass Odoo's standard access rules for other applications.
- See companies that are not enabled for the user.

## 5.3 Effective permission matrix

Legend: **R** = read, **W** = write, **C** = create, **D** = delete, **—** = no
access. "Own group" means the ACL row for that group; implied groups add their
permissions on top.

| Model / area | Viewer | Developer | Engineer | Automation | Lead | Admin |
|---|---|---|---|---|---|---|
| Projects | R | R | R | R | CRUD | CRUD |
| Websites | R | R | R | R | CRUD | CRUD |
| Environments | R | R | R | R | CRUD | CRUD |
| Modules | R | R | R | R | CRUD | CRUD |
| Teams | R | R | R | R | CRUD | CRUD |
| Project memberships | R | R | R | R | CRUD | CRUD |
| Tags | R | R | CRUD | CRUD | CRUD | CRUD |
| Test suites | R | R | CRUD | CRUD | CRUD | CRUD |
| Test cases | R | R | CRUD | CRUD | CRUD | CRUD |
| Test steps | R | R | CRUD | CRUD | CRUD | CRUD |
| Test data | R | R | CRUD | CRUD | CRUD | CRUD |
| Case versions | R | R | CRUD | CRUD | CRUD | CRUD |
| Test runs | R | R | CRUD | CRUD | CRUD | CRUD |
| Test results | R | R | CRUD | CRUD | CRUD | CRUD |
| Step executions | R | R | CRUD | CRUD | CRUD | CRUD |
| Execution logs | R | R | CRUD | CRUD | CRUD | CRUD |
| Artifacts | R | R | CRUD | CRUD | CRUD | CRUD |
| Reviews | R | R | CRUD | CRUD | CRUD | CRUD |
| Review comments | R | R | CRUD | CRUD | CRUD | CRUD |
| Review history | R | R | CRUD | CRUD | CRUD | CRUD |
| Bugs | R | R/W/C | CRUD | CRUD | CRUD | CRUD |
| Bug comments | R | R/W/C | CRUD | CRUD | CRUD | CRUD |
| Requirements | R | R | R | R | CRUD | CRUD |
| Reports | R | R | R/W/C | R/W/C | CRUD | CRUD |
| Import history | R | R | R/W/C | R/W/C | CRUD | CRUD |
| Script generation | R | R | R/W/C | CRUD | CRUD | CRUD |
| Workers | — | — | — | R | R | CRUD |
| Integrations | — | — | — | — | R | CRUD |
| Integration logs | — | — | — | — | R | CRUD |
| Webhooks | — | — | — | — | R | CRUD |
| Webhook logs | — | — | — | — | R | CRUD |
| AI providers | — | — | — | — | R | CRUD |
| Audit logs | — | — | — | — | R | R |
| Import/export/bulk wizards | — | — | CRUD | CRUD | CRUD | CRUD |

Notes:

- "CRUD" on wizards means the transient wizard record can be created and used;
  it does not grant extra permissions on the underlying data.
- A QA Engineer cannot read workers even though the **Automation Workers** menu
  is visible. The menu is not group-restricted; the ACL is.
- A Developer's bug rights come from an explicit ACL row (`read/write/create`,
  no delete) in addition to the viewer read rights.
- A Viewer has no access to integrations, webhooks, workers, AI providers or
  audit logs.

## 5.4 Record rules: what users can see

Permissions decide *what actions* a user may perform. Record rules decide *which
records* those actions apply to.

### Company isolation

Every company-scoped QA model has a global rule:

```text
company_id in company_ids
```

This means a user only sees records belonging to companies enabled in the
company switcher. This applies to projects, websites, environments, modules,
suites, cases, runs, results, bugs, reviews, requirements, reports,
integrations, webhooks, workers and audit logs.

### Project membership

For non-lead users, project-scoped records are limited to projects where the
user is:

- a **member** (`member_user_ids`), or
- the **QA lead** (`qa_lead_id`), or
- the **project owner** (`owner_id`).

The rule is attached to the **Product Manager / Viewer** group and therefore
also applies to Developers, Engineers and Automation Engineers (they imply
Viewer). It covers:

- projects, websites, environments, modules, suites
- test cases, case versions, steps
- test runs, results, step executions, logs, artifacts
- reviews, bugs, requirements, reports

QA Team Leads and QA Administrators have a separate "all records" rule and are
therefore not limited to membership, but they are still limited by company.

### Record-rule coverage caution

The following models have **no record rules at all** in the current source:

- `qa.team`
- `qa.test.tag`
- `qa.test.data`
- `qa.import.history`
- `qa.script.generation`

They each have a `company_id` field, but no company rule and no project
membership rule is defined for them. Only ACLs limit access. A viewer can
therefore see tags, teams, test data, import history and generated scripts from
projects — and companies — they do not belong to, as long as their group has
read access to the model.

This is a verified limitation, not a documentation error. If strict project or
company isolation is required, add record rules (a development change).

### Audit log rules

- `QA Audit: administrators and leads read` — full access for leads and admins.
- `QA Audit: multi-company` — company isolation.

There is no create/write/unlink ACL for users. Audit entries are written by the
server (`sudo()`), so users cannot tamper with them through the interface.

## 5.5 Restricted operations summary

| Operation | Who can do it | Where enforced |
|---|---|---|
| Approve a test case | QA Lead, QA Administrator | Button group + `action_approve` check |
| Submit a test case for review | Any user with write access to the case (Engineer, Lead, Admin) | Button + state check |
| Approve / request changes / escalate a review | QA Lead, QA Administrator **and** the assigned reviewer (Admin can act on any) | Button group + `_check_reviewer` |
| Override a review outcome | QA Lead, QA Administrator, assigned reviewer | Button group + `_check_reviewer` |
| Override a test result | QA Lead, QA Administrator | Button group + `action_override` check |
| Create a Jira issue | QA Lead, QA Administrator | Button group |
| Generate a worker token | QA Administrator | Button group + `action_generate_token` check |
| Edit integrations / webhooks / AI | QA Administrator | ACL |
| Read audit logs | QA Lead, QA Administrator | Menu group + ACL |
| Change QA settings | QA Administrator | Menu group + standard Settings rights |
| Delete reports/imports/scripts | QA Lead, QA Administrator | ACL |

### Bulk-operation caveat

The **Bulk Operation** wizard allows a QA Engineer to set a test case state or a
bug state directly. It does **not** re-check the approval or bug transition rules.
In the verified code, an engineer could therefore set a case to **Approved** or
move a bug to any selected status through the wizard. Treat bulk state changes as
an administrative tool and restrict its use by process, or customise the wizard
security if this is not acceptable.

## 5.6 Menu visibility by role

| Menu | Viewer | Developer | Engineer | Automation | Lead | Admin |
|---|---|---|---|---|---|---|
| QA Dashboard root | Yes | Yes | Yes | Yes | Yes | Yes |
| Overview / Projects / Websites / Environments / Modules | Yes | Yes | Yes | Yes | Yes | Yes |
| Test Management | Yes | Yes | Yes | Yes | Yes | Yes |
| Test Execution | Yes | Yes | Yes | Yes | Yes | Yes |
| QA Reviews | Yes | Yes | Yes | Yes | Yes | Yes |
| Defect Management | Yes | Yes | Yes | Yes | Yes | Yes |
| Automation (jobs, scripts, workers) | Yes | Yes | Yes | Yes | Yes | Yes |
| Framework Configuration | No | No | No | No | No | Yes |
| Integrations → CI/CD Runs | Yes | Yes | Yes | Yes | Yes | Yes |
| Integrations → Jira / Slack / GitHub / GitLab / Webhooks | No | No | No | No | Yes | Yes |
| Integrations → AI Providers | No | No | No | No | No | Yes |
| Reports | Yes | Yes | Yes | Yes | Yes | Yes |
| Team Management | Yes | Yes | Yes | Yes | Yes | Yes |
| Configuration | No | No | No | No | No | Yes |
| Audit Logs | No | No | No | No | Yes | Yes |

Again, visibility does not imply write access. See the matrix in section 5.3.

## 5.7 Testing a role configuration

A practical acceptance test:

1. Create one user per role.
2. Add each user as a **member** of one project only.
3. Create a second project where they are not a member.
4. Log in as each user and check:
   - they see only the first project;
   - the viewer cannot create a test case;
   - the engineer can create a case but the **Approve** button is missing;
   - the lead can approve the case and decide a review;
   - the developer can create and edit a bug but has no delete option;
   - only the administrator sees **Configuration** and can generate a worker
     token.
