# Database Schema

This document describes the Odoo models created by QA Dashboard, their key
fields, relationships and constraints. Odoo adds the standard columns
(`id`, `create_uid`, `create_date`, `write_uid`, `write_date`, `active` where
applicable) to every table.

Naming convention: model `qa.test.case` maps to table `qa_test_case`.

---

## 1. Entity overview

```
res.company
   │
   ├── qa.project ──┬── qa.website ──┬── qa.environment
   │                │                 └── qa.test.case
   │                ├── qa.environment
   │                ├── qa.module ──┬── qa.test.suite
   │                │               ├── qa.test.case
   │                │               └── qa.requirement
   │                ├── qa.team ── qa.project.member
   │                ├── qa.test.suite ── qa.test.case
   │                ├── qa.test.case ──┬── qa.test.step
   │                │                  ├── qa.test.data
   │                │                  ├── qa.test.case.version
   │                │                  └── qa.test.result
   │                ├── qa.test.run ──┬── qa.test.result ── qa.step.execution
   │                │                 ├── qa.execution.log
   │                │                 ├── qa.test.artifact
   │                │                 └── qa.review
   │                ├── qa.bug ── qa.bug.comment
   │                ├── qa.requirement
   │                ├── qa.report
   │                ├── qa.import.history
   │                └── qa.script.generation
   │
   ├── qa.execution.worker
   ├── qa.integration ── qa.integration.log
   ├── qa.webhook ── qa.webhook.log
   ├── qa.ai.config
   └── qa.audit.log
```

---

## 2. Landscape models

### 2.1 `qa.project`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, tracked, indexed |
| `code` | Char | Required, unique per company |
| `sequence` | Integer | Default 10 |
| `description` | Html | |
| `owner_id` | Many2one `res.users` | Project owner |
| `qa_lead_id` | Many2one `res.users` | QA lead |
| `team_ids` | Many2many `qa.team` | Via `qa_project_team_rel` |
| `membership_ids` | One2many `qa.project.member` | |
| `member_user_ids` | Many2many `res.users` | Computed from memberships |
| `website_ids` | One2many `qa.website` | |
| `environment_ids` | One2many `qa.environment` | |
| `module_ids` | One2many `qa.module` | |
| `suite_ids` | One2many `qa.test.suite` | |
| `test_case_ids` | One2many `qa.test.case` | |
| `test_run_ids` | One2many `qa.test.run` | |
| `bug_ids` | One2many `qa.bug` | |
| `requirement_ids` | One2many `qa.requirement` | |
| `status` | Selection | planning / active / on_hold / completed / archived |
| `health` | Selection | green / amber / red / unknown |
| `start_date`, `end_date` | Date | |
| `active` | Boolean | |
| `color` | Integer | Kanban colour |
| `company_id` | Many2one `res.company` | Required, indexed |
| `currency_id` | Many2one `res.currency` | Related |
| `attachment_ids` | Many2many `ir.attachment` | |
| `website_count`, `module_count`, `suite_count`, `case_count`, `open_bug_count`, `run_count` | Integer | Computed |
| `last_run_date` | Datetime | Computed |
| `pass_rate` | Float | Computed |

**Constraint:** `unique (company_id, code)`.

### 2.2 `qa.website`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, tracked |
| `code` | Char | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored, indexed |
| `base_url` | Char | Required, validated public URL |
| `description` | Text | |
| `website_type` | Selection | web / ecommerce / portal / api / mobile / other |
| `active` | Boolean | |
| `health_status` | Selection | unknown / healthy / degraded / down |
| `last_health_check` | Datetime | Read-only |
| `response_code` | Integer | Read-only |
| `response_duration` | Float | Milliseconds, read-only |
| `health_error` | Text | Read-only |
| `environment_ids` | One2many `qa.environment` | |
| `test_case_ids` | One2many `qa.test.case` | |
| `bug_ids` | One2many `qa.bug` | |

