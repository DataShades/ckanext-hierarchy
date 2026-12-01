from __future__ import annotations

from flask import Blueprint

import ckan.plugins.toolkit as tk
from ckan import model
from ckan.common import current_user

from ckanext.hierarchy import helpers

hierarchy = Blueprint("hierarchy", __name__)


@hierarchy.route("/hierarchy/children/<id>")
def children(id: str) -> str:
    """Render the direct children of a group, for the lazy tree."""
    group = model.Group.get(id)
    if group is None or group.state != "active":
        tk.abort(404, tk._("Group not found"))

    try:
        tk.check_access(
            "organization_list" if group.is_organization else "group_list",
            {"user": current_user.name},
        )
    except tk.NotAuthorized:
        tk.abort(403, tk._("Not authorized to see this page"))

    return tk.render(
        "hierarchy/snippets/tree_level.html",
        {
            "nodes": helpers.group_tree_level(group.type, group.id),
            "group_type": group.type,
            "use_longnames": tk.asbool(tk.request.args.get("longnames")),
        },
    )
