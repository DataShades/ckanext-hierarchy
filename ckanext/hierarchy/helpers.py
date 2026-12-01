from __future__ import annotations

from typing import Any

import ckan.plugins as p
from ckan import model
from ckan.common import request


def group_tree(organizations: list[dict[str, Any]] | None = None, type_: str = "organization") -> list[dict[str, Any]]:
    full_tree_list = p.toolkit.get_action("group_tree")({}, {"type": type_})

    if not organizations:
        return full_tree_list
    return group_tree_filter(organizations, full_tree_list)


def group_tree_filter(
    organizations: list[dict[str, Any]],
    group_tree_list: list[dict[str, Any]],
    highlight: bool = False,
) -> list[dict[str, Any]]:
    # this method leaves only the sections of the tree corresponding to the
    # list since it was developed for the users, all children organizations
    # from the organizations in the list are included
    def traverse_select_highlighted(
        group_tree: dict[str, Any], selection: list[dict[str, Any]], highlight: bool = False
    ) -> None:
        # add highlighted branches to the filtered tree
        if group_tree["highlighted"]:
            # add to the selection and remove highlighting if necessary
            if highlight:
                selection += [group_tree]
            else:
                selection += group_tree_highlight([], [group_tree])
        else:
            # check if there is any highlighted child tree
            for child in group_tree.get("children", []):
                traverse_select_highlighted(child, selection)

    filtered_tree = []
    # first highlights all the organizations from the list in the three
    for group in group_tree_highlight(organizations, group_tree_list):
        traverse_select_highlighted(group, filtered_tree, highlight)

    return filtered_tree


def group_tree_section(
    id_: str, type_: str = "organization", include_parents: bool = True, include_siblings: bool = True
) -> dict[str, Any]:
    return p.toolkit.get_action("group_tree_section")(
        {"include_parents": include_parents, "include_siblings": include_siblings},
        {
            "id": id_,
            "type": type_,
        },
    )


def _get_action_name(group_id: str) -> str:
    model_obj = model.Group.get(group_id)
    return "organization_show" if model_obj.is_organization else "group_show"


def group_tree_parents(id_: str) -> list[dict[str, Any]]:
    action_name = _get_action_name(id_)
    data_dict = {
        "id": id_,
        "include_dataset_count": False,
        "include_users": False,
        "include_followers": False,
        "include_tags": False,
    }
    tree_node = p.toolkit.get_action(action_name)({}, data_dict)
    if tree_node["groups"]:
        parent_id = tree_node["groups"][0]["name"]
        parent_node = p.toolkit.get_action(action_name)({}, {"id": parent_id})
        return group_tree_parents(parent_id) + [parent_node]
    return []


def group_tree_get_longname(id_: str, default: str = "", type_: str = "organization") -> str:
    action_name = _get_action_name(id_)
    data_dict = {
        "id": id_,
        "include_dataset_count": False,
        "include_users": False,
        "include_followers": False,
        "include_tags": False,
    }
    tree_node = p.toolkit.get_action(action_name)({}, data_dict)
    longname = tree_node.get("longname", default)
    if not longname:
        return default
    return longname


def group_tree_highlight(
    organizations: list[dict[str, Any]], group_tree_list: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    def traverse_highlight(group_tree: dict[str, Any], name_list: list[str | None]) -> None:
        if group_tree.get("name", "") in name_list:
            group_tree["highlighted"] = True
        else:
            group_tree["highlighted"] = False
        for child in group_tree.get("children", []):
            traverse_highlight(child, name_list)

    selected_names = [o.get("name", None) for o in organizations]

    for group in group_tree_list:
        traverse_highlight(group, selected_names)
    return group_tree_list


def get_allowable_parent_groups(group_id: str | None) -> list[model.Group]:
    if group_id:
        group = model.Group.get(group_id)
        allowable_parent_groups = group.groups_allowed_to_be_its_parent(type=group.type)
    else:
        allowable_parent_groups = model.Group.all(group_type=p.toolkit.get_endpoint()[0])
    return allowable_parent_groups


def is_include_children_selected() -> bool:
    return bool(request.args.get("include_children"))


def group_tree_level(type_: str = "organization", parent_id: str | None = None) -> list[dict[str, Any]]:
    """Returns one level of the group tree, sorted by title.

    Top-level groups when `parent_id` is not set, otherwise the direct children
    of that group. Each node says whether it has children of its own, so a tree
    can load the next level only when it's opened. Two queries, whatever the
    size of the level.
    """
    if parent_id is None:
        groups = model.Group.get_top_level_groups(type=type_)
    else:
        groups = (
            model.Session.query(model.Group)
            .join(model.Member, model.Member.group_id == model.Group.id)
            .filter(
                model.Member.table_id == parent_id,
                model.Member.table_name == "group",
                model.Member.state == "active",
                model.Group.state == "active",
                model.Group.type == type_,
            )
            .order_by(model.Group.title)
            .all()
        )

    ids = [group.id for group in groups]
    with_children = set()
    if ids:
        with_children = {
            parent
            for (parent,) in model.Session.query(model.Member.table_id)
            .join(model.Group, model.Group.id == model.Member.group_id)
            .filter(
                model.Member.table_id.in_(ids),
                model.Member.table_name == "group",
                model.Member.state == "active",
                model.Group.state == "active",
                model.Group.type == type_,
            )
            .distinct()
        }

    return [
        {
            "id": group.id,
            "name": group.name,
            "title": group.title or group.name,
            # `extras` is a mapped column, but Group doesn't declare it as an attribute
            "longname": (getattr(group, "extras", None) or {}).get("longname", ""),
            "has_children": group.id in with_children,
        }
        for group in groups
    ]