### 2.3 `qa.environment`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `code` | Char | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `website_id` | Many2one `qa.website` | Cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `env_type` | Selection | development / staging / uat / production / other |
| `base_url` | Char | Required, validated |
| `sequence` | Integer | |
| `description` | Text | |
| `active` | Boolean | |
| `is_default` | Boolean | |
| `verify_ssl` | Boolean | Default true |
| `execution_timeout` | Integer | Seconds |
| `parallelism` | Integer | |
| `retries` | Integer | |
| `headers_json` | Text | Extra HTTP headers |
| `variables_json` | Text | Environment variables |
| `last_check` | Datetime | Read-only |
| `status` | Selection | unknown / up / down |

### 2.4 `qa.module`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `code` | Char | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `parent_id` | Many2one `qa.module` | Hierarchy |
| `description` | Text | |
| `owner_id` | Many2one `res.users` | |
| `sequence` | Integer | |
| `active` | Boolean | |
| `suite_ids` | One2many `qa.test.suite` | |
| `test_case_ids` | One2many `qa.test.case` | |
| `requirement_ids` | One2many `qa.requirement` | |
| `case_count` | Integer | Computed |
| `coverage` | Float | Computed percentage |

### 2.5 `qa.team`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `code` | Char | |
| `description` | Text | |
| `lead_id` | Many2one `res.users` | |
| `member_ids` | Many2many `res.users` | Via `qa_team_member_rel` |
| `project_ids` | Many2many `qa.project` | Via `qa_project_team_rel` |
| `active` | Boolean | |
| `company_id` | Many2one `res.company` | Required |
| `member_count` | Integer | Computed |

### 2.6 `qa.project.member`

| Field | Type | Notes |
| --- | --- | --- |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `user_id` | Many2one `res.users` | Required, cascade |
| `role` | Selection | lead / engineer / automation / developer / viewer |
| `allocation` | Float | Percentage, default 100 |
| `active` | Boolean | |
| `company_id` | Many2one `res.company` | Related, stored |

**Constraint:** `unique (project_id, user_id)`.

---

## 3. Test definition models

### 3.1 `qa.test.tag`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `color` | Integer | |
| `project_id` | Many2one `qa.project` | Cascade |
| `description` | Text | |
| `company_id` | Many2one `res.company` | Required |

**Constraint:** `unique (company_id, project_id, name)`.

### 3.2 `qa.test.suite`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, tracked |
| `code` | Char | Required, tracked |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `module_id` | Many2one `qa.module` | Set null |
| `description` | Text | |
| `engineer_id` | Many2one `res.users` | |
| `priority` | Selection | 0–3 |
| `suite_type` | Selection | smoke / regression / functional / integration / security / performance / other |
| `active` | Boolean | |
| `tag_ids` | Many2many `qa.test.tag` | Via `qa_suite_tag_rel` |
| `case_ids` | One2many `qa.test.case` | |
| `case_count` | Integer | Computed |
| `automated_count` | Integer | Computed |
| `requirement_ids` | Many2many `qa.requirement` | Via `qa_requirement_suite_rel` |

**Constraint:** `unique (company_id, code)`.

### 3.3 `qa.test.case`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, tracked, indexed |
| `code` | Char | Required, tracked, indexed |
| `description` | Html | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `module_id` | Many2one `qa.module` | Set null |
| `suite_id` | Many2one `qa.test.suite` | Set null |
| `website_id` | Many2one `qa.website` | Set null |
| `test_type` | Selection | functional / ui / api / integration / regression / smoke / sanity / security / performance / accessibility / usability |
| `priority` | Selection | 0–3 |
| `severity` | Selection | low / medium / major / critical / blocker |
| `preconditions` | Text | |
| `expected_result` | Text | |
| `test_data` | Text | |
| `engineer_id` | Many2one `res.users` | |
| `automation_status` | Selection | manual / automated / partial / not_automated |
| `automation_framework` | Selection | playwright / cypress / selenium / postman / k6 / other |
| `tag_ids` | Many2many `qa.test.tag` | Via `qa_test_case_tag_rel` |
| `version` | Integer | Current version number, read-only |
| `state` | Selection | draft / in_review / approved / deprecated |
| `active` | Boolean | |
| `step_ids` | One2many `qa.test.step` | `copy=True` |
| `data_ids` | One2many `qa.test.data` | `copy=True` |
| `current_version_id` | Many2one `qa.test.case.version` | Read-only, set null |
| `version_ids` | One2many `qa.test.case.version` | Read-only |
| `requirement_ids` | Many2many `qa.requirement` | Via `qa_requirement_case_rel` |
| `result_ids` | One2many `qa.test.result` | Not copied |
| `bug_ids` | One2many `qa.bug` | Not copied |
| `estimated_duration` | Float | Minutes |
| `last_result` | Selection | Computed + custom search |
| `step_count` | Integer | Computed |
| `execution_count` | Integer | Computed |
| `change_summary` | Char | Stored with the next version |

