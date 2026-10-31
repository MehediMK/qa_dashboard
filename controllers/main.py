# -*- coding: utf-8 -*-
import json
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class QaMainController(http.Controller):

    @http.route('/qa/health', type='http', auth='none', methods=['GET'], csrf=False)
    def health(self, **kwargs):
        return request.make_json_response({
            'status': 'ok',
            'module': 'qa_dashboard',
            'version': '19.0.1.0.0',
        })

    @http.route('/qa/api/version', type='http', auth='none', methods=['GET'], csrf=False)
    def version(self, **kwargs):
        return request.make_json_response({
            'module': 'qa_dashboard',
            'odoo': request.env['ir.module.module'].sudo().search(
                [('name', '=', 'base')], limit=1).latest_version or '',
        })

    @http.route('/qa/download/<int:attachment_id>', type='http', auth='user', methods=['GET'])
    def download(self, attachment_id, **kwargs):
        attachment = request.env['ir.attachment'].browse(attachment_id)
        if not attachment.exists():
            return request.not_found()
        if attachment.res_model and attachment.res_id:
            record = request.env[attachment.res_model].browse(attachment.res_id)
            if record.exists():
                record.check_access('read')
        return attachment._to_http_stream().get_response(as_attachment=True)
