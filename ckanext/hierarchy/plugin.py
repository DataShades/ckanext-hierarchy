from __future__ import annotations

import os
from typing import Any

from flask import Blueprint

import ckan.plugins as p
from ckan import model
from ckan.common import CKANConfig
from ckan.lib.plugins import DefaultGroupForm, DefaultOrganizationForm
from ckan.lib.webassets_tools import add_public_path
from ckan.types import Context, DataDict

from ckanext.hierarchy import helpers, views
from ckanext.hierarchy.logic import action

tk = p.toolkit
g = p.toolkit.g


class HierarchyDisplay(p.SingletonPlugin):
    p.implements(p.IConfigurer, inherit=True)
    p.implements(p.IActions, inherit=True)
    p.implements(p.ITemplateHelpers, inherit=True)
    p.implements(p.IPackageController, inherit=True)
    p.implements(p.IBlueprint)

    # IConfigurer

    def update_config(self, config: CKANConfig) -> None:
        p.toolkit.add_template_directory(config, "templates")
        p.toolkit.add_public_directory(config, "fanstatic")
        p.toolkit.add_resource("fanstatic", "hierarchy")

        asset_path = os.path.join(os.path.dirname(__file__), "fanstatic")
        add_public_path(asset_path, "/")

    # IActions

    def get_actions(self) -> dict[str, Any]:
        return {
            "group_tree": action.group_tree,
            "group_tree_section": action.group_tree_section,
        }

    # ITemplateHelpers
    def get_helpers(self) -> dict[str, Any]:
        return {
            "group_tree": helpers.group_tree,
            "group_tree_section": helpers.group_tree_section,
            "group_tree_parents": helpers.group_tree_parents,
            "group_tree_get_longname": helpers.group_tree_get_longname,
            "group_tree_highlight": helpers.group_tree_highlight,
            "get_allowable_parent_groups": helpers.get_allowable_parent_groups,
            "is_include_children_selected": helpers.is_include_children_selected,
            "group_tree_level": helpers.group_tree_level,
        }

    # IBlueprint

    def get_blueprint(self) -> list[Blueprint]:
        return [views.hierarchy]

    # IPackageController

    def before_dataset_search(self, search_params: dict[str, Any]) -> dict[str, Any]:
        """When searching an organization or group, optionally include its children.

        This is achieved by modifying the search options before they go to SOLR.
        """
        # Only searches from the organization/group page set g.fields
        try:
            if not hasattr(g, "fields"):
                return search_params
        except RuntimeError:
            return search_params

        controller = tk.get_endpoint()[0]

        # e.g. search_params['q'] = u' owner_org:"id" include_children: "True"'
        query = search_params.get("q", "")
        fq = search_params.get("fq", "")

        include_children = query and 'include_children: "True"' in query

        if include_children or helpers.is_include_children_selected():
            # get a list of all the children organizations or groups and include them in
            # the search params
            children_hierarchy = model.Group.get(g.group_dict.get("id")).get_children_group_hierarchy(type=controller)
            children_names = [grp[1] for grp in children_hierarchy]
            # remove include_children clause - it is a message for this func,
            # not solr
            # CKAN<=2.7 it's in the q field:
            query = query.replace('include_children: "True"', "")
            # CKAN=2.8.x it's in the fq field:
            fq = fq.replace('include_children:"True"', "")

            if children_names:
                # remove existing owner_org:"<parent>" or groups:"<parent>" clause - we'll replace
                # it with the tree of orgs or groups in a moment.
                if controller == "organization":
                    group_q = f'owner_org:"{g.group_dict.get("id")}"'
                    query_prefix = "organization"
                elif controller == "group":
                    group_q = f'groups:"{g.group_dict.get("name")}"'
                    query_prefix = "groups"
                # CKAN<=2.7 it's in the q field:
                query = query.replace(group_q, "")
                # CKAN=2.8.x it's in the fq field:
                fq = fq.replace(group_q, "")
                # add the org or grp clause
                query = query.strip()
                if query:
                    query += " AND "
                query += "({})".format(
                    " OR ".join(
                        query_prefix + f":{org_name}" for org_name in [g.group_dict.get("name")] + children_names
                    )
                )

            search_params["q"] = query.strip()
            search_params["fq"] = fq
            # remove include_children from the filter-list - we have a checkbox
            g.fields_grouped.pop("include_children", None)

        return search_params


class HierarchyForm(p.SingletonPlugin, DefaultOrganizationForm):
    p.implements(p.IGroupForm, inherit=True)

    # IGroupForm

    def group_types(self) -> tuple[str, ...]:
        return ("organization",)

    def group_controller(self) -> str:
        return "organization"

    def setup_template_variables(self, context: Context, data_dict: DataDict) -> None:
        group_id = data_dict.get("id")
        g.allowable_parent_groups = helpers.get_allowable_parent_groups(group_id)


class HierarchyGroupForm(p.SingletonPlugin, DefaultGroupForm):
    p.implements(p.IConfigurer, inherit=True)
    p.implements(p.IGroupForm, inherit=True)

    # IConfigurer

    def update_config(self, config: CKANConfig) -> None:
        p.toolkit.add_template_directory(config, "groups_hierarchy")

    # IGroupForm

    def group_types(self) -> tuple[str, ...]:
        return ("group",)

    def group_controller(self) -> str:
        return "group"

    def setup_template_variables(self, context: Context, data_dict: DataDict) -> None:
        group_id = data_dict.get("id")
        g.allowable_parent_groups = helpers.get_allowable_parent_groups(group_id)