**Constraint:** `unique (company_id, code)`.

`last_result` is computed from the latest result and supports search through a
SQL `DISTINCT ON (case_id)` query ordered by `write_date DESC, id DESC`. A case
without results behaves as `not_run`.

### 3.4 `qa.test.step`

| Field | Type | Notes |
| --- | --- | --- |
| `case_id` | Many2one `qa.test.case` | Required, cascade |
| `sequence` | Integer | Required |
| `action` | Text | Required |
| `input_data` | Text | |
| `expected_result` | Text | Required |
| `description` | Text | |
| `attachment_id` | Many2one `ir.attachment` | |
| `selector` | Char | CSS / XPath / test id |
| `automation_action` | Selection | goto / click / fill / select / check / assert_text / assert_visible / wait / custom |
| `timeout` | Integer | Seconds, default 30 |
| `company_id` | Many2one `res.company` | Related, stored |

### 3.5 `qa.test.data`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `code` | Char | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `case_id` | Many2one `qa.test.case` | Cascade |
| `data_type` | Selection | text / number / email / password / json / date / boolean / other |
| `value` | Text | |
| `description` | Text | |
| `is_sensitive` | Boolean | Masked in lists and audit logs |
| `masked_value` | Char | Computed |

### 3.6 `qa.test.case.version`

| Field | Type | Notes |
| --- | --- | --- |
| `case_id` | Many2one `qa.test.case` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `version` | Integer | Required, read-only |
| `name` | Char | Required |
| `description` | Html | |
| `preconditions` | Text | |
| `expected_result` | Text | |
| `test_data` | Text | |
| `steps_json` | Json | Immutable step snapshot |
| `change_summary` | Char | |
| `created_by_id` | Many2one `res.users` | Read-only |
| `is_current` | Boolean | Indexed |
| `state` | Selection | draft / approved / archived |
| `result_count` | Integer | Computed |
| `test_type`, `priority`, `severity` | Char | Snapshot of case metadata |

**Constraint:** `unique (case_id, version)`.

---

## 4. Execution models

### 4.1 `qa.test.run`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, default "New Test Run" |
| `reference` | Char | Read-only, indexed |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `website_id` | Many2one `qa.website` | Set null |
| `environment_id` | Many2one `qa.environment` | Set null |
| `suite_ids` | Many2many `qa.test.suite` | Via `qa_run_suite_rel` |
| `case_ids` | Many2many `qa.test.case` | Via `qa_run_case_rel` |
| `run_type` | Selection | manual / automated / scheduled / cicd |
| `framework` | Selection | manual / playwright / cypress / selenium / postman / k6 |
| `status` | Selection | draft / queued / running / completed / failed / cancelled |
| `priority` | Selection | 0–3 |
| `retries` | Integer | 0–10 |
| `parallelism` | Integer | |
| `timeout` | Integer | Seconds |
| `worker_id` | Many2one `qa.execution.worker` | Set null |
| `triggered_by_id` | Many2one `res.users` | |
| `started_at`, `finished_at` | Datetime | Read-only |
| `duration` | Float | Seconds |
| `branch`, `commit_sha`, `build_number` | Char | CI metadata |
| `idempotency_key` | Char | Unique per company, not copied |
| `notes` | Html | |
| `summary` | Text | Read-only |
| `result_ids` | One2many `qa.test.result` | Not copied |
| `log_ids` | One2many `qa.execution.log` | Not copied |
| `artifact_ids` | One2many `qa.test.artifact` | Not copied |
| `review_ids` | One2many `qa.review` | Not copied |
| `total_count`, `passed_count`, `failed_count`, `blocked_count`, `skipped_count`, `flaky_count`, `not_run_count` | Integer | Computed, stored |
| `pass_rate`, `progress` | Float | Computed, stored |
| `review_state` | Selection | not_requested / pending / approved / changes_requested |

