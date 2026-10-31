# -*- coding: utf-8 -*-
from odoo import models

from ..services.export_service import QaExportService
from ..services.script_generator import QaScriptGenerator


class QaExportServiceModel(models.AbstractModel):
    _name = 'qa.export.service'
    _description = 'QA Export Service'

    def generate_report_data(self, report):
        return QaExportService(self.env).report_data(report)

    def render(self, data, export_format, name):
        return QaExportService(self.env).render(data, export_format, name)

    def zip_files(self, files):
        return QaExportService(self.env).zip_files(files)

    def export_records(self, model, domain, fields, export_format, name):
        return QaExportService(self.env).export_records(model, domain, fields, export_format, name)


class QaScriptGeneratorModel(models.AbstractModel):
    _name = 'qa.script.generator'
    _description = 'QA Script Generator Service'

    def generate(self, script):
        return QaScriptGenerator(self.env).generate(script)
