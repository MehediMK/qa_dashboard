# -*- coding: utf-8 -*-
"""Module lifecycle hooks."""
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Give the administrator access to the new application.

    Only the default administrator is touched, and only when the group is not
    already assigned, so re-installations and upgrades never remove roles that
    were configured manually.
    """
    admin = env.ref('base.user_admin', raise_if_not_found=False)
    group = env.ref('qa_dashboard.group_qa_admin', raise_if_not_found=False)
    if admin and group and group not in admin.group_ids:
        admin.write({'group_ids': [(4, group.id)]})
        _logger.info('QA Dashboard: granted QA Administrator to %s.', admin.login)