**Constraint:** `unique (company_id, idempotency_key)`.

### 4.2 `qa.test.result`

| Field | Type | Notes |
| --- | --- | --- |
| `run_id` | Many2one `qa.test.run` | Required, cascade |
| `project_id` | Many2one `qa.project` | Related, stored |
| `company_id` | Many2one `res.company` | Related, stored |
| `case_id` | Many2one `qa.test.case` | Required, restrict |
| `case_version_id` | Many2one `qa.test.case.version` | Restrict |
| `sequence` | Integer | |
| `status` | Selection | not_run / passed / failed / blocked / skipped / flaky |
| `actual_result` | Text | |
| `comments` | Text | |
| `duration` | Float | Seconds |
| `started_at`, `finished_at` | Datetime | |
| `executed_by_id` | Many2one `res.users` | |
| `retry_count` | Integer | |
| `is_override` | Boolean | |
| `original_status` | Selection | Same values as status |
| `override_reason` | Text | Read-only |
| `override_by_id` | Many2one `res.users` | Read-only |
| `override_date` | Datetime | Read-only |
| `result_uid` | Char | UUID, unique, not copied |
| `step_execution_ids` | One2many `qa.step.execution` | |
| `log_ids` | One2many `qa.execution.log` | |
| `artifact_ids` | One2many `qa.test.artifact` | |
| `bug_ids` | One2many `qa.bug` | |
| `review_comment_ids` | One2many `qa.review.comment` | |
| `execution_type` | Selection | Related to run type, stored |

**Constraint:** `unique (result_uid)`.

### 4.3 `qa.step.execution`

| Field | Type | Notes |
| --- | --- | --- |
| `result_id` | Many2one `qa.test.result` | Required, cascade |
| `step_id` | Many2one `qa.test.step` | Set null |
| `sequence` | Integer | |
| `action` | Text | |
| `expected_result` | Text | |
| `status` | Selection | not_run / passed / failed / blocked / skipped |
| `actual_result` | Text | |
| `duration` | Float | Seconds |
| `screenshot_id` | Many2one `ir.attachment` | |
| `error_message` | Text | |
| `log` | Text | |
| `company_id` | Many2one `res.company` | Related, stored |

### 4.4 `qa.execution.log`

| Field | Type | Notes |
| --- | --- | --- |
| `run_id` | Many2one `qa.test.run` | Required, cascade |
| `result_id` | Many2one `qa.test.result` | Cascade |
| `level` | Selection | debug / info / warning / error |
| `message` | Text | Required |
| `source` | Char | Default "odoo" |
| `metadata_json` | Text | |
| `company_id` | Many2one `res.company` | Related, stored |

### 4.5 `qa.execution.worker`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `code` | Char | Required, unique per company |
| `token_hash` | Char | Read-only, admin-only group, not copied |
| `state` | Selection | offline / online / busy / disabled |
| `last_seen` | Datetime | Read-only |
| `hostname` | Char | Read-only |
| `frameworks` | Char | Comma separated |
| `max_concurrency` | Integer | |
| `active_jobs` | Integer | Read-only |
| `worker_version` | Char | |
| `company_id` | Many2one `res.company` | Required |
| `active` | Boolean | |
| `run_ids` | One2many `qa.test.run` | |

**Constraint:** `unique (company_id, code)`.

The token is generated once, hashed with SHA-256 before storage, and compared in
constant time. It is never stored in clear text.

