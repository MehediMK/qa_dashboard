# -*- coding: utf-8 -*-
"""Generate real automation scripts from test case steps.

Steps that cannot be translated safely are emitted as TODO comments together
with the original manual instruction; no placeholder test bodies are created.
"""
import json


class QaScriptGenerator:
    def __init__(self, env):
        self.env = env

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _cases(self, script):
        cases = (script.case_ids | script.suite_ids.mapped('case_ids')).filtered('active')
        if not cases:
            raise ValueError('Select at least one test case or suite.')
        return cases

    def _steps(self, case):
        version = case.current_version_id
        if version and version.steps_json:
            return version.steps_json
        return [{
            'sequence': step.sequence,
            'action': step.action,
            'input_data': step.input_data,
            'expected_result': step.expected_result,
            'description': step.description,
            'selector': step.selector,
            'automation_action': step.automation_action,
            'timeout': step.timeout,
        } for step in case.step_ids.sorted('sequence')]

    def _base_url(self, script):
        if script.environment_id and script.environment_id.base_url:
            return script.environment_id.base_url.rstrip('/')
        website = script.project_id.website_ids[:1]
        if website and website.base_url:
            return website.base_url.rstrip('/')
        return 'https://example.invalid'

    @staticmethod
    def _js(value):
        return json.dumps(value or '')

    @staticmethod
    def _py(value):
        return repr(value or '')

    @staticmethod
    def _java(value):
        return json.dumps(value or '')

    @staticmethod
    def _comment(text, prefix='//'):
        return '\n'.join(f'{prefix} {line}' for line in str(text or '').splitlines())

    # ------------------------------------------------------------------
    # Dispatch
    # ------------------------------------------------------------------
    def generate(self, script):
        framework = script.framework
        language = script.language
        if framework == 'playwright':
            return self._playwright(script, language)
        if framework == 'cypress':
            return self._cypress(script)
        if framework == 'selenium':
            return self._selenium(script, language)
        if framework == 'postman':
            return self._postman(script)
        if framework == 'k6':
            return self._k6(script)
        raise ValueError(f'Unsupported framework: {framework}')

    # ------------------------------------------------------------------
    # Playwright
    # ------------------------------------------------------------------
    def _playwright_step(self, step, indent='    '):
        action = step.get('automation_action') or 'custom'
        selector = step.get('selector') or ''
        value = step.get('input_data') or ''
        expected = step.get('expected_result') or ''
        timeout = int(step.get('timeout') or 30) * 1000
        manual = f"{step.get('sequence')}. {step.get('action')} -> {expected}"
        if action == 'goto' and selector:
            return f"{indent}await page.goto({self._js(selector)});"
        if action == 'click' and selector:
            return f"{indent}await page.locator({self._js(selector)}).click();"
        if action == 'fill' and selector:
            return f"{indent}await page.locator({self._js(selector)}).fill({self._js(value)});"
        if action == 'select' and selector:
            return f"{indent}await page.locator({self._js(selector)}).selectOption({self._js(value)});"
        if action == 'check' and selector:
            return f"{indent}await page.locator({self._js(selector)}).check();"
        if action == 'assert_text' and selector:
            return f"{indent}await expect(page.locator({self._js(selector)})).toContainText({self._js(expected)});"
        if action == 'assert_visible' and selector:
            return f"{indent}await expect(page.locator({self._js(selector)})).toBeVisible();"
        if action == 'wait':
            return f"{indent}await page.waitForTimeout({timeout});"
        return (
            f"{indent}// TODO: translate this manual step manually.\n"
            f"{indent}// Manual step: {manual}\n"
            f"{indent}// Selector: {selector or 'not configured'}"
        )

    def _playwright(self, script, language):
        cases = self._cases(script)
        base_url = self._base_url(script)
        is_ts = language == 'typescript'
        lines = []
        if is_ts:
            lines.append("import { test, expect } from '@playwright/test';")
        else:
            lines.append("const { test, expect } = require('@playwright/test');")
        lines.extend([
            '',
            f"const BASE_URL = process.env.BASE_URL || {self._js(base_url)};",
            '',
            '// Authentication fixture: configure storageState in playwright.config or a fixture.',
            '',
        ])
        for case in cases:
            lines.append(f"test.describe({self._js(case.code + ' - ' + case.name)}, () => {{")
            lines.append(f"  test({self._js(case.name)}, async ({{ page }}) => {{")
            lines.append('    await page.goto(BASE_URL);')
            if case.preconditions:
                lines.append(f"    // Preconditions: {case.preconditions.splitlines()[0] if case.preconditions.splitlines() else ''}")
            for step in self._steps(case):
                lines.append(self._playwright_step(step, '    '))
            if case.expected_result:
                lines.append(f"    // Expected final result: {case.expected_result.splitlines()[0] if case.expected_result.splitlines() else ''}")
            lines.append('  });')
            lines.append('});')
            lines.append('')
        return '\n'.join(lines)

    # ------------------------------------------------------------------
    # Cypress
    # ------------------------------------------------------------------
    def _cypress_step(self, step):
        action = step.get('automation_action') or 'custom'
        selector = step.get('selector') or ''
        value = step.get('input_data') or ''
        expected = step.get('expected_result') or ''
        manual = f"{step.get('sequence')}. {step.get('action')} -> {expected}"
        if action == 'goto' and selector:
            return f"      cy.visit({self._js(selector)});"
        if action == 'click' and selector:
            return f"      cy.get({self._js(selector)}).click();"
        if action == 'fill' and selector:
            return f"      cy.get({self._js(selector)}).clear().type({self._js(value)});"
        if action == 'select' and selector:
            return f"      cy.get({self._js(selector)}).select({self._js(value)});"
        if action == 'check' and selector:
            return f"      cy.get({self._js(selector)}).check();"
        if action == 'assert_text' and selector:
            return f"      cy.get({self._js(selector)}).should('contain.text', {self._js(expected)});"
        if action == 'assert_visible' and selector:
            return f"      cy.get({self._js(selector)}).should('be.visible');"
        if action == 'wait':
            return f"      cy.wait({int(step.get('timeout') or 30) * 1000});"
        return (
            f"      // TODO: translate this manual step manually.\n"
            f"      // Manual step: {manual}\n"
            f"      // Selector: {selector or 'not configured'}"
        )

    def _cypress(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        lines = [f"const BASE_URL = Cypress.env('BASE_URL') || {self._js(base_url)};", '']
        for case in cases:
            lines.append(f"describe({self._js(case.code + ' - ' + case.name)}, () => {{")
            lines.append(f"  it({self._js(case.name)}, () => {{")
            lines.append('    cy.visit(BASE_URL);')
            for step in self._steps(case):
                lines.append(self._cypress_step(step))
            lines.append('  });')
            lines.append('});')
            lines.append('')
        return '\n'.join(lines)

    # ------------------------------------------------------------------
    # Selenium
    # ------------------------------------------------------------------
    def _selenium_python(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        lines = [
            'from selenium import webdriver',
            'from selenium.webdriver.common.by import By',
            'from selenium.webdriver.support.ui import WebDriverWait',
            'from selenium.webdriver.support import expected_conditions as EC',
            '',
            f"BASE_URL = {self._py(base_url)}",
            '',
            '',
            'def test_cases():',
            '    driver = webdriver.Chrome()',
            '    wait = WebDriverWait(driver, 30)',
            '    try:',
        ]
        for case in cases:
            lines.append(f"        # {case.code} - {case.name}")
            lines.append('        driver.get(BASE_URL)')
            for step in self._steps(case):
                action = step.get('automation_action') or 'custom'
                selector = step.get('selector') or ''
                value = step.get('input_data') or ''
                expected = step.get('expected_result') or ''
                manual = f"{step.get('sequence')}. {step.get('action')} -> {expected}"
                if action == 'goto' and selector:
                    lines.append(f"        driver.get({self._py(selector)})")
                elif action == 'click' and selector:
                    lines.append(f"        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, {self._py(selector)}))).click()")
                elif action == 'fill' and selector:
                    lines.append(f"        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, {self._py(selector)}))).send_keys({self._py(value)})")
                elif action == 'assert_text' and selector:
                    lines.append(f"        assert {self._py(expected)} in driver.find_element(By.CSS_SELECTOR, {self._py(selector)}).text")
                elif action == 'assert_visible' and selector:
                    lines.append(f"        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, {self._py(selector)})))")
                else:
                    lines.append(f"        # TODO: translate manually: {manual}")
            lines.append('')
        lines.extend([
            '    finally:',
            '        driver.quit()',
            '',
            '',
            "if __name__ == '__main__':",
            '    test_cases()',
        ])
        return '\n'.join(lines)

    def _selenium_java(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        lines = [
            'import org.openqa.selenium.By;',
            'import org.openqa.selenium.WebDriver;',
            'import org.openqa.selenium.chrome.ChromeDriver;',
            'import org.openqa.selenium.support.ui.ExpectedConditions;',
            'import org.openqa.selenium.support.ui.WebDriverWait;',
            'import java.time.Duration;',
            '',
            'public class QaGeneratedTest {',
            f'    private static final String BASE_URL = {self._java(base_url)};',
            '',
            '    public static void main(String[] args) {',
            '        WebDriver driver = new ChromeDriver();',
            '        WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(30));',
            '        try {',
        ]
        for case in cases:
            lines.append(f'            // {case.code} - {case.name}')
            lines.append('            driver.get(BASE_URL);')
            for step in self._steps(case):
                action = step.get('automation_action') or 'custom'
                selector = step.get('selector') or ''
                value = step.get('input_data') or ''
                expected = step.get('expected_result') or ''
                if action == 'goto' and selector:
                    lines.append(f'            driver.get({self._java(selector)});')
                elif action == 'click' and selector:
                    lines.append(f'            wait.until(ExpectedConditions.elementToBeClickable(By.cssSelector({self._java(selector)}))).click();')
                elif action == 'fill' and selector:
                    lines.append(f'            wait.until(ExpectedConditions.visibilityOfElementLocated(By.cssSelector({self._java(selector)}))).sendKeys({self._java(value)});')
                elif action == 'assert_text' and selector:
                    lines.append(f'            if (!driver.findElement(By.cssSelector({self._java(selector)})).getText().contains({self._java(expected)})) throw new AssertionError("Expected text not found");')
                else:
                    lines.append(f'            // TODO: translate manually: {step.get("sequence")}. {step.get("action")}')
            lines.append('')
        lines.extend([
            '        } finally {',
            '            driver.quit();',
            '        }',
            '    }',
            '}',
        ])
        return '\n'.join(lines)

    def _selenium_js(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        lines = [
            "const { Builder, By, until } = require('selenium-webdriver');",
            '',
            f"const BASE_URL = process.env.BASE_URL || {self._js(base_url)};",
            '',
            'async function run() {',
            '  const driver = await new Builder().forBrowser("chrome").build();',
            '  try {',
        ]
        for case in cases:
            lines.append(f'    // {case.code} - {case.name}')
            lines.append('    await driver.get(BASE_URL);')
            for step in self._steps(case):
                action = step.get('automation_action') or 'custom'
                selector = step.get('selector') or ''
                value = step.get('input_data') or ''
                if action == 'goto' and selector:
                    lines.append(f'    await driver.get({self._js(selector)});')
                elif action == 'click' and selector:
                    lines.append(f'    await (await driver.findElement(By.css({self._js(selector)}))).click();')
                elif action == 'fill' and selector:
                    lines.append(f'    await (await driver.findElement(By.css({self._js(selector)}))).sendKeys({self._js(value)});')
                else:
                    lines.append(f'    // TODO: translate manually: {step.get("sequence")}. {step.get("action")}')
            lines.append('')
        lines.extend([
            '  } finally {',
            '    await driver.quit();',
            '  }',
            '}',
            '',
            'run().catch(console.error);',
        ])
        return '\n'.join(lines)

    def _selenium(self, script, language):
        if language == 'python':
            return self._selenium_python(script)
        if language == 'java':
            return self._selenium_java(script)
        return self._selenium_js(script)

    # ------------------------------------------------------------------
    # Postman / Newman
    # ------------------------------------------------------------------
    def _postman(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        items = []
        for case in cases:
            requests = []
            for step in self._steps(case):
                action = step.get('automation_action') or 'custom'
                selector = step.get('selector') or ''
                value = step.get('input_data') or ''
                url = selector if selector.startswith('http') else '{{baseUrl}}'
                method = 'GET'
                body = None
                if action == 'fill':
                    method = 'POST'
                    body = {'mode': 'raw', 'raw': value,
                            'options': {'raw': {'language': 'json'}}}
                requests.append({
                    'name': f"{step.get('sequence')}. {step.get('action')}",
                    'request': {
                        'method': method,
                        'header': [{'key': 'Content-Type', 'value': 'application/json'}],
                        'url': {'raw': url, 'host': [url]},
                        **({'body': body} if body else {}),
                        'description': f"Expected: {step.get('expected_result') or ''}\n"
                                       f"Manual action: {step.get('action') or ''}",
                    },
                    'event': [{
                        'listen': 'test',
                        'script': {'type': 'text/javascript', 'exec': [
                            f"pm.test({self._js(step.get('expected_result') or 'Step completed')}, function () {{",
                            '    pm.response.to.not.be.error;',
                            '});',
                        ]},
                    }],
                })
            items.append({
                'name': f'{case.code} - {case.name}',
                'item': requests,
                'description': case.description or '',
            })
        collection = {
            'info': {
                'name': script.name,
                'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
            },
            'variable': [{'key': 'baseUrl', 'value': base_url}],
            'item': items,
        }
        return json.dumps(collection, indent=2)

    # ------------------------------------------------------------------
    # k6
    # ------------------------------------------------------------------
    def _k6(self, script):
        cases = self._cases(script)
        base_url = self._base_url(script)
        lines = [
            "import http from 'k6/http';",
            "import { check, sleep } from 'k6';",
            '',
            'export const options = {',
            '  vus: 10,',
            "  duration: '1m',",
            '  thresholds: {',
            "    http_req_failed: ['rate<0.01'],",
            "    http_req_duration: ['p(95)<500'],",
            '  },',
            '};',
            '',
            f"const BASE_URL = __ENV.BASE_URL || {self._js(base_url)};",
            '',
            'export default function () {',
        ]
        for case in cases:
            lines.append(f'  // {case.code} - {case.name}')
            for step in self._steps(case):
                selector = step.get('selector') or ''
                url = selector if selector.startswith('http') else '${BASE_URL}'
                if not url.startswith('http'):
                    url = '`${BASE_URL}`'
                else:
                    url = self._js(url)
                action = step.get('automation_action') or 'custom'
                if action == 'fill':
                    lines.append(f"  const response_{step.get('sequence')} = http.post({url}, {self._js(step.get('input_data') or '')}, {{ headers: {{ 'Content-Type': 'application/json' }} }});")
                elif action in ('goto', 'click', 'assert_visible', 'assert_text'):
                    lines.append(f"  const response_{step.get('sequence')} = http.get({url});")
                else:
                    lines.append(f"  // TODO: map manual step to an HTTP call: {step.get('sequence')}. {step.get('action')}")
                    continue
                lines.append(f"  check(response_{step.get('sequence')}, {{ 'step {step.get('sequence')}': (r) => r.status < 400 }});")
            lines.append('  sleep(1);')
        lines.extend(['}', ''])
        return '\n'.join(lines)
