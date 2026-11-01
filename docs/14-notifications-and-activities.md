# 14. Notifications and Activities

QA Dashboard uses four notification channels:

1. **Odoo chatter** — messages on records.
2. **Odoo activities** — scheduled to-dos on records that support activities.
3. **Email** — report delivery and two preconfigured mail templates.
4. **Webhooks** — outbound HTTP notifications and inbound triggers.

This chapter explains exactly what is sent, when, and what is **not** sent
automatically.

> **Honest scope statement:** the two mail templates exist in the database but no
> verified source code sends them automatically. Email is sent automatically only
> for scheduled reports. All other notifications are chatter messages, activities
> created by users, or webhooks.

## 14.1 Chatter notifications

Chatter is the primary notification mechanism. Every message is visible to
followers and mentions generate notifications.

### Models with chatter

Projects, websites, teams, suites, test cases, test runs, test results, reviews,
bugs, requirements, reports and review comments.

### Automatic chatter messages

| Event | Message | Posted on |
|---|---|---|
| Test case submitted for review | *Test case submitted for approval.* | Test case |
| Test case approved | *Test case approved.* | Test case |
| Approved case content changed | Change notice | Test case |
| Test case duplicated | *Duplicated from \<code\>.* | New test case |
| Manual run started | *Manual test execution started.* | Test run |
| Run queued | *Execution queued for an automation worker.* | Test run |
| Run completed | Summary with counts and pass rate | Test run |
| Run cancelled | *Execution cancelled.* | Test run |
| Run submitted for review | *Execution submitted for review to \<name\>.* | Test run |
| Review approved | *Execution approved by \<name\>.* (requester notified) | Test run |
| Changes requested | *Changes requested by \<name\>: \<note\>* (requester notified) | Test run |
| Review escalated | *Review escalated by \<name\>.* | Test run |
| Review overridden | *Review outcome overridden to \<outcome\> by \<name\>. Reason: \<note\>* | Test run |
| Review comment added | *Review comment by \<name\>: \<comment\>* | Review |
| Bug status changed | Transition message | Bug |

### Who is notified

- **Followers** of the record.
- **Mentioned users** (`@name` in a message).
- **Explicit partners** on a few actions: review approval and change requests
  notify the requester.

To receive notifications for a record, click **Follow** on the record or use the
chatter **Follow** button.

### Mentioning users

1. Type `@` in the chatter composer.
2. Select the colleague.
3. Send the message.

The mentioned user receives an inbox notification and, depending on their Odoo
preferences, an email.

## 14.2 Activities

`mail.activity.mixin` is inherited by:

- Projects
- Test cases
- Test runs
- Reviews
- Bugs

### Creating an activity

1. Open a supported record.
2. In the chatter, click **Schedule activity** (clock icon).
3. Choose the activity type (call, email, to-do, etc.).
4. Set the due date and summary.
5. Assign it to a user.
6. Save.

The activity appears in the chatter and in the assignee's **Activities** menu in
the systray.

### Where activities help

| Scenario | Suggested activity |
|---|---|
| A case needs review by Friday | Activity on the test case assigned to the QA lead |
| A run must be retested after a fix | Activity on the test run assigned to the tester |
| A bug fix needs verification | Activity on the bug assigned to the QA engineer |
| A project needs a monthly quality review | Activity on the project assigned to the manager |

The module does not create activities automatically.

## 14.3 Email

### 14.3.1 Scheduled report emails (implemented)

When a Report Center report has recipients and is generated (manually or by the
cron), the module sends an email:

| Property | Value |
|---|---|
| Subject | `QA Report: <report name>` |
| Body | Short HTML message |
| Attachment | The generated file |
| From | Odoo's configured outgoing mail server |
| To | Comma-separated **Recipients** |

Requirements:

- Odoo's outgoing mail server must be configured and working.
- The report must have at least one recipient.
- The report must be generated successfully.

This is the only verified automatic email path in the module.

### 14.3.2 Preconfigured mail templates (not sent automatically)

Two `mail.template` records are installed:

#### QA Review Request

| Property | Value |
|---|---|
| Model | `qa.review` |
| Subject | `QA review requested: {{ object.run_id.reference }}` |
| Recipient | The assigned reviewer (`reviewer_id.partner_id`) |
| Body | Greeting, run reference, project, pass rate, instruction to open the review |
| Auto-delete | Yes |

**Intended use:** notify a reviewer that a run needs a decision.

**Actual behaviour:** the module posts a chatter message when a review is
submitted but does **not** call the template. No verified `send_mail` call
references this template.

#### QA Bug Assigned

| Property | Value |
|---|---|
| Model | `qa.bug` |
| Subject | `[{{ object.reference }}] {{ object.name }}` |
| Recipient | The assigned developer (`developer_id.partner_id`) |
| Body | Reference, title, severity, priority, expected and actual result |
| Auto-delete | Yes |

**Intended use:** notify a developer that a bug was assigned.

**Actual behaviour:** no verified code sends this template when a bug is
assigned.

### Using the templates manually

Because the templates exist, an administrator can use them through standard Odoo
tools:

- Developer mode → **Settings → Technical → Email → Templates** → open a
  template → **Send** (not available directly on templates) or use
  **Action → Send email** from a record that has a mail composer.
- Or build an automated action (server action) that calls `send_mail` on the
  template. That is a customisation outside this module.

If you need automatic review or assignment emails, implement a server action or
a small custom module. Do not assume the templates fire on their own.

### 14.3.3 Manual email from chatter

Users can email a record's followers or a partner from the chatter composer by
switching the message type to **Email**. This uses Odoo's standard mail
behaviour.

## 14.4 Webhooks

### 14.4.1 Outgoing webhooks