### 4.6 `qa.test.artifact`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `run_id` | Many2one `qa.test.run` | Cascade |
| `result_id` | Many2one `qa.test.result` | Cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `artifact_type` | Selection | screenshot / trace / video / log / report / other |
| `file` | Binary | Attachment |
| `file_name` | Char | |
| `file_size` | Integer | Read-only |
| `mime_type` | Char | |
| `checksum` | Char | Read-only |
| `retention_until` | Date | |
| `description` | Text | |

---

## 5. Quality control models

### 5.1 `qa.review`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `run_id` | Many2one `qa.test.run` | Required, cascade |
| `project_id` | Many2one `qa.project` | Related, stored |
| `company_id` | Many2one `res.company` | Related, stored |
| `reviewer_id` | Many2one `res.users` | Required |
| `requested_by_id` | Many2one `res.users` | |
| `state` | Selection | pending / approved / changes_requested / cancelled |
| `decision_note` | Text | |
| `override_result` | Selection | none / passed / failed |
| `original_pass_rate` | Float | Read-only |
| `original_run_status` | Char | Read-only |
| `reviewed_at` | Datetime | Read-only |
| `due_date` | Date | |
| `comment_ids` | One2many `qa.review.comment` | |
| `history_ids` | One2many `qa.review.history` | |
| `blocking_comment_count`, `comment_count` | Integer | Computed |

### 5.2 `qa.review.comment`

| Field | Type | Notes |
| --- | --- | --- |
| `review_id` | Many2one `qa.review` | Required, cascade |
| `result_id` | Many2one `qa.test.result` | Cascade |
| `step_id` | Many2one `qa.step.execution` | Cascade |
| `author_id` | Many2one `res.users` | Required |
| `comment` | Text | Required |
| `is_blocking` | Boolean | |
| `company_id` | Many2one `res.company` | Related, stored |

### 5.3 `qa.review.history`

| Field | Type | Notes |
| --- | --- | --- |
| `review_id` | Many2one `qa.review` | Required, cascade |
| `action` | Char | Required |
| `from_state`, `to_state` | Char | |
| `user_id` | Many2one `res.users` | Required |
| `note` | Text | |
| `company_id` | Many2one `res.company` | Related, stored |

### 5.4 `qa.bug`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Title, required, tracked |
| `reference` | Char | Read-only, indexed |
| `description` | Html | |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `website_id`, `environment_id`, `module_id` | Many2one | Set null |
| `test_case_id`, `test_run_id`, `test_result_id` | Many2one | Set null |
| `severity` | Selection | low / medium / major / critical / blocker |
| `priority` | Selection | 0–3 |
| `developer_id` | Many2one `res.users` | |
| `reporter_id` | Many2one `res.users` | |
| `reproduction_steps` | Text | |
| `expected_result`, `actual_result` | Text | |
| `jira_id` | Char | External ID, not copied |
| `jira_url` | Char | |
| `status` | Selection | new / confirmed / in_progress / fixed / verified / closed / reopened / duplicate / wont_fix |
| `resolution` | Text | |
| `resolved_date` | Datetime | Read-only |
| `attachment_ids` | Many2many `ir.attachment` | |
| `related_bug_ids` | Many2many `qa.bug` | Via `qa_bug_related_rel` |
| `duplicate_of_id` | Many2one `qa.bug` | Set null |
| `comment_ids` | One2many `qa.bug.comment` | |
| `active` | Boolean | |
| `age_days` | Integer | Computed |

**Constraint:** `unique (company_id, reference)`.

### 5.5 `qa.bug.comment`

| Field | Type | Notes |
| --- | --- | --- |
| `bug_id` | Many2one `qa.bug` | Required, cascade |
| `author_id` | Many2one `res.users` | Required |
| `body` | Text | Required |
| `is_internal` | Boolean | |
| `company_id` | Many2one `res.company` | Related, stored |

---

## 6. Governance models

