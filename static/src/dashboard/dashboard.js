/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

const EMPTY_FILTERS = {
    project_id: "",
    website_id: "",
    environment_id: "",
    module_id: "",
    suite_id: "",
    engineer_id: "",
    test_type: "",
    run_status: "",
    date_from: "",
    date_to: "",
};

const STATUS_LABELS = {
    draft: "Draft",
    queued: "Queued",
    running: "Running",
    completed: "Completed",
    failed: "Failed",
    cancelled: "Cancelled",
};

const TEST_TYPES = [
    ["functional", "Functional"],
    ["ui", "UI"],
    ["api", "API"],
    ["integration", "Integration"],
    ["regression", "Regression"],
    ["smoke", "Smoke"],
    ["sanity", "Sanity"],
    ["security", "Security"],
    ["performance", "Performance"],
    ["accessibility", "Accessibility"],
    ["compatibility", "Compatibility"],
    ["exploratory", "Exploratory"],
];

const RUN_STATUSES = [
    ["draft", "Draft"],
    ["queued", "Queued"],
    ["running", "Running"],
    ["completed", "Completed"],
    ["failed", "Failed"],
    ["cancelled", "Cancelled"],
];

export class QaDashboard extends Component {
    static template = "qa_dashboard.Dashboard";
    static props = {
        action: { type: Object, optional: true },
        actionId: { type: Number, optional: true },
        className: { type: String, optional: true },
        globalState: { type: Object, optional: true },
        state: { type: Object, optional: true },
        resId: { type: [Number, Boolean], optional: true },
        updateActionState: { type: Function, optional: true },
    };

    setup() {
        this.qa = useService("qa_dashboard");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            loading: true,
            refreshing: false,
            error: null,
            data: null,
            filters: { ...EMPTY_FILTERS },
            autoRefresh: 0,
            lastUpdated: null,
        });
        this.timer = null;
        this.testTypes = TEST_TYPES;
        this.runStatuses = RUN_STATUSES;

        onWillStart(() => this.load());
        onWillUnmount(() => this.clearTimer());
    }

    // ------------------------------------------------------------------
    // Data loading
    // ------------------------------------------------------------------
    get activeFilters() {
        return Object.fromEntries(
            Object.entries(this.state.filters).filter(([, value]) => value !== "" && value != null)
        );
    }

    async load({ silent = false } = {}) {
        if (this.state.loading && silent) {
            return;
        }
        if (silent) {
            this.state.refreshing = true;
        } else {
            this.state.loading = true;
        }
        this.state.error = null;
        try {
            const data = await this.qa.fetchDashboard(this.activeFilters);
            this.state.data = data;
            this.state.lastUpdated = new Date();
        } catch (error) {
            this.state.error = error?.message || _t("Unable to load dashboard data.");
            if (!silent) {
                this.qa.notifyError(error);
            }
        } finally {
            this.state.loading = false;
            this.state.refreshing = false;
        }
    }

    async refresh() {
        await this.load({ silent: true });
    }

    async onFilterChange(ev) {
        const { name, value } = ev.target;
        this.state.filters[name] = value;
        await this.load();
    }

    async clearFilters() {
        this.state.filters = { ...EMPTY_FILTERS };
        await this.load();
    }

    // ------------------------------------------------------------------
    // Auto refresh
    // ------------------------------------------------------------------
    async onAutoRefreshChange(ev) {
        const seconds = Number(ev.target.value) || 0;
        this.state.autoRefresh = seconds;
        this.clearTimer();
        if (seconds > 0) {
            this.timer = browser.setInterval(() => this.load({ silent: true }), seconds * 1000);
        }
    }

    clearTimer() {
        if (this.timer) {
            browser.clearInterval(this.timer);
            this.timer = null;
        }
    }

    // ------------------------------------------------------------------
    // Presentation helpers
    // ------------------------------------------------------------------
    get kpis() {
        return this.state.data?.kpis || {};
    }

    get hasData() {
        return Boolean(this.state.data);
    }

    get lastUpdatedLabel() {
        if (!this.state.lastUpdated) {
            return "";
        }
        return this.state.lastUpdated.toLocaleTimeString();
    }

    get maxTrend() {
        const rows = this.state.data?.trend || [];
        return Math.max(1, ...rows.map((row) => this.trendTotal(row)));
    }

    get maxProjectTotal() {
        const rows = this.state.data?.project_comparison || [];
        return Math.max(1, ...rows.map((row) => row.total || 0));
    }

    get bugSeverityTotal() {
        const values = Object.values(this.state.data?.bug_severity || {});
        return Math.max(1, values.reduce((sum, value) => sum + value, 0));
    }

    get bugSeverityRows() {
        const labels = {
            blocker: _t("Blocker"),
            critical: _t("Critical"),
            major: _t("Major"),
            minor: _t("Minor"),
            unknown: _t("Unknown"),
        };
        return Object.entries(this.state.data?.bug_severity || {}).map(([key, value]) => ({
            key,
            label: labels[key] || key,
            value,
            percent: Math.round((value * 100) / this.bugSeverityTotal),
        }));
    }

    trendTotal(row) {
        return (
            (row.passed || 0) +
            (row.failed || 0) +
            (row.blocked || 0) +
            (row.flaky || 0) +
            (row.skipped || 0)
        );
    }

    trendBars(row) {
        const total = this.trendTotal(row);
        const height = Math.max(2, Math.round((total * 100) / this.maxTrend));
        const segment = (value) => (total ? Math.round((value * 100) / total) : 0);
        return {
            height: `${height}%`,
            passed: `${segment(row.passed)}%`,
            failed: `${segment(row.failed)}%`,
            blocked: `${segment(row.blocked)}%`,
            flaky: `${segment(row.flaky)}%`,
            skipped: `${segment(row.skipped)}%`,
        };
    }

    barWidth(value, total) {
        return `${Math.round(((value || 0) * 100) / Math.max(1, total))}%`;
    }

    passRateClass(value) {
        if (value >= 90) {
            return "o_qa_good";
        }
        if (value >= 70) {
            return "o_qa_warn";
        }
        return "o_qa_bad";
    }

    formatNumber(value, digits = 0) {
        const number = Number(value || 0);
        return number.toLocaleString(undefined, {
            minimumFractionDigits: digits,
            maximumFractionDigits: digits,
        });
    }

    formatPercent(value) {
        return `${this.formatNumber(value, 1)}%`;
    }

    formatDate(value) {
        if (!value) {
            return "—";
        }
        const date = new Date(String(value).replace(" ", "T") + "Z");
        return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
    }

    statusLabel(status) {
        return STATUS_LABELS[status] || status || "";
    }

    isSelected(value, filter) {
        return String(value) === String(filter);
    }

    // ------------------------------------------------------------------
    // Navigation
    // ------------------------------------------------------------------
    openRun(runId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "qa.test.run",
            res_id: runId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openModel(model, domain = []) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain,
            target: "current",
        });
    }

    openBugs() {
        this.openModel("qa.bug", [["status", "not in", ["closed", "verified", "duplicate", "wont_fix"]]]);
    }

    openPendingReviews() {
        this.openModel("qa.review", [["state", "=", "pending"]]);
    }

    openCases(filter = []) {
        this.openModel("qa.test.case", filter);
    }

    openFailedResults() {
        this.openModel("qa.test.result", [["status", "=", "failed"]]);
    }
}

registry.category("actions").add("qa_dashboard.dashboard", QaDashboard);
