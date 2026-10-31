# -*- coding: utf-8 -*-
"""Report and export rendering services.

All figures are computed from Odoo records. The service never fabricates data
and always reports how many records were exported.
"""
import csv
import io
import json
import logging
import zipfile
from datetime import datetime

_logger = logging.getLogger(__name__)


class QaExportService:
    def __init__(self, env):
        self.env = env

    # ------------------------------------------------------------------
    # Report data collection
    # ------------------------------------------------------------------
    def report_data(self, report):
        report_type = report.report_type
        date_from = report.date_from
        date_to = report.date_to
        project = report.project_id
        # ``qa.project`` has no ``project_id`` field, so the project filter is
        # only applied to models that are attached to a project.
        project_domain = [('company_id', '=', report.company_id.id)]
        if project:
            project_domain.append(('id', '=', project.id))
        domain = [('company_id', '=', report.company_id.id)]
        if project:
            domain.append(('project_id', '=', project.id))
        result_domain = list(domain)
        if date_from:
            result_domain.append(('run_id.started_at', '>=', datetime.combine(date_from, datetime.min.time())))
        if date_to:
            result_domain.append(('run_id.started_at', '<=', datetime.combine(date_to, datetime.max.time())))

        if report_type == 'executive':
            return self._executive_data(report, project_domain, domain, result_domain)
        if report_type == 'project':
            return self._project_data(report, project_domain)
        if report_type == 'execution':
            return self._execution_data(report, domain)
        if report_type == 'coverage':
            return self._coverage_data(report, domain)
        if report_type == 'defect':
            return self._defect_data(report, domain)
        if report_type == 'regression':
            return self._regression_data(report, result_domain)
        if report_type == 'review':
            return self._review_data(report, domain)
        if report_type == 'automation':
            return self._automation_data(report, domain)
        if report_type == 'team':
            return self._team_data(report, domain)
        if report_type == 'traceability':
            return self._traceability_data(report, domain)
        raise ValueError(f'Unsupported report type: {report_type}')

    def _base(self, report, kpis=None, sections=None):
        sections = sections or []
        return {
            'title': report.name,
            'report_type': report.report_type,
            'generated_at': str(datetime.now()),
            'filters': {
                'project': report.project_id.display_name or 'All projects',
                'date_from': str(report.date_from or ''),
                'date_to': str(report.date_to or ''),
            },
            'kpis': kpis or [],
            'sections': sections,
            'row_count': sum(len(section['rows']) for section in sections),
        }

    def _executive_data(self, report, project_domain, domain, result_domain):
        Project = self.env['qa.project']
        Case = self.env['qa.test.case']
        Run = self.env['qa.test.run']
        Bug = self.env['qa.bug']
        Review = self.env['qa.review']
        projects = Project.search(project_domain)
        cases = Case.search(domain)
        runs = Run.search(domain + [('status', 'in', ('completed', 'failed'))])
        bugs = Bug.search(domain)
        reviews = Review.search(domain)
        results = self.env['qa.test.result'].search(result_domain)
        executed = results.filtered(lambda r: r.status != 'not_run')
        passed = results.filtered(lambda r: r.status == 'passed')
        kpis = [
            ('Projects', len(projects)),
            ('Test cases', len(cases)),
            ('Automated cases', len(cases.filtered(lambda c: c.automation_status == 'automated'))),
            ('Executions', len(runs)),
            ('Pass rate', f'{round(len(passed) * 100.0 / len(executed), 2) if executed else 0.0}%'),
            ('Open bugs', len(bugs.filtered(lambda b: b.status not in ('closed', 'verified', 'duplicate', 'wont_fix')))),
            ('Critical bugs', len(bugs.filtered(lambda b: b.severity in ('critical', 'blocker') and b.status not in ('closed', 'verified')))),
            ('Pending reviews', len(reviews.filtered(lambda r: r.state == 'pending'))),
        ]
        rows = []
        for proj in projects:
            proj_results = results.filtered(lambda r: r.project_id == proj)
            proj_executed = proj_results.filtered(lambda r: r.status != 'not_run')
            proj_passed = proj_results.filtered(lambda r: r.status == 'passed')
            rows.append([
                proj.name, proj.code, len(proj.test_case_ids),
                len(proj.test_run_ids), len(proj.bug_ids),
                round(len(proj_passed) * 100.0 / len(proj_executed), 2) if proj_executed else 0.0,
            ])
        sections = [{
            'name': 'Project Quality',
            'columns': ['Project', 'Reference', 'Test Cases', 'Runs', 'Bugs', 'Pass Rate (%)'],
            'rows': rows,
        }]
        return self._base(report, kpis, sections)

    def _project_data(self, report, project_domain):
        projects = self.env['qa.project'].search(project_domain)
        rows = []
        for proj in projects:
            rows.append([
                proj.name, proj.code, proj.status, proj.health,
                proj.owner_id.name or '', proj.qa_lead_id.name or '',
                len(proj.website_ids), len(proj.module_ids), len(proj.test_case_ids),
                len(proj.test_run_ids), len(proj.bug_ids), proj.pass_rate,
            ])
        return self._base(report, [('Projects', len(projects))], [{
            'name': 'Projects',
            'columns': ['Project', 'Reference', 'Status', 'Health', 'Owner', 'QA Lead',
                        'Websites', 'Modules', 'Cases', 'Runs', 'Bugs', 'Pass Rate (%)'],
            'rows': rows,
        }])

    def _execution_data(self, report, domain):
        runs = self.env['qa.test.run'].search(domain + [('status', '!=', 'draft')],
                                              order='create_date desc')
        rows = []
        for run in runs:
            rows.append([
                run.reference, run.name, run.project_id.name, run.run_type, run.framework,
                run.status, run.total_count, run.passed_count, run.failed_count,
                run.blocked_count, run.skipped_count, run.flaky_count, run.pass_rate,
                str(run.started_at or ''), str(run.finished_at or ''), run.duration,
            ])
        return self._base(report, [('Executions', len(runs))], [{
            'name': 'Executions',
            'columns': ['Reference', 'Name', 'Project', 'Type', 'Framework', 'Status',
                        'Total', 'Passed', 'Failed', 'Blocked', 'Skipped', 'Flaky',
                        'Pass Rate (%)', 'Started', 'Finished', 'Duration (s)'],
            'rows': rows,
        }])

    def _coverage_data(self, report, domain):
        cases = self.env['qa.test.case'].search(domain)
        rows = [[
            case.code, case.name, case.project_id.name, case.module_id.name or '',
            case.suite_id.name or '', case.test_type, case.priority, case.state,
            case.automation_status, case.step_count, case.last_result,
        ] for case in cases]
        return self._base(report, [('Test cases', len(cases))], [{
            'name': 'Test Case Coverage',
            'columns': ['Reference', 'Name', 'Project', 'Module', 'Suite', 'Type', 'Priority',
                        'State', 'Automation', 'Steps', 'Last Result'],
            'rows': rows,
        }])

    def _defect_data(self, report, domain):
        bugs = self.env['qa.bug'].search(domain, order='create_date desc')
        rows = [[
            bug.reference, bug.name, bug.project_id.name, bug.module_id.name or '',
            bug.severity, bug.priority, bug.status, bug.developer_id.name or '',
            bug.reporter_id.name or '', str(bug.create_date or ''),
            str(bug.resolved_date or ''), bug.jira_id or '',
        ] for bug in bugs]
        return self._base(report, [('Bugs', len(bugs))], [{
            'name': 'Defects',
            'columns': ['Reference', 'Title', 'Project', 'Module', 'Severity', 'Priority',
                        'Status', 'Developer', 'Reporter', 'Created', 'Resolved', 'Jira'],
            'rows': rows,
        }])

    def _regression_data(self, report, result_domain):
        results = self.env['qa.test.result'].search(
            result_domain + [('status', 'in', ('failed', 'flaky'))], order='create_date desc')
        rows = [[
            result.run_id.reference, result.case_id.code, result.case_id.name,
            result.project_id.name, result.status, result.actual_result or '',
            result.executed_by_id.name or '', str(result.finished_at or ''),
        ] for result in results]
        return self._base(report, [('Failing / flaky results', len(results))], [{
            'name': 'Regressions',
            'columns': ['Run', 'Case', 'Title', 'Project', 'Status', 'Actual Result',
                        'Executed By', 'Finished'],
            'rows': rows,
        }])

    def _review_data(self, report, domain):
        reviews = self.env['qa.review'].search(domain, order='create_date desc')
        rows = [[
            review.name, review.run_id.reference, review.project_id.name,
            review.reviewer_id.name or '', review.requested_by_id.name or '',
            review.state, review.original_pass_rate, str(review.reviewed_at or ''),
            review.decision_note or '',
        ] for review in reviews]
        return self._base(report, [('Reviews', len(reviews))], [{
            'name': 'Reviews',
            'columns': ['Review', 'Run', 'Project', 'Reviewer', 'Requested By', 'State',
                        'Pass Rate (%)', 'Reviewed At', 'Decision Note'],
            'rows': rows,
        }])

    def _automation_data(self, report, domain):
        cases = self.env['qa.test.case'].search(domain)
        rows = []
        for case in cases:
            rows.append([
                case.code, case.name, case.project_id.name, case.automation_status,
                case.automation_framework, case.test_type, case.state,
            ])
        automated = len(cases.filtered(lambda c: c.automation_status == 'automated'))
        kpis = [
            ('Total cases', len(cases)),
            ('Automated', automated),
            ('Automation coverage', f'{round(automated * 100.0 / len(cases), 2) if cases else 0.0}%'),
        ]
        return self._base(report, kpis, [{
            'name': 'Automation Coverage',
            'columns': ['Reference', 'Name', 'Project', 'Automation Status', 'Framework',
                        'Type', 'State'],
            'rows': rows,
        }])

    def _team_data(self, report, domain):
        users = self.env['res.users'].search([])
        rows = []
        for user in users:
            cases = self.env['qa.test.case'].search_count(domain + [('engineer_id', '=', user.id)])
            runs = self.env['qa.test.run'].search_count(domain + [('triggered_by_id', '=', user.id)])
            bugs = self.env['qa.bug'].search_count(domain + [('developer_id', '=', user.id)])
            reviews = self.env['qa.review'].search_count(domain + [('reviewer_id', '=', user.id)])
            if cases or runs or bugs or reviews:
                rows.append([user.name, cases, runs, bugs, reviews])
        return self._base(report, [('Team members with workload', len(rows))], [{
            'name': 'Team Workload',
            'columns': ['User', 'Assigned Cases', 'Runs Triggered', 'Assigned Bugs', 'Reviews'],
            'rows': rows,
        }])

    def _traceability_data(self, report, domain):
        requirements = self.env['qa.requirement'].search(domain)
        rows = [[
            req.code, req.name, req.project_id.name, req.module_id.name or '',
            req.state, req.case_count, req.coverage_state, req.coverage_percentage,
            req.defect_count,
        ] for req in requirements]
        covered = len(requirements.filtered(lambda r: r.coverage_state == 'covered'))
        return self._base(report, [
            ('Requirements', len(requirements)),
            ('Covered', covered),
            ('Uncovered', len(requirements.filtered(lambda r: r.coverage_state == 'uncovered'))),
            ('Failing', len(requirements.filtered(lambda r: r.coverage_state == 'failed'))),
        ], [{
            'name': 'Requirement Traceability',
            'columns': ['Reference', 'Requirement', 'Project', 'Module', 'State', 'Test Cases',
                        'Coverage State', 'Coverage (%)', 'Defects'],
            'rows': rows,
        }])

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def render(self, data, export_format, name):
        if export_format == 'json':
            return json.dumps(data, indent=2, default=str).encode()
        if export_format == 'csv':
            return self._render_csv(data)
        if export_format == 'xlsx':
            return self._render_xlsx(data)
        if export_format == 'pdf':
            return self._render_pdf(data)
        raise ValueError(f'Unsupported export format: {export_format}')

    def _render_csv(self, data):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([data['title']])
        writer.writerow(['Generated', data['generated_at']])
        for key, value in data['filters'].items():
            writer.writerow([key.replace('_', ' ').title(), value])
        writer.writerow([])
        if data.get('kpis'):
            writer.writerow(['KPI', 'Value'])
            for label, value in data['kpis']:
                writer.writerow([label, value])
            writer.writerow([])
        for section in data['sections']:
            writer.writerow([section['name']])
            writer.writerow(section['columns'])
            for row in section['rows']:
                writer.writerow(row)
            writer.writerow([])
        writer.writerow(['Exported rows', data.get('row_count', 0)])
        return output.getvalue().encode('utf-8-sig')

    def _render_xlsx(self, data):
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        workbook = Workbook()
        summary = workbook.active
        summary.title = 'Summary'
        summary.append([data['title']])
        summary['A1'].font = Font(bold=True, size=14)
        summary.append(['Generated', data['generated_at']])
        for key, value in data['filters'].items():
            summary.append([key.replace('_', ' ').title(), value])
        summary.append([])
        if data.get('kpis'):
            summary.append(['KPI', 'Value'])
            for label, value in data['kpis']:
                summary.append([label, value])
        summary.append([])
        summary.append(['Exported rows', data.get('row_count', 0)])
        for section in data['sections']:
            sheet = workbook.create_sheet(section['name'][:31])
            sheet.append(section['columns'])
            for cell in sheet[1]:
                cell.font = Font(bold=True, color='FFFFFF')
                cell.fill = PatternFill('solid', fgColor='4F46E5')
            for row in section['rows']:
                sheet.append(row)
            for column in sheet.columns:
                max_length = max((len(str(c.value or '')) for c in column), default=10)
                sheet.column_dimensions[column[0].column_letter].width = min(max_length + 2, 60)
        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def _render_pdf(self, data):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), title=data['title'])
        styles = getSampleStyleSheet()
        story = [Paragraph(data['title'], styles['Title']), Spacer(1, 12)]
        story.append(Paragraph(f'Generated: {data["generated_at"]}', styles['Normal']))
        for key, value in data['filters'].items():
            story.append(Paragraph(f'{key.replace("_", " ").title()}: {value}', styles['Normal']))
        story.append(Spacer(1, 12))
        if data.get('kpis'):
            kpi_table = Table([[str(label), str(value)] for label, value in data['kpis']],
                              colWidths=[220, 160])
            kpi_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ]))
            story.extend([kpi_table, Spacer(1, 16)])
        for section in data['sections']:
            story.append(Paragraph(section['name'], styles['Heading2']))
            table_data = [section['columns']] + [[str(cell) for cell in row] for row in section['rows']]
            if len(table_data) > 1:
                table = Table(table_data, repeatRows=1)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTSIZE', (0, 0), (-1, -1), 7),
                    ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#CBD5E1')),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ]))
                story.extend([table, Spacer(1, 12)])
            else:
                story.append(Paragraph('No records match the selected filters.', styles['Italic']))
        story.append(Paragraph(f'Exported rows: {data.get("row_count", 0)}', styles['Normal']))
        doc.build(story)
        return buffer.getvalue()

    def zip_files(self, files):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
            for name, content in files:
                archive.writestr(name, content)
        return buffer.getvalue()

    # ------------------------------------------------------------------
    # Model data export (Export Center)
    # ------------------------------------------------------------------
    def export_records(self, model, domain, fields, export_format, name):
        records = self.env[model].search(domain)
        rows = []
        for record in records:
            row = []
            for field_name in fields:
                value = record[field_name]
                if hasattr(value, 'display_name'):
                    value = value.display_name
                elif hasattr(value, 'ids'):
                    value = ', '.join(value.mapped('display_name'))
                row.append(value if value is not None else '')
            rows.append(row)
        data = {
            'title': name,
            'report_type': 'model_export',
            'generated_at': str(datetime.now()),
            'filters': {'model': model, 'records': len(records)},
            'kpis': [('Records', len(records))],
            'sections': [{'name': model, 'columns': list(fields), 'rows': rows}],
            'row_count': len(rows),
        }
        return self.render(data, export_format, name)