### 6.1 `qa.requirement`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required, tracked |
| `code` | Char | Required |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `company_id` | Many2one `res.company` | Related, stored |
| `module_id` | Many2one `qa.module` | Set null |
| `description` | Html | |
| `acceptance_criteria` | Text | |
| `priority` | Selection | 0–3 |
| `state` | Selection | draft / approved / implemented / verified / deprecated |
| `owner_id` | Many2one `res.users` | |
| `test_case_ids` | Many2many `qa.test.case` | Via `qa_requirement_case_rel` |
| `suite_ids` | Many2many `qa.test.suite` | Via `qa_requirement_suite_rel` |
| `bug_ids` | Many2many `qa.bug` | Via `qa_requirement_bug_rel` |
| `coverage_state` | Selection | uncovered / partial / covered |
| `coverage_percentage` | Float | Computed, stored |
| `case_count`, `defect_count` | Integer | Computed, stored |

**Constraint:** `unique (company_id, code)`.

### 6.2 `qa.report`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `report_type` | Selection | executive / project / execution / coverage / defect / regression / review / automation / team / traceability |
| `project_id` | Many2one `qa.project` | Cascade |
| `company_id` | Many2one `res.company` | Required |
| `date_from`, `date_to` | Date | Default last 30 days |
| `export_format` | Selection | csv / xlsx / json / pdf |
| `schedule` | Selection | none / daily / weekly / monthly |
| `recipients` | Char | Comma separated emails |
| `active` | Boolean | |
| `state` | Selection | draft / generated / error |
| `last_generated` | Datetime | Read-only |
| `next_run` | Datetime | |
| `attachment_id` | Many2one `ir.attachment` | Read-only |
| `error_message` | Text | Read-only |
| `row_count` | Integer | Read-only |
| `created_by_id` | Many2one `res.users` | |

### 6.3 `qa.import.history`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `project_id` | Many2one `qa.project` | Cascade |
| `company_id` | Many2one `res.company` | Required |
| `file_name` | Char | |
| `file_format` | Char | |
| `mode` | Selection | create / update / skip |
| `total_rows`, `created_count`, `updated_count`, `skipped_count`, `error_count` | Integer | |
| `errors_json` | Text | |
| `state` | Selection | draft / completed / partial / failed |
| `attachment_id` | Many2one `ir.attachment` | Error report |
| `user_id` | Many2one `res.users` | |
| `duration` | Float | |

### 6.4 `qa.script.generation`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `framework` | Selection | playwright / cypress / selenium / postman / k6 |
| `language` | Selection | javascript / typescript / python / java / json |
| `project_id` | Many2one `qa.project` | Required, cascade |
| `environment_id` | Many2one `qa.environment` | Set null |
| `company_id` | Many2one `res.company` | Related, stored |
| `suite_ids` | Many2many `qa.test.suite` | Via `qa_script_suite_rel` |
| `case_ids` | Many2many `qa.test.case` | Via `qa_script_case_rel` |
| `code` | Text | Read-only |
| `status` | Selection | draft / generated / error |
| `error_message` | Text | Read-only |
| `generated_at` | Datetime | Read-only |
| `created_by_id` | Many2one `res.users` | |
| `notes` | Text | |

### 6.5 `qa.integration`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `type` | Selection | jira / slack / github / gitlab / webhook / ai |
| `active` | Boolean | |
| `company_id` | Many2one `res.company` | Required |
| `base_url` | Char | Validated |
| `username` | Char | |
| `api_token` | Char | Admin-only group |
| `project_key` | Char | |
| `channel` | Char | |
| `webhook_url` | Char | Validated |
| `secret` | Char | Admin-only group |
| `jira_issue_type` | Char | Default Bug |
| `sync_enabled` | Boolean | |
| `last_sync` | Datetime | Read-only |
| `last_status` | Selection | unknown / ok / error |
| `last_error` | Text | Read-only |
| `log_ids` | One2many `qa.integration.log` | |

### 6.6 `qa.integration.log`