Outgoing webhooks send an HTTP POST when a supported event occurs.

**Supported automatic event in the current code:** `run.completed`.

The default **Event types** value also lists `bug.created` and `review.decided`,
but no verified dispatch call exists for those events. Only add them if you
intend to extend the code.

**Payload:**

```json
{
  "event": "run.completed",
  "payload": {
    "run_id": 42,
    "reference": "RUN/2026/00042",
    "status": "completed",
    "pass_rate": 87.5,
    "failed": 2,
    "project": "Aurora Commerce Platform"
  }
}
```

**Headers:**

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-QA-Event` | The event name |
| `X-QA-Signature` | `sha256=<HMAC-SHA256 hex digest of the raw body>` |

**Delivery behaviour:**

- Up to `retry_count + 1` attempts (default 3 retries).
- Exponential backoff capped at 10 seconds.
- Success = HTTP status below 400.
- On success: `state = active`, `last_delivery` updated, log entry.
- On failure: `state = error`, log entry with the error text.
- Target URL must pass the SSRF guard on every attempt.

**Test delivery:**

1. Open an outgoing webhook.
2. Click **Send Test Delivery**.
3. The module sends a `webhook.test` event.
4. Check **Delivery Logs**.

### 14.4.2 Incoming webhooks

Incoming webhooks let external systems trigger QA actions.

**Endpoint:** `POST /qa/webhook/<webhook_id>`
Authentication: HMAC signature, not a session.

**Accepted signature headers/parameters:**

- `X-QA-Signature`
- `X-Hub-Signature-256`
- `X-Gitlab-Token`
- `signature` query parameter

The signature is an HMAC-SHA256 of the raw request body using the webhook
secret.

**Supported events:**

| Event | Effect |
|---|---|
| `ping`, `webhook.test` | Returns a pong response |
| `run.trigger`, `run.requested` | Finds or creates a run and queues it |
| `bug.updated`, `bug.sync`, `issue.updated` | Synchronises the linked bug status |
| `review.decision`, `review.updated` | Recorded in the webhook log |
| Unknown events | Recorded in the webhook log without side effects |

**Requirements for `run.trigger`:**

- A non-manual run type and framework.
- A valid project and selection.
- An active incoming webhook with a matching secret.

### 14.4.3 Webhook logs

`Integrations > Webhooks → Delivery Logs` shows:

| Field | Content |
|---|---|
| Direction | Incoming or outgoing |
| Event | Event name |
| Payload | Request or response body |
| Response code | HTTP status |
| Response body | Truncated to 20,000 characters |
| Success | Boolean |
| Error | Failure reason |
| Duration | Seconds |

### 14.4.4 Integration callbacks

| Callback | Endpoint | Effect |
|---|---|---|
| Jira | `/qa/webhook/jira/<integration_id>` | Posts a chatter message and updates the Jira URL; does not change bug status |
| GitHub | `/qa/webhook/git/github/<integration_id>` | Accepts signed Git events |
| GitLab | `/qa/webhook/git/gitlab/<integration_id>` | Accepts signed Git events (including `X-Gitlab-Token`) |

All callbacks require a matching secret/token.

## 14.5 Worker notifications

The worker does not push notifications to users. It updates records, and the
resulting chatter messages, dashboard values and webhook events are the
notification side effects.

| Worker action | Notification side effect |
|---|---|
| Claims a job | Run status Running (visible in lists) |
| Posts a result | Result status updates; dashboard counts change |
| Completes a run | Chatter summary, `run.completed` webhook |

## 14.6 Audit notifications

The audit log is not a notification channel. It records events for later
inspection and is visible only to QA Team Leads and QA Administrators.

## 14.7 What is not implemented

To set correct expectations:

| Expectation | Reality |
|---|---|
| Email when a test case is submitted for review | Not sent automatically |
| Email when a bug is assigned | Not sent automatically |
| Email when a review is decided | Not sent automatically |
| Slack message on every run | Not sent automatically |
| Webhook on bug creation | Not dispatched (only `run.completed` is) |
| Browser push notification | Not implemented |
| SMS | Not implemented |
| Automatic activity creation | Not implemented |

## 14.8 Recommended notification setup

1. Configure the Odoo outgoing mail server.
2. Ask users to **Follow** the projects and cases they care about.
3. Use **Schedule activity** for review and retest deadlines.
4. Use scheduled Report Center emails for management updates.
5. Configure an outgoing webhook for `run.completed` if CI/CD or chat tools need
   run notifications.
6. If automatic assignment emails are required, add a server action that sends
   the existing templates — and test it.

## 14.9 Troubleshooting notifications

| Symptom | Cause | Solution |
|---|---|---|
| No chatter message | Record not followed or action not triggered | Follow the record; check the operation succeeded |
| No email from a scheduled report | No recipients or no SMTP | Add recipients; configure the outgoing mail server |
| Review request email missing | Template not sent by code | Use chatter or add a server action |
| Webhook not received | URL guard, wrong secret, inactive webhook | Check the delivery log and the target URL |
| Incoming webhook rejected | Signature mismatch | Recompute HMAC-SHA256 over the raw body |
| Webhook state Error | Target returned 4xx/5xx or timed out | Read the log; fix the receiver; test again |
| Mention did not notify | User has no access to the record | Grant access or share via a follower |

## 14.10 Related chapters

- [Feature F13 — Reviews](08-feature-documentation.md#f13-execution-reviews)
- [Feature F18 — Webhooks](08-feature-documentation.md#f18-webhooks)
- [Reports and Analytics](12-reports-and-analytics.md)
- [Administrator Guide](15-administrator-guide.md)
- [Troubleshooting](16-troubleshooting.md)
