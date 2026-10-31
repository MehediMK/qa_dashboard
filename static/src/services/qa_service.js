/** @odoo-module **/

import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

/**
 * Small client-side gateway around the QA JSON endpoints.  Keeping network
 * access in a service makes the dashboard components easy to test and lets
 * other QA widgets reuse the same data source.
 */
export const qaDashboardService = {
    dependencies: ["notification"],

    start(env, { notification }) {
        return {
            async fetchDashboard(filters = {}) {
                return rpc("/qa/api/dashboard", { filters });
            },

            async fetchRun(runId) {
                return rpc(`/qa/api/run/${runId}`, {});
            },

            notifyError(error) {
                notification.add(error?.message || String(error), {
                    type: "danger",
                    title: "QA Dashboard",
                });
            },
        };
    },
};

registry.category("services").add("qa_dashboard", qaDashboardService);
