# -*- coding: utf-8 -*-
import json
import logging

from odoo import api, models

_logger = logging.getLogger(__name__)

SENSITIVE_MARKERS = ('password', 'token', 'secret', 'api_key', 'private_key', 'access_key')


class QaAuditMixin(models.AbstractModel):
    """Adds an immutable audit trail to selected QA models.

    Only explicitly whitelisted fields are logged. Fields whose name looks like
    a credential are always excluded so secrets never reach the audit log.
    """
    _name = 'qa.audit.mixin'
    _description = 'QA Audit Mixin'

    _qa_audit_fields = ()
    _qa_audit_model_label = None

    def _qa_audit_field_names(self):
        if self._qa_audit_fields:
            return list(self._qa_audit_fields)
        return [
            fname for fname, field in self._fields.items()
            if field.store and not field.compute and not field.related
            and fname not in ('create_uid', 'create_date', 'write_uid', 'write_date',
                              'display_name', '__last_update')
        ]

    def _qa_audit_is_sensitive(self, fname):
        lowered = fname.lower()
        return any(marker in lowered for marker in SENSITIVE_MARKERS)

    def _qa_serialize_audit(self, values):
        result = {}
        for fname, value in values.items():
            if self._qa_audit_is_sensitive(fname):
                continue
            field = self._fields.get(fname)
            if field is None:
                continue
            if field.type == 'many2one':
                result[fname] = value.id if hasattr(value, 'id') else value
            elif field.type in ('one2many', 'many2many'):
                result[fname] = sorted(value.ids) if hasattr(value, 'ids') else value
            elif field.type in ('datetime', 'date'):
                result[fname] = str(value) if value else False
            elif field.type == 'binary':
                result[fname] = '<binary>'
            else:
                result[fname] = value
        try:
            return json.dumps(result, default=str, sort_keys=True)
        except Exception:  # pragma: no cover - defensive
            return json.dumps({k: str(v) for k, v in result.items()}, sort_keys=True)

    def _qa_audit_log(self, operation, old_values=None, new_values=None, res_id=None):
        if self.env.context.get('qa_no_audit'):
            return
        if 'qa.audit.log' not in self.env:
            return
        note = self.env.context.get('qa_audit_note')
        for record in self:
            try:
                self.env['qa.audit.log'].sudo().create({
                    'user_id': self.env.uid,
                    'model_name': record._name,
                    'res_id': res_id or record.id,
                    'res_name': record.display_name if record.id else (new_values or {}).get('name'),
                    'operation': operation,
                    'old_values': old_values,
                    'new_values': new_values,
                    'context_note': note,
                    'company_id': record.company_id.id if 'company_id' in record._fields and record.company_id else self.env.company.id,
                })
            except Exception:  # never break a business transaction because of auditing
                _logger.exception('Unable to write QA audit log for %s %s', record._name, record.id)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get('qa_no_audit'):
            fields_to_log = self._qa_audit_field_names()
            for record in records:
                values = {f: record[f] for f in fields_to_log if f in record._fields}
                record._qa_audit_log('create', new_values=record._qa_serialize_audit(values))
        return records

    def write(self, vals):
        fields_to_log = [f for f in vals if f in self._qa_audit_field_names()]
        old_values = {}
        if fields_to_log and not self.env.context.get('qa_no_audit'):
            for record in self:
                old_values[record.id] = record._qa_serialize_audit(
                    {f: record[f] for f in fields_to_log if f in record._fields}
                )
        result = super().write(vals)
        if fields_to_log and not self.env.context.get('qa_no_audit'):
            for record in self:
                record._qa_audit_log(
                    'write',
                    old_values=old_values.get(record.id),
                    new_values=record._qa_serialize_audit(
                        {f: record[f] for f in fields_to_log if f in record._fields}
                    ),
                )
        return result

    def unlink(self):
        if not self.env.context.get('qa_no_audit'):
            for record in self:
                record._qa_audit_log('unlink', old_values=record._qa_serialize_audit(
                    {f: record[f] for f in self._qa_audit_field_names() if f in record._fields}
                ))
        return super().unlink()


class QaProjectScopeMixin(models.AbstractModel):
    """Shared helper used by records that belong to a QA project."""
    _name = 'qa.project.scope.mixin'
    _description = 'QA Project Scope Mixin'

    def _qa_check_project_access(self, project):
        user = self.env.user
        if user.has_group('qa_dashboard.group_qa_admin') or user.has_group('qa_dashboard.group_qa_lead'):
            return True
        if not project:
            return False
        return (
            user in project.member_user_ids
            or project.qa_lead_id == user
            or project.owner_id == user
        )