| Field | Type | Notes |
| --- | --- | --- |
| `integration_id` | Many2one `qa.integration` | Required, cascade |
| `operation` | Char | Required |
| `request_data` | Text | |
| `response_code` | Integer | |
| `response_body` | Text | |
| `success` | Boolean | |
| `error` | Text | |
| `duration` | Float | |
| `company_id` | Many2one `res.company` | Related, stored |

### 6.7 `qa.webhook`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `direction` | Selection | incoming / outgoing |
| `event_types` | Char | Comma separated, `*` for all |
| `target_url` | Char | Validated |
| `secret` | Char | Admin-only group |
| `active` | Boolean | |
| `company_id` | Many2one `res.company` | Required |
| `retry_count` | Integer | |
| `last_delivery` | Datetime | Read-only |
| `state` | Selection | active / error / disabled |
| `log_ids` | One2many `qa.webhook.log` | |
| `delivery_count` | Integer | Computed |

### 6.8 `qa.webhook.log`

| Field | Type | Notes |
| --- | --- | --- |
| `webhook_id` | Many2one `qa.webhook` | Cascade |
| `direction` | Selection | incoming / outgoing |
| `event` | Char | Indexed |
| `payload` | Text | |
| `response_code` | Integer | |
| `response_body` | Text | |
| `success` | Boolean | Indexed |
| `error` | Text | |
| `duration` | Float | |
| `company_id` | Many2one `res.company` | Indexed |

### 6.9 `qa.ai.config`

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Required |
| `provider` | Selection | openai / anthropic / azure / custom |
| `endpoint` | Char | Default OpenAI chat completions |
| `api_key` | Char | Admin-only group |
| `model` | Char | Default `gpt-4o-mini` |
| `active` | Boolean | |
| `allow_confidential` | Boolean | |
| `company_id` | Many2one `res.company` | Required |
| `last_status` | Selection | unknown / ok / error |
| `last_error` | Text | |

### 6.10 `qa.audit.log`

| Field | Type | Notes |
| --- | --- | --- |
| `user_id` | Many2one `res.users` | Required, indexed |
| `model_name` | Char | Required, indexed |
| `res_id` | Integer | Indexed |
| `res_name` | Char | |
| `operation` | Selection | create / write / unlink / action / override / login / other |
| `old_values` | Text | JSON |
| `new_values` | Text | JSON |
| `context_note` | Text | |
| `ip_address` | Char | |
| `company_id` | Many2one `res.company` | Indexed |

---

## 7. Abstract models

### 7.1 `qa.audit.mixin`

Adds audit behaviour to business models. It records create/write/unlink actions
with changed values and masks fields declared as sensitive. It is inherited by
projects, websites, environments, modules, teams, suites, cases, test data, runs,
results, reviews, bugs, requirements, integrations, webhooks and AI configs.

### 7.2 `qa.project.scope.mixin`

Provides `_qa_check_project_access(project)`:

- QA administrators and leads always pass.
- Otherwise the user must be a project member, the QA lead or the owner.

### 7.3 `qa.export.service` and `qa.script.generator`

Abstract model facades that expose the Python services through the ORM, so they
can be called from server actions and tests.

---

## 8. Indexes and performance

Important indexes:

- `company_id` on every company-scoped model.
- `project_id` on cases, runs, bugs, requirements, reports.
- `code`, `reference`, `result_uid`, `idempotency_key` unique or indexed.
- `qa.test.result.case_id`, `run_id`.
- `qa.test.case.version.is_current`.
- `qa.webhook.log.event`, `success`.

Aggregations use `_read_group` rather than loading records where possible.
`last_result` uses a single `DISTINCT ON` query. Job claiming uses
`FOR UPDATE SKIP LOCKED` to avoid worker contention.

---

## 9. Data retention

| Data | Retention |
| --- | --- |
| Business records | Until manually removed |
| Audit logs | Until manually removed |
| Reports | Attachments until deleted |
| Artifacts | `retention_until`, cleaned daily |
| Worker logs | Until manually removed |
| Integration/webhook logs | Until manually removed |

The artifact cron deletes expired binary content but keeps the record metadata
for traceability.
